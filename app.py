from contextlib import closing
from uuid import uuid4
from problems import PROBLEMS
import sqlite3
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

DATABASE = "progrow.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS study_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            problem_name TEXT NOT NULL,
            is_correct INTEGER NOT NULL,
            solve_time INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    columns = {row["name"] for row in conn.execute("PRAGMA table_info(study_history)")}
    for name, kind in dict(attempt="TEXT", difficulty="INTEGER", topic="TEXT",
                           algorithm="TEXT", weakness="TEXT", outcome="TEXT").items():
        if name not in columns:
            conn.execute(f"ALTER TABLE study_history ADD COLUMN {name} {kind}")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS attempt_id ON study_history(attempt)")
    conn.commit()
    conn.close()


LIMIT = 900


def next_level(last):
    if not last or not last["difficulty"]:
        return 1
    level = last["difficulty"]
    if not last["is_correct"]:
        return max(1, level - 1)
    return min(3, level + int(last["solve_time"] <= LIMIT * 2 // 3))


@app.get("/")
def index():
    with closing(get_db()) as db:
        history = db.execute("""
            SELECT *, datetime(created_at, '+9 hours') AS jst
            FROM study_history ORDER BY id DESC LIMIT 10
        """).fetchall()
        stats = db.execute("""
            SELECT count(*) AS total, coalesce(sum(is_correct), 0) AS solved
            FROM study_history
        """).fetchone()
        topics = db.execute("""
            SELECT topic, count(*) AS total, sum(is_correct) AS solved,
                   round(avg(solve_time)) AS seconds
            FROM study_history WHERE topic IS NOT NULL GROUP BY topic
            ORDER BY avg(is_correct), seconds DESC
        """).fetchall()
    last = history[0] if history else None
    return render_template("index.html", history=history, stats=stats, topics=topics,
                           level=next_level(last), initial=not last or not last["difficulty"])


@app.get("/challenge")
def challenge():
    with closing(get_db()) as db:
        last = db.execute("SELECT * FROM study_history ORDER BY id DESC LIMIT 1").fetchone()
        seen = dict(db.execute("SELECT problem_name, max(id) FROM study_history GROUP BY problem_name"))
    level = next_level(last)
    if not last or not last["difficulty"]:
        level = request.args.get("level", 1, type=int)
        if level not in (1, 2, 3):
            level = 1
    pool = [p for p in PROBLEMS.values() if p["level"] == level]
    problem = min(pool, key=lambda p: seen.get(p["name"], 0))
    return render_template("challenge.html", p=problem, attempt=uuid4().hex, limit=LIMIT)


@app.post("/save_result")
def save_result():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="JSON が必要です"), 400
    p = PROBLEMS.get(str(data.get("problem")))
    seconds = data.get("solve_time")
    outcome = data.get("outcome")
    attempt = data.get("attempt")
    notes = [data.get(k, "") for k in ("algorithm", "weakness")]
    if (not p or type(seconds) is not int or not 0 <= seconds <= LIMIT
            or outcome not in ("correct", "timeout", "stop")
            or not isinstance(attempt, str) or len(attempt) != 32
            or any(not isinstance(s, str) or len(s) > 300 for s in notes)):
        return jsonify(error="記録内容を確認してください"), 400

    # 自動保存後の振り返りや再送では同じ挑戦のメモだけを更新する。
    with closing(get_db()) as db, db:
        db.execute("""
            INSERT INTO study_history
            (attempt, problem_name, difficulty, topic, is_correct, solve_time,
             outcome, algorithm, weakness) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(attempt) DO UPDATE SET
                algorithm=excluded.algorithm, weakness=excluded.weakness
        """, (attempt, p["name"], p["level"], p["topic"], outcome == "correct",
              seconds, outcome, *(s.strip() for s in notes)))
    return jsonify(status="success")


init_db()

if __name__ == "__main__":
    app.run(debug=True)
