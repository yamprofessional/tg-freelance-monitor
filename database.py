import sqlite3
import hashlib
from datetime import datetime
from config import DB_PATH

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create jobs table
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
        status TEXT DEFAULT 'new', -- 'new', 'interested', 'ignored', 'replied'
        pitch_draft TEXT,
        contact TEXT,
        url TEXT,
        UNIQUE(channel, message_id)
    )
    """)
    conn.commit()
    conn.close()

def save_job(channel, message_id, raw_text, clean_text, crawled_description, timestamp, is_relevant, contact, url):
    conn = get_db_connection()
    cursor = conn.cursor()
    scraped_at = datetime.now().isoformat()
    is_new = False
    
    try:
        # Check if row exists
        cursor.execute("SELECT id FROM jobs WHERE channel = ? AND message_id = ?", (channel, message_id))
        row = cursor.fetchone()
        
        if row:
            cursor.execute("""
            UPDATE jobs SET
                raw_text = ?,
                clean_text = ?,
                crawled_description = COALESCE(?, crawled_description),
                is_relevant = ?,
                contact = ?,
                url = ?
            WHERE id = ?
            """, (raw_text, clean_text, crawled_description, is_relevant, contact, url, row['id']))
            is_new = False
        else:
            cursor.execute("""
            INSERT INTO jobs (channel, message_id, raw_text, clean_text, crawled_description, timestamp, scraped_at, is_relevant, contact, url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (channel, message_id, raw_text, clean_text, crawled_description, timestamp, scraped_at, is_relevant, contact, url))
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
        query += " AND (clean_text LIKE ? OR channel LIKE ?)"
        params.append(f"%{search_query}%")
        params.append(f"%{search_query}%")
        
    query += " ORDER BY timestamp DESC, id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def update_job_status(job_id, status):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))
    conn.commit()
    conn.close()

def update_job_pitch(job_id, pitch_draft):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE jobs SET pitch_draft = ? WHERE id = ?", (pitch_draft, job_id))
    conn.commit()
    conn.close()

def get_job_by_id(job_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

# Initialize db if database.py is run directly
if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
