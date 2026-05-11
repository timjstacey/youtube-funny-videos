# /create-video

Runs the full local pipeline to produce and upload a YouTube compilation video.

## Steps

1. **Scrape** — call `pipeline.py scrape` to fetch candidate posts from configured subreddits via Reddit JSON endpoints
2. **Download** — call `pipeline.py download` to pull video files with yt-dlp; skip any already in the DB
3. **Validate** — call `pipeline.py filter` to discard clips missing audio, below min resolution, or outside target duration range
4. **Stitch** — call `pipeline.py stitch` to concatenate clips to ~10min with ffmpeg
5. **Upload** — call `pipeline.py upload` to post the compiled video to YouTube via the Data API v3

## Usage

```
/create-video
```

No arguments. Configuration lives in `config.py` (subreddits, duration targets, credentials path).

## What to do at each step

- Print the step name and what it's doing before running each command
- If a step fails, show the error and stop — do not proceed to the next step
- After upload completes, print the YouTube video URL
