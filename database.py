import sqlite3
from datetime import datetime
from config import DB_PATH

VALID_STATUSES = frozenset({"new", "reviewed", "interested", "ignored", "replied"})


def get_db_connection():
    """Open SQLite connection with WAL and busy timeout for concurrent web+parser use."""
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        channel TEXT NOT NULL,
        message_id TEXT NOT NULL,
        raw_text TEXT NOT NULL,
        clean_text TEXT NOT NULL,
        crawled_description TEXT,
        timestamp TEXT NOT NULL,
        scraped_at TEXT NOT NULL,
        is_relevant INTEGER DEFAULT 0,
        status TEXT DEFAULT 'new',
        pitch_draft TEXT,
        contact TEXT,
        url TEXT,
        UNIQUE(channel, message_id)
    )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_status_relevant "
        "ON jobs(status, is_relevant)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_timestamp ON jobs(timestamp DESC)"
    )
    conn.commit()
    conn.close()


def save_job(
    channel,
    message_id,
    raw_text,
    clean_text,
    crawled_description,
    timestamp,
    is_relevant,
    contact,
    url,
):
    conn = get_db_connection()
    cursor = conn.cursor()
    scraped_at = datetime.now().isoformat()
    is_new = False
    success = False

    try:
        cursor.execute(
            "SELECT id FROM jobs WHERE channel = ? AND message_id = ?",
            (channel, message_id),
        )
        row = cursor.fetchone()

        if row:
            cursor.execute(
                """
                UPDATE jobs SET
                    raw_text = ?,
                    clean_text = ?,
                    crawled_description = COALESCE(?, crawled_description),
                    is_relevant = ?,
                    contact = ?,
                    url = ?
                WHERE id = ?
                """,
                (
                    raw_text,
                    clean_text,
                    crawled_description,
                    is_relevant,
                    contact,
                    url,
                    row["id"],
                ),
            )
            is_new = False
        else:
            cursor.execute(
                """
                INSERT INTO jobs (
                    channel, message_id, raw_text, clean_text, crawled_description,
                    timestamp, scraped_at, is_relevant, contact, url
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    channel,
                    message_id,
                    raw_text,
                    clean_text,
                    crawled_description,
                    timestamp,
                    scraped_at,
                    is_relevant,
                    contact,
                    url,
                ),
            )
            is_new = True

        conn.commit()
        success = True
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        success = False
        is_new = False
    finally:
        conn.close()
    return success, is_new


def get_jobs(status=None, relevant_only=True, limit=50, offset=0, search_query=None):
    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM jobs WHERE 1=1"
    params = []

    if status:
        query += " AND status = ?"
        params.append(status)

    if relevant_only:
        query += " AND is_relevant = 1"

    if search_query:
        query += " AND (clean_text LIKE ? OR channel LIKE ? OR IFNULL(contact, '') LIKE ?)"
        like = f"%{search_query}%"
        params.extend([like, like, like])

    # Clamp pagination
    try:
        limit = max(1, min(int(limit), 200))
    except (TypeError, ValueError):
        limit = 50
    try:
        offset = max(0, int(offset))
    except (TypeError, ValueError):
        offset = 0

    query += " ORDER BY timestamp DESC, id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def count_jobs(status=None, relevant_only=True, search_query=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = "SELECT COUNT(*) FROM jobs WHERE 1=1"
    params = []
    if status:
        query += " AND status = ?"
        params.append(status)
    if relevant_only:
        query += " AND is_relevant = 1"
    if search_query:
        query += " AND (clean_text LIKE ? OR channel LIKE ? OR IFNULL(contact, '') LIKE ?)"
        like = f"%{search_query}%"
        params.extend([like, like, like])
    cursor.execute(query, params)
    count = cursor.fetchone()[0]
    conn.close()
    return count


def count_unread():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM jobs WHERE is_relevant = 1 AND status = 'new'"
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN is_relevant = 1 THEN 1 ELSE 0 END) AS relevant,
            SUM(CASE WHEN is_relevant = 1 AND status = 'new' THEN 1 ELSE 0 END) AS unread,
            SUM(CASE WHEN status = 'interested' THEN 1 ELSE 0 END) AS interested,
            SUM(CASE WHEN status = 'replied' THEN 1 ELSE 0 END) AS replied
        FROM jobs
        """
    )
    row = cursor.fetchone()
    conn.close()
    return {
        "total": row["total"] or 0,
        "relevant": row["relevant"] or 0,
        "unread": row["unread"] or 0,
        "interested": row["interested"] or 0,
        "replied": row["replied"] or 0,
    }


def update_job_status(job_id, status):
    if status not in VALID_STATUSES:
        return False
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))
    updated = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def update_job_pitch(job_id, pitch_draft):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE jobs SET pitch_draft = ? WHERE id = ?", (pitch_draft, job_id)
    )
    conn.commit()
    conn.close()


def get_job_by_id(job_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
