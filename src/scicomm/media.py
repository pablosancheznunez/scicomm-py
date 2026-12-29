"""Images and videos of posts, ready for visual analysis and model coding.

:func:`media_table` turns the images of posts into an image table that
scicomm measures (``features``, ``vis``, ``duplicates``) and codes
(``code_images``). :func:`frames` samples frames from video files, and
:func:`transcribe` writes what is said in them, with a local Whisper model.
:func:`code_video` codes a whole video at once: a contact sheet of its frames
and its transcript go together to a vision-language model.
scicomm does not download videos from platforms: work with files you are
allowed to keep (your own, an archive's, or a research export).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pandas as pd

__all__ = ["code_video", "contact_sheet", "frames", "media_table", "transcribe"]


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


def contact_sheet(
    images: pd.DataFrame | Sequence[str | Path],
    file: str | Path | None = None,
    *,
    columns: int = 3,
    width: int = 1536,
    labels: Sequence[str] | None = None,
) -> bytes:
    """Lay frames out in a grid, in order, as one JPEG image (and save it if ``file`` is given).

    Parameters
    ----------
    images
        Image files, or the table of :func:`frames` (its ``file`` and
        ``time_s`` columns are used; times become labels).
    file
        Where to save the sheet, if wanted.
    columns
        Frames per row.
    width
        Width of the sheet in pixels.
    labels
        Text written on each frame (by default the time, for a frame table).

    """
    from PIL import Image, ImageDraw

    if isinstance(images, pd.DataFrame):
        found = images.dropna(subset=["file"])
        files = [str(f) for f in found["file"]]
        if labels is None and "time_s" in found:
            labels = [f"{float(t):.0f}s" if pd.notna(t) else "" for t in found["time_s"]]
    else:
        files = [str(f) for f in images]
    if not files:
        raise ValueError("contact_sheet() needs at least one image.")
    cell_w = width // columns
    frames_ = []
    for f in files:
        with Image.open(f) as opened:
            rgb = opened.convert("RGB")
            frames_.append(rgb.resize((cell_w, max(1, round(rgb.height * cell_w / rgb.width)))))
    cell_h = max(im.height for im in frames_)
    rows = -(-len(frames_) // columns)
    sheet = Image.new("RGB", (cell_w * columns, cell_h * rows), "black")
    draw = ImageDraw.Draw(sheet)
    for i, im in enumerate(frames_):
        x, y = (i % columns) * cell_w, (i // columns) * cell_h
        sheet.paste(im, (x, y))
        if labels is not None and i < len(labels):
            draw.rectangle((x, y, x + 8 * len(labels[i]) + 8, y + 18), fill="black")
            draw.text((x + 4, y + 3), labels[i], fill="white")
    import io

    buf = io.BytesIO()
    sheet.save(buf, format="JPEG", quality=85)
    data = buf.getvalue()
    if file is not None:
        Path(file).parent.mkdir(parents=True, exist_ok=True)
        Path(file).write_bytes(data)
    return data


def _duration(video: Path) -> float | None:
    """Length of a video in seconds, if OpenCV can read it."""
    try:
        import cv2
    except ImportError:
        return None
    cap = cv2.VideoCapture(str(video))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
    finally:
        cap.release()
    return float(count / fps) if fps and count else None


_VIDEO = (
    "You are coding a video for a content analysis study. You see a contact sheet: {n} frames "
    "sampled from the video, in order, left to right and top to bottom, each labelled with its time. "
    "{speech}Judge the video as a whole from these frames{and_speech} and the record below; do not "
    "guess beyond them. Apply the codebook's definitions literally. Answer every variable with exactly "
    "one of its categories.\n\n"
)


def code_video(
    videos: str | Path | Sequence[str | Path] | pd.DataFrame,
    book: Any,
    *,
    folder: str | Path = "video_frames",
    n_frames: int = 9,
    scene_threshold: float | None = None,
    transcript: bool = True,
    whisper_model: str = "small",
    speech_language: str | None = None,
    context: Sequence[str] = ("title", "text"),
    ask: Any = None,
    model: str | None = None,
    coder: str | None = None,
    runs: int = 1,
    cache: str | Path | None = None,
    max_transcript: int = 8000,
) -> pd.DataFrame:
    """Code whole videos with a vision-language model: frames and speech together.

    For each video, ``n_frames`` frames spread over its length are laid out in
    a contact sheet (:func:`contact_sheet`), its speech is transcribed locally
    (:func:`transcribe`), and both go, with the codebook and the record's
    ``context`` columns, to the model. Frames and transcripts are kept in
    ``folder`` so that people can code the same material.

    Parameters
    ----------
    videos
        Video files, or a table with ``unit_id`` and ``file`` (and the
        ``context`` columns, such as a post's title and text).
    book
        The codebook (for instance ``codebooks.visual_science()``).
    folder
        Where frames, sheets and transcripts are written.
    n_frames
        Frames per sheet, spread evenly over the video.
    scene_threshold
        If given, sample more often and keep only frames that differ from the
        last kept one (see :func:`frames`): the first ``n_frames`` scene changes.
    transcript
        Transcribe the speech (needs faster-whisper); turn off for silent
        videos or when the record already has a transcript.
    whisper_model, speech_language
        Whisper model size and spoken language (detected if not given).
    context
        Columns of the table given to the model as the record (a post's title and text).
    ask, model, coder, runs, cache
        As in :func:`scicomm.code_texts`.
    max_transcript
        Characters of transcript sent.

    Returns
    -------
    pandas.DataFrame
        The long table of codes, one ``unit_id`` per video.

    """
    import json as _json

    from ._core.coding import _resolve, _run_coder

    if isinstance(videos, pd.DataFrame):
        table = videos.dropna(subset=["file"])  # videos that could not be downloaded
    else:
        items = [videos] if isinstance(videos, str | Path) else list(videos)
        table = pd.DataFrame({"unit_id": [Path(v).stem for v in items], "file": [str(v) for v in items]})
    asker, name = _resolve(ask, model, None, coder)
    out = Path(folder)
    units: list[tuple[str, str, bytes | None]] = []
    for rec in table.to_dict("records"):
        uid, src = str(rec["unit_id"]), Path(rec["file"])
        safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in uid)
        here = out / safe
        length = _duration(src)
        every = max(0.2, length / n_frames) if length else 2.0
        if scene_threshold is not None:
            every = max(0.2, every / 4)
        pick = frames(src, here, every=every, max_frames=n_frames, scene_threshold=scene_threshold)
        if pick.empty:
            continue
        sheet = contact_sheet(pick, here / "contact_sheet.jpg")
        speech = ""
        if transcript:
            seg = transcribe(src, model=whisper_model, language=speech_language)
            seg.to_csv(here / "transcript.csv", index=False)
            speech = " ".join(seg["text"].astype(str))[:max_transcript]
        facts = [f"{c}: {rec[c]}" for c in context if isinstance(rec.get(c), str) and rec[c].strip()]
        head = _VIDEO.format(
            n=len(pick),
            speech="You also get the transcript of its speech. " if speech else "",
            and_speech=", the transcript" if speech else "",
        )
        prompt = head + book.prompt()
        if facts:
            prompt += "\n\nRecord:\n" + "\n".join(facts)
        if speech:
            prompt += "\n\nTranscript:\n" + speech
        (here / "prompt.json").write_text(
            _json.dumps({"unit_id": uid, "frames": pick["time_s"].tolist()}), "utf-8"
        )
        units.append((uid, prompt, sheet))
    return _run_coder(units, book, asker, name, runs, cache)
