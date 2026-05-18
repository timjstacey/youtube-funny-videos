# FunnyAnimalVideos2k26

Automated pipeline that scrapes funny animal videos from Reddit and uploads to YouTube — landscape clips stitched into ~10 minute compilations, portrait clips uploaded individually as Shorts.

## How it works

**Long-form compilations (`pipeline.py`):**
1. Fetches top posts from configured subreddits via Reddit's public JSON API
2. Downloads landscape clips with yt-dlp, sorted by Reddit score
3. Filters by duration, resolution, and orientation
4. Stitches clips into a ~10min compilation with ffmpeg (title card intro/outro)
5. Uploads to YouTube with auto-generated thumbnail

**Shorts (`pipeline_shorts.py`):**
1. Same scrape and download step
2. Saves portrait/vertical clips ≤60s instead of discarding them
3. Uploads each portrait clip as an individual YouTube Short with `#Shorts` tag

## Requirements

- Docker + Docker Compose, **or** Python 3.10+ with ffmpeg installed
- A Google Cloud project with YouTube Data API v3 enabled

## Installation

### 1. Clone the repo

```bash
git clone gitea@git.sillysamoyed.com:tim/youtube-funny-videos.git
cd youtube-funny-videos
```

### 2. Set up YouTube OAuth credentials

You need a Google Cloud project with the YouTube Data API v3 enabled and an OAuth 2.0 Desktop App client.

**One-time setup:**

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project
3. Enable **YouTube Data API v3** (APIs & Services → Enable APIs)
4. Create OAuth credentials (APIs & Services → Credentials → Create Credentials → OAuth client ID → Desktop app)
5. Download the `client_secret.json` file
6. Add your Google account as a test user (APIs & Services → OAuth consent screen → Test users)

**Get your refresh token:**

Make sure you are switched to the correct YouTube channel in your browser, then run:

```bash
source venv/bin/activate
python get_refresh_token.py --client-secret /path/to/client_secret.json
```

A browser window will open. Log in and grant permission. The script will print the authorized channel name — confirm it is correct — then print your credentials.

### 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in the values printed by the auth script:

```
YT_CLIENT_ID=your_client_id
YT_CLIENT_SECRET=your_client_secret
YT_REFRESH_TOKEN=your_refresh_token
```

## Usage

### Docker (recommended)

Build the image:

```bash
docker compose build
```

Run the long-form compilation pipeline:

```bash
docker compose run pipeline
```

Run the Shorts pipeline:

```bash
docker compose run shorts
```

Downloaded clips, the SQLite database, and output videos are stored in `./data/` on the host.

### Without Docker

Install system dependencies:

**Arch Linux:**
```bash
sudo pacman -S python ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt install python3 python3-pip ffmpeg
```

Create a virtual environment and install Python dependencies:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Run the long-form pipeline:

```bash
python pipeline.py
```

Run the Shorts pipeline:

```bash
python pipeline_shorts.py
```

### Via Claude Code

```
/create-video
```
```
/create-shorts
```

## Configuration

Edit `config.py` to adjust behaviour:

| Setting | Default | Description |
|---|---|---|
| `SUBREDDITS` | r/aww, r/AnimalsBeingDerps, etc. | Subreddits to scrape |
| `TARGET_DURATION_SECONDS` | 600 | Target compilation length (10 min) |
| `CLIP_MIN_SECONDS` | 5 | Minimum clip duration |
| `CLIP_MAX_SECONDS` | 120 | Maximum landscape clip duration |
| `SHORT_MAX_SECONDS` | 60 | Maximum portrait clip duration for Shorts |
| `MIN_RESOLUTION` | 1280x720 | Minimum accepted resolution |
| `CHANNEL_NAME` | FunnyAnimalVideos2k26 | Used in title cards and video metadata |

## Notes

- Clips are tracked in a local SQLite database (`data/videos.db`) — no clip is reused across compilations or Shorts
- Landscape clips go to long-form compilations; portrait clips ≤60s go to Shorts
- The YouTube refresh token stays valid as long as you upload at least once every 6 months
- YouTube quota is 10,000 units/day free; each upload costs 1,600 units (~6 uploads/day headroom)
- Monitor YouTube Studio after uploads for Content ID music claims
