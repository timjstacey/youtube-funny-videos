"""
Rolls back the most recent long-form compilation:
- Removes compilation_clips rows (marks clips as unused)
- Removes the compilation row itself
- Deletes the silent output file from disk

Run this, then re-run pipeline.py to re-download and re-stitch with audio.
"""
import os
import sys
import sqlite3

import config
from db.schema import init_db


def rollback_last_episode(dry_run: bool = False):
    conn = init_db(config.DB_PATH)

    row = conn.execute(
        "SELECT id, episode, output_path FROM compilations WHERE type = 'long' ORDER BY id DESC LIMIT 1"
    ).fetchone()

    if not row:
        print("No long-form compilations found.")
        sys.exit(1)

    compilation_id, episode, output_path = row
    print(f"Last episode: #{episode}  (compilation_id={compilation_id})")
    print(f"Output file:  {output_path}")

    clip_count = conn.execute(
        "SELECT COUNT(*) FROM compilation_clips WHERE compilation_id = ?", (compilation_id,)
    ).fetchone()[0]
    print(f"Clips to free: {clip_count}")

    if dry_run:
        print("\n[dry-run] No changes made.")
        return

    conn.execute("DELETE FROM compilation_clips WHERE compilation_id = ?", (compilation_id,))
    conn.execute("DELETE FROM compilations WHERE id = ?", (compilation_id,))
    conn.commit()
    print("DB rows deleted. Clips now marked unused.")

    if output_path and os.path.isfile(output_path):
        os.remove(output_path)
        print(f"Deleted output file: {output_path}")
    else:
        print(f"Output file not found on disk (already cleaned up): {output_path}")

    thumb = output_path.replace(".mp4", "_thumb.jpg") if output_path else None
    if thumb and os.path.isfile(thumb):
        os.remove(thumb)
        print(f"Deleted thumbnail: {thumb}")

    print(f"\nDone. Re-run pipeline.py to recreate episode #{episode} with audio.")


if __name__ == "__main__":
    dry_run = "--dry-run" in sys.argv
    if dry_run:
        print("=== DRY RUN ===")
    rollback_last_episode(dry_run=dry_run)
