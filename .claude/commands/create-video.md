# /create-video

Runs the full local pipeline to produce and upload a YouTube compilation video.

## Steps

Run the following command from the repo root:

```bash
python pipeline.py
```

The pipeline will:
1. **Scrape** — fetch top/week posts from configured subreddits via Reddit JSON endpoints
2. **Download** — pull new clips with yt-dlp, skip any already in the DB
3. **Validate** — discard clips missing audio, below min resolution, portrait orientation, or outside duration range
4. **Stitch** — concatenate selected clips into ~10min compilation with ffmpeg title card intro/outro
5. **Upload** — post to YouTube via Data API v3 and record the video ID in the DB

## Prerequisites

Ensure these environment variables are set before running:

```bash
export YT_CLIENT_ID=...
export YT_CLIENT_SECRET=...
export YT_REFRESH_TOKEN=...
```

## On failure

If the pipeline exits with an error, report the step name and exact error message. Do not re-run automatically — wait for the user to decide how to proceed.

## On success

Report the YouTube video URL printed at the end of pipeline output.
