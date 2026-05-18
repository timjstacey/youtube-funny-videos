import os
import sqlite3


def init_db(db_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    os.makedirs("data/downloads", exist_ok=True)
    os.makedirs("data/output", exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS clips (
            id TEXT PRIMARY KEY,
            url TEXT,
            title TEXT,
            username TEXT,
            subreddit TEXT,
            score INTEGER DEFAULT 0,
            duration_seconds REAL,
            width INTEGER,
            height INTEGER,
            file_path TEXT,
            downloaded_at TEXT
        );

        CREATE TABLE IF NOT EXISTS compilations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            episode INTEGER,
            type TEXT DEFAULT 'long',
            output_path TEXT,
            youtube_video_id TEXT,
            total_duration_seconds REAL,
            created_at TEXT,
            uploaded_at TEXT
        );

        CREATE TABLE IF NOT EXISTS compilation_clips (
            compilation_id INTEGER REFERENCES compilations(id),
            clip_id TEXT REFERENCES clips(id),
            position INTEGER,
            PRIMARY KEY (compilation_id, clip_id)
        );
    """)
    conn.commit()

    # Migrations for existing DBs
    _migrate(conn)

    return conn


def _migrate(conn: sqlite3.Connection):
    cols = {row[1] for row in conn.execute("PRAGMA table_info(compilations)")}
    if "type" not in cols:
        conn.execute("ALTER TABLE compilations ADD COLUMN type TEXT DEFAULT 'long'")
        conn.commit()


def next_episode(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT MAX(episode) FROM compilations").fetchone()
    return (row[0] or 0) + 1


def clip_exists(conn: sqlite3.Connection, post_id: str) -> bool:
    row = conn.execute("SELECT 1 FROM clips WHERE id = ?", (post_id,)).fetchone()
    return row is not None


def insert_clip(conn: sqlite3.Connection, **kwargs):
    cols = ", ".join(kwargs.keys())
    placeholders = ", ".join("?" for _ in kwargs)
    conn.execute(f"INSERT INTO clips ({cols}) VALUES ({placeholders})", list(kwargs.values()))
    conn.commit()


def get_unused_clips(conn: sqlite3.Connection, min_seconds: float, max_seconds: float) -> list:
    rows = conn.execute("""
        SELECT * FROM clips
        WHERE id NOT IN (SELECT clip_id FROM compilation_clips)
          AND duration_seconds BETWEEN ? AND ?
          AND width > height
          AND file_path IS NOT NULL
        ORDER BY score DESC
    """, (min_seconds, max_seconds)).fetchall()
    return [r for r in rows if os.path.isfile(r["file_path"])]


def get_unused_portrait_clips(conn: sqlite3.Connection, max_seconds: float) -> list:
    return conn.execute("""
        SELECT * FROM clips
        WHERE id NOT IN (SELECT clip_id FROM compilation_clips)
          AND duration_seconds <= ?
          AND width <= height
        ORDER BY score DESC
    """, (max_seconds,)).fetchall()


def insert_compilation(conn: sqlite3.Connection, output_path: str, total_duration: float, type: str = "long", episode: int = None) -> int:
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        "INSERT INTO compilations (episode, type, output_path, total_duration_seconds, created_at) VALUES (?, ?, ?, ?, ?)",
        (episode, type, output_path, total_duration, now),
    )
    conn.commit()
    return cur.lastrowid


def link_clips_to_compilation(conn: sqlite3.Connection, compilation_id: int, clip_ids_in_order: list[str]):
    conn.executemany(
        "INSERT INTO compilation_clips (compilation_id, clip_id, position) VALUES (?, ?, ?)",
        [(compilation_id, clip_id, i) for i, clip_id in enumerate(clip_ids_in_order)],
    )
    conn.commit()
