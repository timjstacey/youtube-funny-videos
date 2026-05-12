"""
Remove stale local files to keep disk usage in check.

- data/output/  : delete files older than CLEANUP_DAYS (already on YouTube)
- data/downloads/: delete files for clips that have been used in an uploaded compilation
"""
import os
import time

import config
from db.schema import init_db


def _mtime_age_days(path: str) -> float:
    return (time.time() - os.path.getmtime(path)) / 86400


def cleanup_output(output_dir: str, max_age_days: int) -> int:
    removed = 0
    if not os.path.isdir(output_dir):
        return 0
    for fname in os.listdir(output_dir):
        fpath = os.path.join(output_dir, fname)
        if os.path.isfile(fpath) and _mtime_age_days(fpath) > max_age_days:
            os.remove(fpath)
            print(f"  Removed output: {fname}")
            removed += 1
    return removed


def cleanup_used_downloads(conn, downloads_dir: str) -> int:
    rows = conn.execute("""
        SELECT c.file_path FROM clips c
        WHERE c.id IN (SELECT clip_id FROM compilation_clips)
          AND c.file_path IS NOT NULL
    """).fetchall()

    removed = 0
    for row in rows:
        fpath = row[0]
        if fpath and os.path.isfile(fpath):
            os.remove(fpath)
            print(f"  Removed download: {os.path.basename(fpath)}")
            removed += 1
    return removed


def run(cleanup_days: int = None):
    if cleanup_days is None:
        cleanup_days = config.CLEANUP_DAYS

    conn = init_db(config.DB_PATH)

    print(f"\n=== Cleanup (output >{cleanup_days}d, used downloads) ===")

    n_out = cleanup_output(config.OUTPUT_DIR, cleanup_days)
    n_dl = cleanup_used_downloads(conn, config.DOWNLOADS_DIR)

    print(f"  Removed {n_out} output file(s), {n_dl} used download(s)")


if __name__ == "__main__":
    run()
