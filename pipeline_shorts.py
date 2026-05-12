#!/usr/bin/env python3
"""
Shorts pipeline — upload unused portrait clips as individual YouTube Shorts.
Run after pipeline.py has downloaded clips, or standalone.
"""
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv
load_dotenv()

import config
from cleanup import run as cleanup
from db.schema import (
    clip_exists,
    get_unused_portrait_clips,
    init_db,
    insert_clip,
    insert_compilation,
    link_clips_to_compilation,
)
from downloader.fetch import download_clip
from scraper.reddit import fetch_all
from uploader.youtube import (
    build_youtube_client,
    generate_short_description,
    generate_short_title,
    generate_thumbnail,
    upload_short,
    upload_thumbnail,
)


def _step(name: str):
    print(f"\n=== {name} ===")


def run():
    conn = init_db(config.DB_PATH)

    # 1. Scrape + download portrait clips not yet in DB
    _step("Scraping Reddit")
    posts = fetch_all(config.SUBREDDITS)
    new_posts = [p for p in posts if not clip_exists(conn, p["id"])]
    print(f"{len(new_posts)} new posts to check")

    _step("Downloading portrait clips")
    saved = 0
    for post in new_posts:
        clip = download_clip(post, config.DOWNLOADS_DIR)
        if clip is None:
            continue
        w, h, d = clip["width"], clip["height"], clip["duration_seconds"]
        if w > h or d > config.SHORT_MAX_SECONDS or d < config.CLIP_MIN_SECONDS:
            os.remove(clip["file_path"])
            continue
        insert_clip(conn, **clip, downloaded_at=datetime.now(timezone.utc).isoformat())
        print(f"  Saved: {post['id']} ({d:.1f}s, {w}x{h})")
        saved += 1
    print(f"  {saved} new portrait clips saved")

    # 2. Select unused portrait clips
    _step("Selecting Shorts candidates")
    clips = [dict(r) for r in get_unused_portrait_clips(conn, config.SHORT_MAX_SECONDS)]
    if not clips:
        print("No unused portrait clips available.")
        sys.exit(0)
    print(f"{len(clips)} clips available")
    clips = clips[:config.SHORTS_PER_RUN]
    print(f"Capped to {len(clips)} for this run (SHORTS_PER_RUN={config.SHORTS_PER_RUN})")

    # 3. Upload each as a Short
    _step("Uploading Shorts")
    for var in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"):
        if not getattr(config, var):
            print(f"Missing {var} — set environment variable and retry")
            sys.exit(1)

    youtube = build_youtube_client(config.YT_CLIENT_ID, config.YT_CLIENT_SECRET, config.YT_REFRESH_TOKEN)

    for clip in clips:
        print(f"\n  Uploading: {clip['title'][:60]}")
        title = generate_short_title(clip)
        description = generate_short_description(clip, config.CHANNEL_NAME)
        video_id = upload_short(youtube, clip["file_path"], title, description)
        print(f"  Uploaded: https://youtube.com/watch?v={video_id}")

        try:
            thumbnail_path = clip["file_path"].rsplit(".", 1)[0] + "_thumb.jpg"
            generate_thumbnail(clip["file_path"], thumbnail_path, offset_seconds=1)
            upload_thumbnail(youtube, video_id, thumbnail_path)
        except Exception as e:
            print(f"  Thumbnail skipped: {e}")

        compilation_id = insert_compilation(conn, output_path=clip["file_path"], total_duration=clip["duration_seconds"], type="short")
        link_clips_to_compilation(conn, compilation_id, [clip["id"]])
        conn.execute(
            "UPDATE compilations SET youtube_video_id = ?, uploaded_at = ? WHERE id = ?",
            (video_id, datetime.now(timezone.utc).isoformat(), compilation_id),
        )
        conn.commit()

    print(f"\nDone. Uploaded {len(clips)} Short(s).")

    # Cleanup stale files
    cleanup()


if __name__ == "__main__":
    run()
