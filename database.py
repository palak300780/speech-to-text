import sqlite3
from datetime import datetime

from config import Config


def get_db_connection():
    """Return a new SQLite connection with row access by column name."""
    Config.ensure_folders()
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all required tables if they do not already exist."""
    Config.ensure_folders()
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            language TEXT DEFAULT 'en-US',
            theme TEXT DEFAULT 'light',
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS transcriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT,
            source TEXT NOT NULL,               -- 'upload' or 'recording'
            original_filename TEXT,
            stored_filename TEXT,
            transcript_text TEXT,
            language TEXT,
            duration_seconds REAL DEFAULT 0,
            word_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'completed',    -- completed / failed
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """
    )

    conn.commit()
    conn.close()


def now_iso():
    return datetime.utcnow().isoformat(timespec="seconds")
