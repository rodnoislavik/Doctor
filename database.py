# database.py
import sqlite3
from datetime import datetime

DB_FILE = "health.db"

def get_conn():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    # users
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        water_goal INTEGER DEFAULT 8
    );
    """)
    # reminders (general)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS reminders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        text TEXT,
        time TEXT, -- HH:MM or NULL for one-shot
        type TEXT, -- generic type: reminder/med/alarm
        active INTEGER DEFAULT 1
    );
    """)
    # meds (structured)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS meds (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT,
        time TEXT, -- HH:MM
        active INTEGER DEFAULT 1
    );
    """)
    # alarms (one-off or repeating at HH:MM)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS alarms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        time TEXT,
        label TEXT,
        active INTEGER DEFAULT 1
    );
    """)
    # water logs
    cur.execute("""
    CREATE TABLE IF NOT EXISTS water_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        date TEXT, -- YYYY-MM-DD
        count INTEGER
    );
    """)
    # symptoms / diary
    cur.execute("""
    CREATE TABLE IF NOT EXISTS symptoms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        date TEXT,
        text TEXT
    );
    """)
    # tasks
    cur.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        text TEXT,
        done INTEGER DEFAULT 0
    );
    """)
    # logs
    cur.execute("""
    CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT,
        user_id INTEGER,
        action TEXT,
        detail TEXT
    );
    """)
    conn.commit()
    conn.close()

# --- Users ---
def ensure_user(user_id, username=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
    if cur.fetchone() is None:
        cur.execute("INSERT INTO users (user_id, username) VALUES (?, ?)", (user_id, username))
        conn.commit()
    else:
        if username:
            cur.execute("UPDATE users SET username=? WHERE user_id=?", (username, user_id))
            conn.commit()
    conn.close()

def set_water_goal(user_id, goal):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE users SET water_goal=? WHERE user_id=?", (goal, user_id))
    conn.commit()
    conn.close()

def get_water_goal(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT water_goal FROM users WHERE user_id=?", (user_id,))
    r = cur.fetchone()
    conn.close()
    return r["water_goal"] if r else 8

# --- Reminders / meds / alarms CRUD ---
def add_reminder(user_id, text, time=None, rtype="reminder"):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO reminders (user_id, text, time, type) VALUES (?, ?, ?, ?)",
                (user_id, text, time, rtype))
    conn.commit()
    nid = cur.lastrowid
    conn.close()
    return nid

def get_active_reminders():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM reminders WHERE active=1")
    rows = cur.fetchall()
    conn.close()
    return rows

def deactivate_reminder(rem_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE reminders SET active=0 WHERE id=?", (rem_id,))
    conn.commit()
    conn.close()

def add_med(user_id, name, time):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO meds (user_id, name, time) VALUES (?, ?, ?)", (user_id, name, time))
    conn.commit()
    nid = cur.lastrowid
    conn.close()
    return nid

def get_active_meds():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM meds WHERE active=1")
    rows = cur.fetchall()
    conn.close()
    return rows

def add_alarm(user_id, time, label):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO alarms (user_id, time, label) VALUES (?, ?, ?)", (user_id, time, label))
    conn.commit()
    nid = cur.lastrowid
    conn.close()
    return nid

def get_active_alarms():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM alarms WHERE active=1")
    rows = cur.fetchall()
    conn.close()
    return rows

# --- Water logs ---
def add_water_log(user_id, date, count=1):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, count FROM water_logs WHERE user_id=? AND date=?", (user_id, date))
    r = cur.fetchone()
    if r:
        cur.execute("UPDATE water_logs SET count=? WHERE id=?", (r["count"] + count, r["id"]))
    else:
        cur.execute("INSERT INTO water_logs (user_id, date, count) VALUES (?, ?, ?)", (user_id, date, count))
    conn.commit()
    conn.close()

def get_water_for_date(user_id, date):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT count FROM water_logs WHERE user_id=? AND date=?", (user_id, date))
    r = cur.fetchone()
    conn.close()
    return r["count"] if r else 0

def get_water_range(user_id, date_from, date_to):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT date, count FROM water_logs WHERE user_id=? AND date BETWEEN ? AND ? ORDER BY date",
                (user_id, date_from, date_to))
    rows = cur.fetchall()
    conn.close()
    return rows

# --- Symptoms ---
def add_symptom(user_id, text):
    date = datetime.now().strftime("%Y-%m-%d")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO symptoms (user_id, date, text) VALUES (?, ?, ?)", (user_id, date, text))
    conn.commit()
    conn.close()

def get_symptoms_for_date(user_id, date):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT text FROM symptoms WHERE user_id=? AND date=?", (user_id, date))
    rows = cur.fetchall()
    conn.close()
    return [r["text"] for r in rows]

# --- Tasks ---
def add_task(user_id, text):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO tasks (user_id, text) VALUES (?, ?)", (user_id, text))
    conn.commit()
    nid = cur.lastrowid
    conn.close()
    return nid

def list_tasks(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, text, done FROM tasks WHERE user_id=?", (user_id,))
    rows = cur.fetchall()
    conn.close()
    return rows

def set_task_done(task_id, done=1):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET done=? WHERE id=?", (done, task_id))
    conn.commit()
    conn.close()

# --- Logs ---
def add_log(user_id, action, detail=""):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO logs (ts, user_id, action, detail) VALUES (?, ?, ?, ?)",
                (datetime.now().isoformat(), user_id, action, detail))
    conn.commit()
    conn.close()

