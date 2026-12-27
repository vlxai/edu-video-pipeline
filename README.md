# edu-video-pipeline

Code-generated educational videos (Manim + edge-tts + ffmpeg) rendered by GitHub Actions for Felix's YouTube channel.

## Run
- Actions → **render-video** → Run workflow (branch `main`).
- The workflow runs `python scripts/build.py`, which reads `content/<slug>.json` and produces `out/`: final MP4, SRT, thumbnail, metadata and QA metrics.
- Current content: `content/recommendation-algorithms.json`.
