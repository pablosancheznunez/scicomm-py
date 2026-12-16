"""Images and videos of posts, ready for visual analysis and model coding.

:func:`media_table` turns the images of posts into an image table that
contentcoding measures (``features``, ``vis``, ``duplicates``) and codes
(``code_images``). :func:`frames` samples frames from video files, and
:func:`transcribe` writes what is said in them, with a local Whisper model.
scicomm does not download videos from platforms: work with files you are
allowed to keep (your own, an archive's, or a research export).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

__all__ = ["frames", "media_table", "transcribe"]


def media_table(posts: pd.DataFrame, *, max_per_post: int = 4) -> pd.DataFrame:
    """One row per image of each post: ``unit_id`` (``<post>#<n>``), ``post_id``, ``url``, ``text``.

    The post's text is kept so that models can code each image with its caption.
    """
    rows = []
    for r in posts.to_dict("records"):
        media = r.get("media_urls")
        if not isinstance(media, str) or not media.strip():
            continue
        for k, u in enumerate(media.split()[:max_per_post], start=1):
            rows.append(
                {
                    "unit_id": f"{r['unit_id']}#{k}",
                    "post_id": r["unit_id"],
                    "url": u,
                    "title": r.get("title"),
                    "text": r.get("text"),
                }
            )
    return pd.DataFrame(rows, columns=["unit_id", "post_id", "url", "title", "text"])


def frames(
    video: str | Path,
    folder: str | Path,
    *,
    every: float = 2.0,
    max_frames: int = 60,
    scene_threshold: float | None = None,
) -> pd.DataFrame:
    """Save frames of a video file as JPEG and return them as an image table.

    Parameters
    ----------
    video
        A video file.
    folder
        Where the frames are written.
    every
        Seconds between sampled frames.
    max_frames
        At most this many frames.
    scene_threshold
        If given, keep only sampled frames whose mean absolute difference from
        the last kept frame (0-255 scale) is at least this, so that a talking
        head gives few frames and a fast montage many (15-30 is a common range).

    Returns
    -------
    pandas.DataFrame
        ``unit_id`` (``<video>@<seconds>``), ``video``, ``time_s`` and ``file``.

    """
    try:
        import cv2
    except ImportError as e:
        raise ImportError('frames() needs OpenCV: pip install "scicomm[video]"') from e
    import numpy as np

    src = Path(video)
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise ValueError(f"Cannot open video {src}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    step = max(1, round(every * fps))
    rows: list[dict[str, Any]] = []
    last: Any = None
    idx = 0
    try:
        while len(rows) < max_frames and (total == 0 or idx < total):
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, img = cap.read()
            if not ok:
                break
            small = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (64, 36)).astype(np.float32)
            if (
                scene_threshold is None
                or last is None
                or float(np.abs(small - last).mean()) >= scene_threshold
            ):
                t = round(idx / fps, 2)
                f = out / f"{src.stem}_{t:09.2f}.jpg"
                cv2.imwrite(str(f), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
                rows.append({"unit_id": f"{src.stem}@{t}", "video": str(src), "time_s": t, "file": str(f)})
                last = small
            idx += step
    finally:
        cap.release()
    return pd.DataFrame(rows, columns=["unit_id", "video", "time_s", "file"])


def transcribe(
    video: str | Path,
    *,
    model: str = "small",
    language: str | None = None,
    device: str = "auto",
) -> pd.DataFrame:
    """Transcribe the speech of an audio or video file with a local Whisper model (faster-whisper).

    Nothing leaves the computer. Returns one row per segment: ``unit_id``
    (``<file>@<start>``), ``start_s``, ``end_s``, ``text``, ``language``; join
    the segments (``" ".join(t.text)``) for the text of the whole video.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise ImportError('transcribe() needs faster-whisper: pip install "scicomm[video]"') from e
    src = Path(video)
    wm = WhisperModel(model, device=device)
    segments, info = wm.transcribe(str(src), language=language)
    rows = [
        {
            "unit_id": f"{src.stem}@{round(s.start, 2)}",
            "start_s": round(s.start, 2),
            "end_s": round(s.end, 2),
            "text": s.text.strip(),
            "language": info.language,
        }
        for s in segments
    ]
    return pd.DataFrame(rows, columns=["unit_id", "start_s", "end_s", "text", "language"])
