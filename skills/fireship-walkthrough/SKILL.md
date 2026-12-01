---
name: fireship-walkthrough
description: Turn a pull request, branch, codebase, or selected code into a fast, source-backed video explainer with Kokoro Bella narration, timed subtitles and original visual gags.
metadata:
  version: "0.3.0"
---

# Fireship walkthrough

Make an original short that helps a reviewer explain one mechanism from memory. Deliver the narrated MP4, subtitles and source-linked transcript.

```text
/fireship-walkthrough pr https://github.com/owner/repo/pull/123 --draft
/fireship-walkthrough docs checkout --files src/checkout.ts
$fireship-walkthrough codebase
```

1. Follow the [capture guide](runtime/guide.md) for the requested target. Reuse a matching pinned context and analysis when available. Choose an observable behavior and trace its cause through the captured source. For a broad change, name the slice the video covers.
2. Write the [storyboard](references/storyboard.md) yourself. Open with a question or surprising outcome. Follow one example through the actual code. Change the picture on an idea boundary, give dense lines a moment to breathe, then let the viewer predict a result before revealing it. Finish by answering the opening question.
3. Render from any working directory with the installed skill path:

   ```sh
   node "<skill-dir>/scripts/fireship-walkthrough.mjs" render --context "<context.json>" --content "<storyboard.json>" --root "<analyzed repository>"
   ```

   The renderer uses FFmpeg with libx264 and `uv` with Python 3.10–3.13. On first use it downloads the Python dependencies and the Kokoro-82M model and voices (about 354 MB of weights). Later runs use the cache. To reuse verified weights, set `KOKORO_MODEL_DIR` to the directory containing `kokoro-v1.0.onnx` and `voices-v1.0.bin`. An existing Python environment with the script's declared dependencies can be selected with `--python PATH`.
4. Play the MP4, check the audio and caption timing at a cut, and inspect the busiest frame for readability. Check the source links in `transcript.html`. Return the MP4 and WebVTT from the printed directory. Follow the capture guide for requested PR delivery. Draft runs stay local.
