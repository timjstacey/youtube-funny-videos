# youtube-funny-videos

## Project Goal

Automated pipeline: scrape funny animal videos from Reddit → stitch into ~10min compilation → upload to YouTube (targeting ad revenue threshold).

## Execution Model

GitHub (`timjstacey/youtube-funny-videos`, public) is the source of truth. It is
mirrored to a self-hosted Gitea instance (`gitea.sillysamoyed.com`), and CI runs on a
self-hosted runner in the homelab against the **Gitea mirror** — not GitHub. GitHub
Actions is intentionally unused (no `.github/workflows`).

CI is defined in `.gitea/workflows/` and runs `pipeline.py` / `pipeline_shorts.py` on a
schedule (Mon/Wed/Fri 09:00 UTC) plus manual dispatch. The same two pipelines can also be
triggered locally via the Claude skills below. YouTube credentials are provided as Gitea
Actions secrets (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`).

The `main` branch on GitHub is protected (ruleset `protect-main`): merges require a PR with
1 approval; force-push and deletion are blocked.

**`/create-video` → `python pipeline.py`** (long-form):
1. Fetch Reddit JSON → filter candidate posts by score
2. Download landscape clips with yt-dlp
3. Validate clips (duration, resolution, orientation)
4. Stitch into ~10min compilation with ffmpeg
5. Upload to YouTube with auto-generated thumbnail

**`/create-shorts` → `python pipeline_shorts.py`** (Shorts):
1. Same scrape + download step
2. Save portrait clips ≤60s to DB
3. Upload each portrait clip as individual YouTube Short with #Shorts tag + thumbnail

## Tech Stack

- Language: Python 3.12
- Reddit: unauthenticated JSON endpoints (`reddit.com/r/sub/top.json`) — no API key, no cost
- Download: yt-dlp
- Video processing: ffmpeg (via subprocess)
- YouTube upload: Google YouTube Data API v3
- Storage: local SQLite (`data/videos.db`)
- Packaging: Docker + docker-compose (recommended), or plain venv

## Project Structure

```
youtube-funny-videos/
├── .claude/
│   └── commands/
│       ├── create-video.md   # /create-video skill definition
│       └── create-shorts.md  # /create-shorts skill definition
├── scraper/
│   └── reddit.py             # Reddit JSON fetching, dedup, sort by score
├── downloader/
│   └── fetch.py              # yt-dlp download, ffprobe validation
├── processor/
│   └── stitch.py             # ffmpeg concat, title card generation, thumbnail
├── uploader/
│   └── youtube.py            # YouTube OAuth client, upload, shorts upload, thumbnail set
├── db/
│   └── schema.py             # SQLite init, clip/compilation CRUD
├── config.py                 # all tuneable constants + env var credentials
├── pipeline.py               # long-form compilation pipeline
├── pipeline_shorts.py        # Shorts pipeline
├── get_refresh_token.py      # one-time OAuth helper (run on host, not in Docker)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env                      # never commit — copy from .env.example
```

## Scraping Approach

Reddit JSON endpoints — no auth, no API key, no cost.

- URL pattern: `https://www.reddit.com/r/{sub}/top.json?t=week&limit=100`
- Requires `User-Agent` header (Reddit blocks default requests UA)
- Rate limit: ~60 req/min unauthenticated — fine for manual runs
- Posts deduplicated across subreddits and sorted by score descending
- `yt-dlp` handles video download from `v.redd.it`, Imgur, Redgifs, etc.

Rejected alternatives: PRAW (requires app registration, ToS risk), RSS (25 post cap), HTML scraping (fragile).

## Clip Filtering

**Landscape clips** rejected if:
- Download or ffprobe fails
- Duration < `CLIP_MIN_SECONDS` (5s) or > `CLIP_MAX_SECONDS` (120s)
- Resolution below `MIN_RESOLUTION` (1280x720)

**Portrait clips** rejected if:
- Download or ffprobe fails
- Duration > `SHORT_MAX_SECONDS` (60s) — too long for Shorts
- Duration < `CLIP_MIN_SECONDS` (5s)

Rejection reason logged per clip. Summary printed at end of download step.

## Clip Selection & Ordering

- Unused clips sorted by Reddit score descending
- Greedy selection until `TARGET_DURATION_SECONDS` (600s) reached
- Clips never reused across compilations (tracked via `compilation_clips` join table)

## YouTube API

- Auth: user OAuth2 only (service accounts don't work for YouTube); do code flow once, store refresh token
- Refresh token stays valid as long as we post at least weekly
- Quota: 10,000 units/day free, resets midnight PT; upload costs 1,600 units → ~6 uploads/day headroom
- Upload: resumable upload, 5MB chunks, 128GB limit
- Metadata set on upload: title, description, categoryId=15 (Pets & Animals), not-for-kids, embeddable, public stats, standard license, no age restriction
- Thumbnail: ffmpeg extracts frame at 30s, uploaded via `thumbnails.set()`
- Spam detection risk if volume spikes suddenly — start with 1/day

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
- Channel name: FunnyAnimalVideos2k26
- Episode number: auto-incremented from DB

## Portrait Video / Shorts

Portrait clips (width <= height) ≤60s are saved to DB and uploaded as individual YouTube Shorts via `pipeline_shorts.py`. Portrait clips >60s are discarded. Landscape pipeline unaffected.

- Shorts use `#Shorts` in title and description for YouTube feed classification
- Each Short = one clip, no stitching
- Thumbnail extracted at 1s offset (portrait clips are often short, 30s default would fail)

## Attribution

Reddit post link + username in video description. Metadata captured during scrape.

Format: `"[post title] — u/username (reddit.com/r/sub/comments/...)"` — one line per clip.

## Environment

- Credentials: YouTube OAuth2 (client_id, client_secret, refresh_token)
- Store in `.env`, never commit
- `get_refresh_token.py` must run on host (needs browser) — not in Docker
- Docker mounts `./data/` for DB, downloads, and output persistence
