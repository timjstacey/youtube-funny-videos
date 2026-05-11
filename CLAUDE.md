# youtube-funny-videos

## Project Goal

Automated pipeline: scrape funny animal videos from Reddit → stitch into ~10min compilation → upload to YouTube (targeting ad revenue threshold).

## Execution Model

Runs fully locally. No CI/CD. Triggered manually via `/create-video` Claude skill.

User types `/create-video` in Claude Code → skill orchestrates the full pipeline:
1. Fetch Reddit JSON → filter candidate posts
2. Download clips with yt-dlp
3. Validate clips (duration, resolution, audio present)
4. Stitch into ~10min compilation with ffmpeg
5. Upload to YouTube via API

## Pipeline Stages

1. **Scrape** — fetch top posts from Reddit animal subs (r/aww, r/AnimalsBeingDerps, r/AnimalsBeingBros, etc.)
2. **Download** — pull source video files
3. **Filter** — duration, resolution, quality checks; avoid duplicates
4. **Stitch** — concatenate clips into ~10min output with transitions/intro/outro
5. **Upload** — post to YouTube via API with generated title/description/tags

## Tech Stack

- Language: Python
- Reddit: unauthenticated JSON endpoints (`reddit.com/r/sub/top.json`) — no API key, no cost
- Download: yt-dlp
- Video processing: ffmpeg (via subprocess or ffmpeg-python)
- YouTube upload: Google YouTube Data API v3
- Storage: local filesystem (SQLite for tracking processed videos)
- Dependencies: Python 3, yt-dlp, ffmpeg (system install)

## Scraping Approach

Reddit JSON endpoints — no auth, no API key, no cost.

- URL pattern: `https://www.reddit.com/r/{sub}/top.json?t=week&limit=100`
- Requires `User-Agent` header (Reddit blocks default requests UA)
- Rate limit: ~60 req/min unauthenticated — fine for manual runs
- `yt-dlp` handles video download from `v.redd.it`, Imgur, Redgifs, etc.

Rejected alternatives: PRAW (requires app registration, ToS risk), RSS (25 post cap), HTML scraping (fragile).

## YouTube API

- Auth: user OAuth2 only (service accounts don't work for YouTube); do code flow once, store refresh token
- Refresh token stays valid as long as we post at least weekly
- Quota: 10,000 units/day free, resets midnight PT; upload costs 1,600 units → ~6 uploads/day headroom
- Upload: resumable upload (`uploadType=resumable`) for large files; 128GB limit
- Video processes async after upload — not instantly public
- Metadata: title (100 char max), description (5000 char max), tags, categoryId, privacyStatus, `publishAt` for scheduling
- Spam detection risk if volume spikes suddenly — start with 1/day

## Key Constraints

- YouTube ad revenue threshold: 10 minutes minimum runtime
- Avoid re-using clips across compilations (track in DB)
- Source videos must have audio
- Output: 1080p preferred, 720p minimum

## Subreddits

- r/aww
- r/AnimalsBeingDerps
- r/AnimalsBeingBros
- r/birdsbeingbirds
- r/zoomies

## Sorting Strategy

`top/week` — highest-voted posts from past 7 days. Matches weekly upload cadence, quality-filtered by upvotes.

## Transitions

Hard cut — instant switch between clips. No ffmpeg transition complexity.

## Intro/Outro

Static title card generated via ffmpeg drawtext — no external assets needed.

- Intro: channel name + episode number on black background, ~3 seconds
- Outro: channel name + black background, ~3 seconds
- Channel name: FunnyAminalVideos2k26
- Episode number: auto-incremented from DB

## Portrait Video

Skip — discard any portrait/vertical clips. Keeps output consistently 16:9, minimal complexity.

## Attribution

Reddit post link + username in video description. Metadata captured during scrape.

Format: `"[post title] — u/username (reddit.com/r/sub/comments/...)"` — one line per clip.

## Project Structure (planned)

```
youtube-funny-videos/
├── .claude/
│   └── commands/
│       └── create-video.md   # /create-video skill definition
├── scraper/       # Reddit JSON fetching + filtering
├── downloader/    # yt-dlp wrapper, file management
├── processor/     # ffmpeg stitching, filters
├── uploader/      # YouTube API client
├── db/            # SQLite schema, clip tracking
├── config.py      # subreddits, thresholds, credentials
└── pipeline.py    # orchestrates full run
```

## Environment

- Credentials needed: YouTube OAuth2 (client_id, client_secret, refresh_token)
- Store in `.env`, never commit
