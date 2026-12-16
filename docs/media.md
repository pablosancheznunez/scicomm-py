# Images and video

## Images of posts

```python
imgs = sc.media_table(posts)  # one row per image: unit_id "<post>#<n>", url, caption
feats = sc.features(imgs)  # light, colour, palette, texture, composition
vis = sc.vis(imgs)  # saliency, balance, clutter, colour harmony
same = sc.duplicates(imgs, verify=True)  # the same image posted again, even mirrored or cropped
```

The measures are those of
[image-archives](https://github.com/pablosancheznunez/image-archives) and the R
package photoarchive, and give the same numbers.

## Video

scicomm does not download videos from platforms; work with files you may keep.

```python
frames = sc.frames("video.mp4", "frames/", every=2, scene_threshold=20)  # pip install "scicomm[video]"
speech = sc.transcribe("video.mp4", model="small", language="es")  # local Whisper
coded = sc.code_images(frames, sc.codebooks.visual_science(), ask=...)
```
