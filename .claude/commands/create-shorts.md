# /create-shorts

Uploads unused portrait clips as individual YouTube Shorts.

## Steps

Run the following command from the repo root:

```bash
python pipeline_shorts.py
```

The pipeline will:
1. **Scrape** — fetch top/week posts from configured subreddits
2. **Download** — pull portrait/vertical clips ≤60s not yet in DB
3. **Upload** — post each clip as a separate YouTube Short with #Shorts tag and thumbnail

## Prerequisites

Same `.env` credentials as `/create-video`.

## On failure

Report the step name and exact error. Do not re-run automatically.

## On success

Report how many Shorts were uploaded and their YouTube URLs.
