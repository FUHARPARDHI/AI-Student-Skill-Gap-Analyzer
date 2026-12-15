import sqlite3
import json
import os
from datetime import datetime
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), "resume_analyzer.db")

SORT_ORDER_MAP = {
    "newest": "id DESC",
    "score_desc": "score DESC, id DESC",
    "score_asc": "score ASC, id DESC",
}


@contextmanager
def get_db():
    """Context manager for SQLite connections that guarantees closing."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _row_to_dict(row):
    """Converts a sqlite3.Row into a Python dictionary with parsed JSON fields."""
    row_keys = row.keys()
    return {
        "id": row["id"],
        "filename": row["filename"],
        "stored_filename": row["stored_filename"] if "stored_filename" in row_keys else "",
        "job_title": row["job_title"],
        "score": row["score"],
        "matched_skills": json.loads(row["matched_skills"]),
        "missing_skills": json.loads(row["missing_skills"]),
        "all_resume_skills": json.loads(row["all_resume_skills"]) if "all_resume_skills" in row_keys and row["all_resume_skills"] else [],
        "suggestions": json.loads(row["suggestions"]),
        "resume_text_preview": row["resume_text_preview"],
        "jd_preview": row["jd_preview"],
        "created_at": row["created_at"],
    }


def init_db():
    """Initializes the database table and runs safe column migrations if needed."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                stored_filename TEXT DEFAULT '',
                job_title TEXT,
                score INTEGER NOT NULL,
                matched_skills TEXT NOT NULL,
                missing_skills TEXT NOT NULL,
                all_resume_skills TEXT NOT NULL DEFAULT '[]',
                suggestions TEXT NOT NULL,
                resume_text_preview TEXT,
                jd_preview TEXT,
                created_at TEXT NOT NULL
            )
        ''')
        cursor.execute("PRAGMA table_info(analyses)")
        existing_cols = {col["name"] for col in cursor.fetchall()}
        if "all_resume_skills" not in existing_cols:
            cursor.execute("ALTER TABLE analyses ADD COLUMN all_resume_skills TEXT NOT NULL DEFAULT '[]'")
        if "stored_filename" not in existing_cols:
            cursor.execute("ALTER TABLE analyses ADD COLUMN stored_filename TEXT DEFAULT ''")
        conn.commit()


def save_analysis(
    filename,
    job_title,
    score,
    matched_skills,
    missing_skills,
    suggestions,
    resume_text_preview="",
    jd_preview="",
    all_resume_skills=None,
    stored_filename="",
):
    """Saves an analysis record into the database and returns the new record ID."""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    all_skills = all_resume_skills if all_resume_skills is not None else []
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO analyses (
                filename, stored_filename, job_title, score,
                matched_skills, missing_skills, all_resume_skills,
                suggestions, resume_text_preview, jd_preview, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            filename,
            stored_filename or "",
            job_title or "General Role",
            int(score),
            json.dumps(matched_skills),
            json.dumps(missing_skills),
            json.dumps(all_skills),
            json.dumps(suggestions),
            resume_text_preview[:5000],
            jd_preview[:5000],
            created_at,
        ))
        conn.commit()
        return cursor.lastrowid


def get_all_analyses(search_query="", sort_by="newest"):
    """Retrieves past analyses with optional search filter and sort order."""
    order_clause = SORT_ORDER_MAP.get(sort_by, "id DESC")
    query = (search_query or "").strip().lower()

    with get_db() as conn:
        cursor = conn.cursor()
        if query:
            like_pattern = f"%{query}%"
            cursor.execute(
                f"SELECT * FROM analyses WHERE LOWER(job_title) LIKE ? OR LOWER(filename) LIKE ? ORDER BY {order_clause}",
                (like_pattern, like_pattern),
            )
        else:
            cursor.execute(f"SELECT * FROM analyses ORDER BY {order_clause}")
        rows = cursor.fetchall()
        return [_row_to_dict(row) for row in rows]


def get_analysis_by_id(analysis_id):
    """Retrieves a single analysis by its ID."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return _row_to_dict(row)


def get_stats():
    """Returns summary counts and score statistics across all saved analyses."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) AS total, COALESCE(ROUND(AVG(score), 1), 0) AS avg_score, COALESCE(MAX(score), 0) AS best_score FROM analyses"
        )
        row = cursor.fetchone()
        return {
            "total": row["total"],
            "avg_score": row["avg_score"],
            "best_score": row["best_score"],
        }


def delete_analysis(analysis_id):
    """Deletes an analysis entry by ID."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
        conn.commit()
        return cursor.rowcount > 0


def clear_all_analyses():
    """Clears all analyses from the database."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM analyses")
        conn.commit()
        return True
