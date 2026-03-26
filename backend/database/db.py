"""
db.py — SQLite database connection and initialization.
Creates all tables on first run using schema defined in models.py.
"""

import sqlite3
import os

# Path to the SQLite database file (relative to this file's location)
DB_PATH = os.path.join(os.path.dirname(__file__), "movement.db")


def get_connection():
    """Return a new SQLite connection with row_factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # rows accessible as dicts
    return conn


def init_db():
    """Create all tables if they don't already exist."""
    conn = get_connection()
    cursor = conn.cursor()

    # Table: videos — metadata for each uploaded video
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            filename    TEXT NOT NULL,
            filepath    TEXT NOT NULL,
            status      TEXT DEFAULT 'uploaded',   -- uploaded | processing | done | error
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table: detections — one row per (person, frame) detection
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detections (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id    INTEGER NOT NULL,
            frame_num   INTEGER NOT NULL,
            person_id   INTEGER NOT NULL,   -- unique track ID from DeepSORT
            x           REAL NOT NULL,      -- bounding box center x (0-1 normalized)
            y           REAL NOT NULL,      -- bounding box center y (0-1 normalized)
            timestamp   REAL,               -- seconds into video
            FOREIGN KEY (video_id) REFERENCES videos(id)
        )
    """)

    # Table: analytics — aggregated zone/dwell analytics per video
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analytics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id    INTEGER NOT NULL UNIQUE,
            zone_data   TEXT,    -- JSON blob: {zone_id: {visits, dwell_seconds}}
            total_people INTEGER,
            avg_dwell   REAL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (video_id) REFERENCES videos(id)
        )
    """)

    # Table: anomalies — detected anomalies per video
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS anomalies (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id    INTEGER NOT NULL,
            person_id   INTEGER,
            frame_num   INTEGER,
            timestamp   REAL,
            anomaly_type TEXT,   -- 'stationary' | 'crowd_spike' | 'unusual_path'
            description TEXT,
            FOREIGN KEY (video_id) REFERENCES videos(id)
        )
    """)

    conn.commit()
    conn.close()
    print("[DB] Database initialized.")
