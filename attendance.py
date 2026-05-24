import sqlite3
from datetime import datetime, date
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "database", "attendance.db")

def init_db():
    """Create the attendance table if it doesn't exist"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            status TEXT DEFAULT 'Present'
        )
    ''')
    conn.commit()
    conn.close()
    print("[INFO] Database ready.")

def mark_attendance(name):
    """Mark attendance only once per person per day"""
    if name == "Unknown":
        return

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    today = date.today().strftime("%Y-%m-%d")
    now = datetime.now().strftime("%H:%M:%S")

    # Check if already marked today
    cursor.execute('''
        SELECT * FROM attendance WHERE name = ? AND date = ?
    ''', (name, today))
    record = cursor.fetchone()

    if record:
        print(f"[INFO] {name} already marked present today.")
    else:
        cursor.execute('''
            INSERT INTO attendance (name, date, time, status)
            VALUES (?, ?, ?, ?)
        ''', (name, today, now, "Present"))
        conn.commit()
        print(f"[SUCCESS] Attendance marked for {name} at {now}")

    conn.close()

def get_today_attendance():
    """Fetch today's attendance records"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    today = date.today().strftime("%Y-%m-%d")
    cursor.execute('SELECT name, time, status FROM attendance WHERE date = ?', (today,))
    records = cursor.fetchall()
    conn.close()
    return records

def get_all_attendance():
    """Fetch all attendance records"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('SELECT name, date, time, status FROM attendance ORDER BY date DESC, time DESC')
    records = cursor.fetchall()
    conn.close()
    return records

# Initialize DB when this file is run directly
if __name__ == "__main__":
    init_db()
    print("Today's attendance:", get_today_attendance())