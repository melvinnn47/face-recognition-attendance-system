from flask import Flask, render_template, request, send_file, redirect, url_for, flash, jsonify
import sqlite3
from datetime import date, datetime, timedelta
import os
import csv
import io
import pickle
import sys

app = Flask(__name__)
app.secret_key = "attendai-secret-key"

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE  = os.path.join(BASE_DIR, "database", "attendance.db")
ENCODINGS = os.path.join(BASE_DIR, "encodings", "faces.pkl")

# ── DB helper ─────────────────────────────────────────────────────────────────

def query_db(query, args=(), one=False):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cur  = conn.cursor()
    cur.execute(query, args)
    rv   = cur.fetchall()
    conn.close()
    return (rv[0] if rv else None) if one else rv

def write_db(query, args=()):
    conn = sqlite3.connect(DATABASE)
    cur  = conn.cursor()
    cur.execute(query, args)
    conn.commit()
    conn.close()

# ── Encodings helper ──────────────────────────────────────────────────────────

def load_encodings():
    if not os.path.exists(ENCODINGS):
        return {"names": [], "encodings": []}
    with open(ENCODINGS, "rb") as f:
        return pickle.load(f)

def save_encodings(data):
    with open(ENCODINGS, "wb") as f:
        pickle.dump(data, f)

# ── Dashboard stats ───────────────────────────────────────────────────────────

def get_stats(date_from=None, date_to=None, search=None):
    today_str = date.today().strftime("%Y-%m-%d")
    date_from = date_from or today_str
    date_to   = date_to   or today_str
    if date_from > date_to:
        date_from, date_to = date_to, date_from
    is_range = date_from != date_to

    total_people = query_db("SELECT COUNT(DISTINCT name) as c FROM attendance", one=True)["c"]
    range_count  = query_db("SELECT COUNT(DISTINCT name) as c FROM attendance WHERE date BETWEEN ? AND ?",
                            (date_from, date_to), one=True)["c"]
    absent_count = total_people - range_count

    total_days_r = query_db("SELECT COUNT(DISTINCT date) as c FROM attendance", one=True)
    total_days   = total_days_r["c"] if total_days_r["c"] > 0 else 1

    range_days_r = query_db("SELECT COUNT(DISTINCT date) as c FROM attendance WHERE date BETWEEN ? AND ?",
                            (date_from, date_to), one=True)["c"]
    range_days   = range_days_r if range_days_r > 0 else 1

    per_person_raw = query_db(
        "SELECT name, COUNT(DISTINCT date) as days FROM attendance WHERE date BETWEEN ? AND ? GROUP BY name ORDER BY days DESC",
        (date_from, date_to))
    per_person = [{"name": r["name"], "days": r["days"],
                   "pct": round(r["days"] / range_days * 100, 1)} for r in per_person_raw]

    base_q = "SELECT name, date, time, status FROM attendance WHERE date BETWEEN ? AND ?"
    args   = (date_from, date_to)
    if search:
        base_q += " AND name LIKE ?"
        args    = (date_from, date_to, f"%{search}%")
    range_records = query_db(base_q + " ORDER BY date DESC, time DESC", args)

    trend = []
    end = datetime.strptime(date_to, "%Y-%m-%d")
    for i in range(6, -1, -1):
        d = (end - timedelta(days=i)).strftime("%Y-%m-%d")
        c = query_db("SELECT COUNT(*) as c FROM attendance WHERE date = ?", (d,), one=True)["c"]
        trend.append({"date": d, "count": c})

    return dict(total_people=total_people, today_count=range_count, absent_count=absent_count,
                per_person=per_person, range_records=range_records, trend=trend,
                date_from=date_from, date_to=date_to, total_days=total_days,
                range_days=range_days, is_range=is_range)

# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    today_str = date.today().strftime("%Y-%m-%d")
    stats = get_stats(request.args.get("date_from", today_str),
                      request.args.get("date_to",   today_str),
                      request.args.get("search", "").strip())
    return render_template("index.html", **stats,
                           search=request.args.get("search", "").strip(),
                           active="dashboard")

# ── Students page ─────────────────────────────────────────────────────────────

@app.route("/students")
def students():
    data    = load_encodings()
    # unique names with count
    from collections import Counter
    counts  = Counter(data["names"])
    students = [{"name": n, "encodings": c} for n, c in counts.items()]
    return render_template("students.html", students=students, active="students")

@app.route("/students/delete", methods=["POST"])
def delete_student():
    name = request.form.get("name", "").strip()
    if not name:
        flash("No name provided.", "error")
        return redirect(url_for("students"))

    data = load_encodings()
    new_names = []
    new_encs  = []
    removed   = 0
    for n, e in zip(data["names"], data["encodings"]):
        if n == name:
            removed += 1
        else:
            new_names.append(n)
            new_encs.append(e)

    save_encodings({"names": new_names, "encodings": new_encs})
    flash(f"Deleted {name} ({removed} encoding{'s' if removed!=1 else ''} removed).", "success")
    return redirect(url_for("students"))

# ── Register page (webcam trigger only — actual capture via register.py) ──────

@app.route("/register")
def register():
    return render_template("register.html", active="register")

@app.route("/register/run", methods=["POST"])
def register_run():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Please enter a name.", "error")
        return redirect(url_for("register"))

    # Launch register.py as subprocess
    import subprocess, sys
    reg_path = os.path.join(BASE_DIR, "register.py")
    try:
        result = subprocess.run(
            [sys.executable, reg_path],
            input=name + "\n",
            text=True,
            capture_output=True,
            timeout=60
        )
        if "SUCCESS" in result.stdout:
            flash(f"Face registered successfully for {name}!", "success")
        else:
            flash(f"Registration output: {result.stdout or result.stderr}", "info")
    except subprocess.TimeoutExpired:
        flash("Registration timed out. Please try again.", "error")
    except Exception as e:
        flash(f"Error: {e}", "error")

    return redirect(url_for("students"))

# ── Manual attendance ─────────────────────────────────────────────────────────

@app.route("/manual")
def manual():
    data     = load_encodings()
    from collections import Counter
    names    = list(Counter(data["names"]).keys())
    today    = date.today().strftime("%Y-%m-%d")
    return render_template("manual.html", names=names, today=today, active="manual")

@app.route("/manual/mark", methods=["POST"])
def manual_mark():
    name        = request.form.get("name", "").strip()
    mark_date   = request.form.get("mark_date", date.today().strftime("%Y-%m-%d"))
    mark_time   = request.form.get("mark_time", datetime.now().strftime("%H:%M:%S"))
    status      = request.form.get("status", "Present")

    if not name:
        flash("Please select a student.", "error")
        return redirect(url_for("manual"))

    existing = query_db(
        "SELECT id FROM attendance WHERE name = ? AND date = ?", (name, mark_date), one=True)
    if existing:
        flash(f"{name} already has attendance marked on {mark_date}.", "error")
        return redirect(url_for("manual"))

    write_db("INSERT INTO attendance (name, date, time, status) VALUES (?, ?, ?, ?)",
             (name, mark_date, mark_time, status))
    flash(f"Attendance marked: {name} — {status} on {mark_date} at {mark_time}.", "success")
    return redirect(url_for("manual"))

# ── Export ────────────────────────────────────────────────────────────────────

@app.route("/export")
def export():
    today_str = date.today().strftime("%Y-%m-%d")
    date_from = request.args.get("date_from", today_str)
    date_to   = request.args.get("date_to",   today_str)
    search    = request.args.get("search", "").strip()

    args = (date_from, date_to)
    q    = "SELECT name, date, time, status FROM attendance WHERE date BETWEEN ? AND ?"
    if search:
        q += " AND name LIKE ?"
        args = (date_from, date_to, f"%{search}%")
    records = query_db(q + " ORDER BY date DESC, time DESC", args)

    out = io.StringIO()
    w   = csv.writer(out)
    w.writerow(["Name", "Date", "Time", "Status"])
    for r in records:
        w.writerow([r["name"], r["date"], r["time"], r["status"]])
    out.seek(0)
    return send_file(io.BytesIO(out.getvalue().encode()), mimetype="text/csv",
                     as_attachment=True,
                     download_name=f"attendance_{date_from}_to_{date_to}.csv")

if __name__ == "__main__":
    app.run(debug=True)
