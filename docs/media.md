# Images and video

## Images of posts

```python
imgs = sc.media_table(posts)  # one row per image: unit_id "<post>#<n>", url, caption
feats = sc.features(imgs)  # light, colour, palette, texture, composition
vis = sc.vis(imgs)  # saliency, balance, clutter, colour harmony
same = sc.duplicates(imgs, verify=True)  # the same image posted again, even mirrored or cropped
```

The measures are those of
[image-archive](https://github.com/pablosancheznunez/image-archive-py) and the R
package photoarchive, and give the same numbers.

## Video

scicomm does not download videos from platforms; work with files you may keep.

```python
codes = sc.code_video(videos, sc.codebooks.visual_science(), n_frames=9, ask=local_vision)
```

`code_video()` codes a whole video at once: frames spread over its length
are laid out in a contact sheet (`contact_sheet()`), the speech is
transcribed locally, and both go to a vision-language model with the
codebook. Sheets and transcripts are kept, so people code the same material.

Frame by frame:

```python
frames = sc.frames("video.mp4", "frames/", every=2, scene_threshold=20)  # pip install "scicomm[video]"
speech = sc.transcribe("video.mp4", model="small", language="es")  # local Whisper
coded = sc.code_images(frames, sc.codebooks.visual_science(), ask=...)
```
