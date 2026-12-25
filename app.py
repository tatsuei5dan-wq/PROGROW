import os
from contextlib import closing
from uuid import uuid4
from problems import PROBLEMS
import sqlite3
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

DATABASE = os.environ.get("PROGROW_DATABASE", "progrow.db")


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
LEVELS = {
    1: "条件分岐と四則演算",
    2: "ループ・文字列・集合",
    3: "全探索とソート",
    4: "探索範囲の工夫と貪欲法",
    5: "条件の整理と二分探索",
}


def next_level(last):
    if not last or not last["difficulty"]:
        return 1
    level = last["difficulty"]
    if not last["is_correct"]:
        return max(1, level - 1)
    return min(max(LEVELS), level + int(last["solve_time"] <= LIMIT * 2 // 3))


def recommend(history, level):
    """直近20件（新しい順）から、同じレベルの候補を比較する。"""
    pool = [p for p in PROBLEMS.values() if p["level"] == level]
    recent = [r["problem_name"] for r in history]
    # 同じ問題は復習を含めて連続2回まで。
    if len(pool) > 1 and len(recent) >= 2 and recent[0] == recent[1]:
        pool = [p for p in pool if p["name"] != recent[0]]

    def rank(p):
        rows = [r for r in history if r["topic"] == p["topic"]]
        age = recent.index(p["name"]) if p["name"] in recent else len(recent)
        if not rows:
            return (0.5, age), "直近20件に記録のない分野に挑戦しましょう。"

        misses = sum(not r["is_correct"] for r in rows)
        slow = sum(r["is_correct"] and r["solve_time"] > LIMIT * 2 // 3 for r in rows)
        noted = bool((rows[0]["weakness"] or "").strip())
        # 少数の記録に偏らないよう、正解・不正解を各1件分加えて平滑化。
        score = (1 + misses + 0.5 * slow) / (2 + len(rows)) + 0.2 * noted
        if age == 0 and rows[0]["is_correct"]:
            score = 0
        if noted:
            reason = "前回この分野で記録した苦手ポイントを復習しましょう。"
        elif misses:
            reason = f"この分野では{len(rows)}回中{misses}回が不正解でした。もう一度練習しましょう。"
        elif slow:
            reason = "この分野で正解までに10分を超えたことがあります。今回は10分以内を目指しましょう。"
        else:
            reason = "これまでに正解した分野です。理解が定着したか確認しましょう。"
        return (score, age), reason

    candidates = [(rank(p), p) for p in pool]
    (_, reason), problem = max(candidates, key=lambda item: item[0][0])
    return problem, reason


def recent_history(db):
    return db.execute("""
        SELECT *, datetime(created_at, '+9 hours') AS jst
        FROM study_history ORDER BY id DESC LIMIT 20
    """).fetchall()


@app.get("/")
def index():
    with closing(get_db()) as db:
        history = recent_history(db)
        cleared = {r["problem_name"] for r in db.execute(
            "SELECT DISTINCT problem_name FROM study_history WHERE is_correct = 1"
        )}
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
    level = next_level(last)
    problem, reason = recommend(history, level)
    progress = {}
    for number in LEVELS:
        names = {p["name"] for p in PROBLEMS.values() if p["level"] == number}
        progress[number] = (len(names & cleared), len(names))
    return render_template("index.html", levels=LEVELS, progress=progress, history=history[:10], stats=stats, topics=topics,
                           level=level, initial=not last or not last["difficulty"],
                           problem=problem, reason=reason)


@app.get("/challenge")
def challenge():
    with closing(get_db()) as db:
        history = recent_history(db)
    last = history[0] if history else None
    level = next_level(last)
    if not last or not last["difficulty"]:
        level = request.args.get("level", 1, type=int)
        if level not in LEVELS:
            level = 1
    problem, reason = recommend(history, level)
    return render_template("challenge.html", p=problem, reason=reason,
                           attempt=uuid4().hex, limit=LIMIT)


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
    app.run(debug=True, port=5001)
