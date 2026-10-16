"""
Persistent SQLite database for QlikHunter.
Tracks discovered jobs, evaluation statuses, and notification history to eliminate stale duplicate alerts.
"""

import os
import sqlite3
import hashlib
from datetime import datetime, timedelta
import logging

logger = logging.getLogger("QlikHunter.DB")

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hunter_history.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT,
                source TEXT,
                url TEXT,
                salary TEXT,
                date_posted TEXT,
                description TEXT,
                first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                eval_status TEXT,          -- 'matched', 'skipped', 'pending'
                eval_reason TEXT,
                notified_at TIMESTAMP      -- NULL if not yet alerted, timestamp when included in report
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_notified ON jobs(notified_at);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(eval_status);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_posted ON jobs(date_posted);")
        conn.commit()

def generate_job_id(title, company, url=""):
    """Stable unique hash for a job."""
    raw = f"{str(title).lower().strip()}|{str(company).lower().strip()}|{str(url).strip()}"
    return hashlib.md5(raw.encode()).hexdigest()

def is_job_notified(job_id):
    """Check if a job has already been alerted to the user in a previous report."""
    with get_connection() as conn:
        row = conn.execute("SELECT notified_at FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return bool(row and row["notified_at"])

def get_job(job_id):
    """Retrieve existing job record if present."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None

def record_job(job):
    """
    Insert or update a job in the database.
    Preserves eval_status and notified_at if already set.
    """
    job_id = job.get("id") or generate_job_id(job.get("title", ""), job.get("company", ""), job.get("url", ""))
    job["id"] = job_id
    
    with get_connection() as conn:
        existing = conn.execute("SELECT id, eval_status, eval_reason, notified_at FROM jobs WHERE id = ?", (job_id,)).fetchone()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if existing:
            # Update last_seen_at and fill missing fields
            eval_status = job.get("eval_status") or existing["eval_status"]
            eval_reason = job.get("eval_reason") or existing["eval_reason"]
            notified_at = existing["notified_at"]
            
            conn.execute("""
                UPDATE jobs 
                SET last_seen_at = ?,
                    eval_status = COALESCE(?, eval_status),
                    eval_reason = COALESCE(?, eval_reason),
                    url = CASE WHEN (url IS NULL OR url = '' OR url = '#') THEN ? ELSE url END
                WHERE id = ?
            """, (now, eval_status, eval_reason, job.get("url", ""), job_id))
        else:
            conn.execute("""
                INSERT INTO jobs (
                    id, title, company, location, source, url, salary, 
                    date_posted, description, first_seen_at, last_seen_at, 
                    eval_status, eval_reason, notified_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job_id,
                job.get("title", ""),
                job.get("company", ""),
                job.get("location", ""),
                job.get("source", ""),
                job.get("url", ""),
                job.get("salary", ""),
                job.get("date_posted", ""),
                job.get("description", "")[:4000],
                now,
                now,
                job.get("eval_status", "pending"),
                job.get("eval_reason", ""),
                None
            ))
        conn.commit()
    return job_id

def update_job_eval(job_id, is_match, reason):
    """Update evaluation result for a job."""
    status = "matched" if is_match else "skipped"
    with get_connection() as conn:
        conn.execute("""
            UPDATE jobs 
            SET eval_status = ?, eval_reason = ? 
            WHERE id = ?
        """, (status, reason, job_id))
        conn.commit()

def mark_jobs_notified(job_ids):
    """Mark a list of job IDs as notified in today's report."""
    if not job_ids:
        return
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        conn.executemany("UPDATE jobs SET notified_at = ? WHERE id = ?", [(now, jid) for jid in job_ids])
        conn.commit()

def get_unnotified_matches():
    """Fetch all matching jobs that haven't been alerted yet."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM jobs 
            WHERE eval_status = 'matched' AND notified_at IS NULL
            ORDER BY date_posted DESC, first_seen_at DESC
        """).fetchall()
        return [dict(r) for r in rows]

def get_recent_matches(days=3, limit=10):
    """Fetch recently notified matching jobs for context if today has 0 new matches."""
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM jobs 
            WHERE eval_status = 'matched' AND notified_at >= ?
            ORDER BY notified_at DESC
            LIMIT ?
        """, (cutoff, limit)).fetchall()
        return [dict(r) for r in rows]

# Initialize schema immediately on import
init_db()


def get_today_matches():
    """Fetch all matching jobs notified today (since 00:00:00)."""
    today_start = datetime.now().strftime("%Y-%m-%d 00:00:00")
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM jobs 
            WHERE eval_status = 'matched' AND notified_at >= ?
            ORDER BY notified_at DESC
        """, (today_start,)).fetchall()
        return [dict(r) for r in rows]
