#!/usr/bin/env python3
"""
/create-video pipeline — scrape → download → stitch → upload
"""
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv
load_dotenv()

import config
from db.schema import (
    clip_exists,
    get_unused_clips,
    init_db,
    insert_clip,
    insert_compilation,
    link_clips_to_compilation,
    next_episode,
)
from downloader.fetch import download_clip, validate_clip
from processor.stitch import select_clips, stitch_clips
from cleanup import run as cleanup
from scraper.reddit import fetch_all
from uploader.youtube import (
    build_youtube_client,
    generate_description,
    generate_thumbnail,
    generate_title,
    upload_thumbnail,
    upload_video,
)


def _step(name: str):
    print(f"\n=== {name} ===")


def run():
    conn = init_db(config.DB_PATH)

    # 1. Scrape
    _step("Scraping Reddit")
    posts = fetch_all(config.SUBREDDITS)
    print(f"Found {len(posts)} candidate posts")

    new_posts = [p for p in posts if not clip_exists(conn, p["id"])]
    print(f"{len(new_posts)} not yet downloaded")

    # 2. Download + validate
    _step("Downloading clips")
    rejected = {"download_failed": 0, "portrait": 0, "too_short": 0, "too_long": 0, "low_resolution": 0}
    for post in new_posts:
        print(f"  Downloading: {post['title'][:60]}")
        clip = download_clip(post, config.DOWNLOADS_DIR)
        if clip is None:
            print(f"  REJECTED download_failed: {post['id']}")
            rejected["download_failed"] += 1
            continue

        d, w, h = clip["duration_seconds"], clip["width"], clip["height"]

        if w <= h:
            if d <= config.SHORT_MAX_SECONDS:
                insert_clip(conn, **clip, downloaded_at=datetime.now(timezone.utc).isoformat())
                print(f"  Saved (portrait/short): {post['id']} ({d:.1f}s, {w}x{h})")
            else:
                print(f"  REJECTED portrait too_long ({d:.1f}s): {post['id']}")
                rejected["portrait"] += 1
                os.remove(clip["file_path"])
            continue
        if d < config.CLIP_MIN_SECONDS:
            print(f"  REJECTED too_short ({d:.1f}s): {post['id']}")
            rejected["too_short"] += 1
            os.remove(clip["file_path"])
            continue
        if d > config.CLIP_MAX_SECONDS:
            print(f"  REJECTED too_long ({d:.1f}s): {post['id']}")
            rejected["too_long"] += 1
            os.remove(clip["file_path"])
            continue
        if w < config.MIN_RESOLUTION[0] and h < config.MIN_RESOLUTION[1]:
            print(f"  REJECTED low_resolution ({w}x{h}): {post['id']}")
            rejected["low_resolution"] += 1
            os.remove(clip["file_path"])
            continue

        insert_clip(conn, **clip, downloaded_at=datetime.now(timezone.utc).isoformat())
        print(f"  Saved: {post['id']} ({d:.1f}s, {w}x{h}, score={post.get('score', 0)})")

    if any(rejected.values()):
        print(f"  Rejection summary: {', '.join(f'{k}={v}' for k, v in rejected.items() if v)}")

    # 3. Select clips for compilation
    _step("Selecting clips")
    available = get_unused_clips(conn, config.CLIP_MIN_SECONDS, config.CLIP_MAX_SECONDS)
    if not available:
        print("No unused clips available. Run again after more clips are downloaded.")
        sys.exit(1)

    clips = [dict(row) for row in available]
    selected = select_clips(clips, config.TARGET_DURATION_SECONDS)
    total = sum(c["duration_seconds"] for c in selected)
    print(f"Selected {len(selected)} clips ({total:.1f}s / {total/60:.1f}min)")

    if total < config.TARGET_DURATION_SECONDS:
        print(f"Clip pool at {total:.1f}s / {config.TARGET_DURATION_SECONDS}s — accumulating. Run again after more clips download.")
        sys.exit(0)

    # 4. Stitch
    _step("Stitching compilation")
    episode = next_episode(conn)
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(config.OUTPUT_DIR, f"episode_{episode:04d}.mp4")
    work_dir = os.path.join(config.OUTPUT_DIR, f"work_{episode:04d}")

    total_duration = stitch_clips(
        selected, output_path, config.SUBSCRIBE_BANNER, work_dir
    )
    print(f"Output: {output_path} ({total_duration:.1f}s)")

    # 5. Upload
    _step("Uploading to YouTube")
    for var in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"):
        if not getattr(config, var):
            print(f"Missing {var} — set environment variable and retry")
            sys.exit(1)

    youtube = build_youtube_client(config.YT_CLIENT_ID, config.YT_CLIENT_SECRET, config.YT_REFRESH_TOKEN)
    title = generate_title(selected[0]["title"], episode)
    description = generate_description(episode, selected, config.CHANNEL_NAME)
    video_id = upload_video(youtube, output_path, title, description)
    print(f"Uploaded: https://youtube.com/watch?v={video_id}")

    try:
        thumbnail_path = os.path.join(config.OUTPUT_DIR, f"episode_{episode:04d}_thumb.jpg")
        generate_thumbnail(output_path, thumbnail_path)
        upload_thumbnail(youtube, video_id, thumbnail_path)
    except Exception as e:
        print(f"Thumbnail skipped: {e}")

    # 6. Record compilation in DB
    compilation_id = insert_compilation(conn, output_path, total_duration, episode=episode)
    link_clips_to_compilation(conn, compilation_id, [c["id"] for c in selected])
    conn.execute(
        "UPDATE compilations SET youtube_video_id = ?, uploaded_at = ? WHERE id = ?",
        (video_id, datetime.now(timezone.utc).isoformat(), compilation_id),
    )
    conn.commit()

    print(f"\nDone. Episode {episode} live at https://youtube.com/watch?v={video_id}")

    # 7. Cleanup stale files
    cleanup()


if __name__ == "__main__":
    run()
