"""
database.py — SQLite persistence layer for StudyBuddy
"""

import os
import sqlite3
from datetime import datetime, date, timedelta

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "studybuddy.db")


def get_db():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            color TEXT DEFAULT '#7c3aed',
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL,
            score REAL NOT NULL,
            max_score REAL DEFAULT 100,
            test_name TEXT DEFAULT 'Test',
            date TEXT DEFAULT (date('now')),
            FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS study_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL,
            duration_sec INTEGER NOT NULL,
            date TEXT DEFAULT (date('now')),
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS timetable (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day INTEGER NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            subject_name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS daily_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL UNIQUE,
            target_minutes INTEGER NOT NULL DEFAULT 180
        );
    """)
    conn.commit()
    conn.close()


# ── Subjects ─────────────────────────────────────────────
def get_subjects():
    conn = get_db()
    rows = conn.execute("SELECT * FROM subjects ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_subject(name, color="#7c3aed"):
    conn = get_db()
    try:
        conn.execute("INSERT INTO subjects (name, color) VALUES (?, ?)", (name, color))
        conn.commit()
        sid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.close()
        return sid
    except sqlite3.IntegrityError:
        conn.close()
        return None


def delete_subject(sid):
    conn = get_db()
    conn.execute("DELETE FROM subjects WHERE id=?", (sid,))
    conn.commit()
    conn.close()


# ── Marks ────────────────────────────────────────────────
def add_mark(subject_id, score, max_score=100, test_name="Test", dt=None):
    conn = get_db()
    dt = dt or date.today().isoformat()
    conn.execute(
        "INSERT INTO marks (subject_id, score, max_score, test_name, date) VALUES (?,?,?,?,?)",
        (subject_id, score, max_score, test_name, dt),
    )
    conn.commit()
    conn.close()


def get_marks(subject_id=None):
    conn = get_db()
    if subject_id:
        rows = conn.execute(
            "SELECT m.*, s.name as subject_name, s.color FROM marks m JOIN subjects s ON m.subject_id=s.id WHERE m.subject_id=? ORDER BY m.date",
            (subject_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT m.*, s.name as subject_name, s.color FROM marks m JOIN subjects s ON m.subject_id=s.id ORDER BY m.date"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Study Sessions ───────────────────────────────────────
def add_session(subject_id, duration_sec, dt=None):
    conn = get_db()
    dt = dt or date.today().isoformat()
    conn.execute(
        "INSERT INTO study_sessions (subject_id, duration_sec, date) VALUES (?,?,?)",
        (subject_id, duration_sec, dt),
    )
    conn.commit()
    conn.close()


def get_sessions(dt=None, days=None):
    conn = get_db()
    if dt:
        rows = conn.execute(
            "SELECT ss.*, s.name as subject_name, s.color FROM study_sessions ss JOIN subjects s ON ss.subject_id=s.id WHERE ss.date=? ORDER BY ss.created_at",
            (dt,),
        ).fetchall()
    elif days:
        start = (date.today() - timedelta(days=days)).isoformat()
        rows = conn.execute(
            "SELECT ss.*, s.name as subject_name, s.color FROM study_sessions ss JOIN subjects s ON ss.subject_id=s.id WHERE ss.date>=? ORDER BY ss.date",
            (start,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT ss.*, s.name as subject_name, s.color FROM study_sessions ss JOIN subjects s ON ss.subject_id=s.id ORDER BY ss.date"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Timetable ────────────────────────────────────────────
def get_timetable():
    conn = get_db()
    rows = conn.execute("SELECT * FROM timetable ORDER BY day, start_time").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_timetable_entry(day, start_time, end_time, subject_name):
    conn = get_db()
    conn.execute(
        "INSERT INTO timetable (day, start_time, end_time, subject_name) VALUES (?,?,?,?)",
        (day, start_time, end_time, subject_name),
    )
    conn.commit()
    conn.close()


def delete_timetable_entry(eid):
    conn = get_db()
    conn.execute("DELETE FROM timetable WHERE id=?", (eid,))
    conn.commit()
    conn.close()


# ── Daily Goals ──────────────────────────────────────────
def set_daily_goal(dt, target_minutes):
    conn = get_db()
    conn.execute(
        "INSERT INTO daily_goals (date, target_minutes) VALUES (?,?) ON CONFLICT(date) DO UPDATE SET target_minutes=?",
        (dt, target_minutes, target_minutes),
    )
    conn.commit()
    conn.close()


def get_daily_goal(dt=None):
    conn = get_db()
    dt = dt or date.today().isoformat()
    row = conn.execute("SELECT * FROM daily_goals WHERE date=?", (dt,)).fetchone()
    conn.close()
    return dict(row) if row else {"date": dt, "target_minutes": 180}


# ── Analytics helpers ────────────────────────────────────
def get_streak():
    conn = get_db()
    rows = conn.execute(
        "SELECT DISTINCT date FROM study_sessions ORDER BY date DESC"
    ).fetchall()
    conn.close()
    if not rows:
        return 0
    dates = [datetime.strptime(r["date"], "%Y-%m-%d").date() for r in rows]
    today = date.today()
    if dates[0] != today and dates[0] != today - timedelta(days=1):
        return 0
    streak = 1
    for i in range(1, len(dates)):
        if dates[i - 1] - dates[i] == timedelta(days=1):
            streak += 1
        else:
            break
    return streak


def get_weekly_study(weeks_ago=0):
    start = date.today() - timedelta(days=date.today().weekday() + 7 * weeks_ago)
    end = start + timedelta(days=6)
    conn = get_db()
    rows = conn.execute(
        "SELECT date, SUM(duration_sec) as total FROM study_sessions WHERE date BETWEEN ? AND ? GROUP BY date",
        (start.isoformat(), end.isoformat()),
    ).fetchall()
    conn.close()
    return {r["date"]: r["total"] for r in rows}

def get_total_study_sec():
    conn = get_db()
    row = conn.execute("SELECT COALESCE(SUM(duration_sec), 0) as total FROM study_sessions").fetchone()
    conn.close()
    return row["total"]


def get_subject_stats():
    conn = get_db()
    subjects = conn.execute("SELECT * FROM subjects ORDER BY name").fetchall()
    result = []
    for s in subjects:
        sid = s["id"]
        marks = conn.execute(
            "SELECT score, max_score, date FROM marks WHERE subject_id=? ORDER BY date",
            (sid,),
        ).fetchall()
        total_study = conn.execute(
            "SELECT COALESCE(SUM(duration_sec),0) as total FROM study_sessions WHERE subject_id=?",
            (sid,),
        ).fetchone()["total"]
        result.append({
            "id": sid,
            "name": s["name"],
            "color": s["color"],
            "marks": [dict(m) for m in marks],
            "total_study_sec": total_study,
        })
    conn.close()
    return result


def get_badges():
    streak = get_streak()
    conn = get_db()
    total_sessions = conn.execute("SELECT COUNT(*) as c FROM study_sessions").fetchone()["c"]
    total_subjects = conn.execute("SELECT COUNT(*) as c FROM subjects").fetchone()["c"]
    total_marks = conn.execute("SELECT COUNT(*) as c FROM marks").fetchone()["c"]
    conn.close()
    badges = []
    if total_sessions >= 1:
        badges.append({"icon": "star", "title": "First Session", "desc": "Completed your first study session"})
    if streak >= 3:
        badges.append({"icon": "fire", "title": "3-Day Streak", "desc": "Studied 3 days in a row"})
    if streak >= 7:
        badges.append({"icon": "trophy", "title": "Week Warrior", "desc": "7-day study streak!"})
    if streak >= 14:
        badges.append({"icon": "crown", "title": "Unstoppable", "desc": "14-day streak!"})
    if total_sessions >= 10:
        badges.append({"icon": "zap", "title": "Dedicated", "desc": "10+ study sessions logged"})
    if total_subjects >= 3:
        badges.append({"icon": "books", "title": "Well-Rounded", "desc": "Tracking 3+ subjects"})
    if total_marks >= 5:
        badges.append({"icon": "chart", "title": "Test Taker", "desc": "Logged 5+ test scores"})
    return badges
