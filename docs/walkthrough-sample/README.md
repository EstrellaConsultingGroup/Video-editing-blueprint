# Staging walkthrough sample

`empty.jpg` and `staged.jpg` are a sample pair drawn by `skills/video-styles/tests/sample_pair.py` (an empty room, then
the same room staged with the furniture kit in `brand/furniture`). `walkthrough.mp4` was rendered from them with the
hand-written `pieces.json`:

```bash
python skills/video-styles/scripts/walkthrough.py docs/walkthrough-sample/empty.jpg docs/walkthrough-sample/staged.jpg \
  docs/walkthrough-sample/walkthrough.mp4 --pieces docs/walkthrough-sample/pieces.json
```

Leave out `--pieces` to let it find the pieces itself (`--check` shows what it found). `contact-sheet.jpg` is one
frame per second of the result.

![one frame per second](contact-sheet.jpg)
