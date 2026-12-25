import os
import hashlib
import time
from pathlib import Path
import re
import secrets
import sqlite3
from contextlib import closing
from uuid import uuid4

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from learning import DRILLS, charts
from problems import PROBLEMS
from rating import fetch_rating, suggested_level

app = Flask(__name__)
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_NAME="progrow_session",
                  MAX_CONTENT_LENGTH=32768)

PUBLIC = os.environ.get("PROGROW_PUBLIC") == "1"
DATABASE = os.environ.get("PROGROW_DATABASE", "progrow.db")
if PUBLIC:
    if not Path(DATABASE).is_absolute() or Path(DATABASE).name != "public.sqlite3":
        raise RuntimeError("公開用の独立したDBを指定してください")
    app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_NAME="__Host-progrow",
                      SESSION_COOKIE_PATH="/", SESSION_COOKIE_HTTPONLY=True)
app.config["PUBLIC"] = PUBLIC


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

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            handle TEXT, rating INTEGER, synced_at TEXT
        )
    """)
    conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("INSERT OR IGNORE INTO settings VALUES ('secret', ?)", (secrets.token_hex(32),))
    app.secret_key = conn.execute("SELECT value FROM settings WHERE key='secret'").fetchone()[0]
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(study_history)")}
    for name, kind in dict(owner="INTEGER", mode="TEXT NOT NULL DEFAULT 'challenge'",
                           attempt="TEXT", difficulty="INTEGER", topic="TEXT",
                           algorithm="TEXT", weakness="TEXT", outcome="TEXT").items():
        if name not in columns:
            conn.execute(f"ALTER TABLE study_history ADD COLUMN {name} {kind}")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS attempt_id ON study_history(attempt)")
    conn.execute("CREATE INDEX IF NOT EXISTS owner_history ON study_history(owner, id)")
    conn.execute("""CREATE TABLE IF NOT EXISTS request_counts (
        bucket TEXT PRIMARY KEY, hits INTEGER NOT NULL, expires INTEGER NOT NULL)""")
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


def recent_history(db, owner):
    return db.execute("""
        SELECT *, datetime(created_at, '+9 hours') AS jst
        FROM study_history WHERE owner=? AND mode='challenge' ORDER BY id DESC LIMIT 20
    """, (owner,)).fetchall()


def allowed(bucket, identity, maximum, period):
    """短時間の連続送信を制限。識別子そのものは保存しない。"""
    now = int(time.time())
    key = hashlib.blake2b(f"{bucket}:{identity}".encode(),
                          key=app.secret_key.encode(), digest_size=20).hexdigest()
    with closing(get_db()) as db, db:
        db.execute("DELETE FROM request_counts WHERE expires <= ?", (now,))
        db.execute("""INSERT INTO request_counts VALUES (?,1,?)
                      ON CONFLICT(bucket) DO UPDATE SET hits=hits+1""", (key, now + period))
        return db.execute("SELECT hits FROM request_counts WHERE bucket=?", (key,)).fetchone()[0] <= maximum


@app.before_request
def identify():
    if request.endpoint == "static":
        return
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(24)
    if request.method == "POST":
        token = request.headers.get("X-CSRF-Token") or request.form.get("csrf", "")
        if not secrets.compare_digest(token.encode(), session["csrf"].encode()):
            abort(403)
        if PUBLIC:
            if request.endpoint == "auth":
                name = request.form.get("name", "").strip().lower()
                if not allowed("auth", name, 10, 300) or not allowed("traffic", request.remote_addr, 60, 60):
                    abort(429)
            elif request.endpoint in ("rating", "delete_account", "save_result"):
                limit = 90 if request.endpoint == "save_result" else 6
                if not allowed(request.endpoint, session.get("uid"), limit, 60):
                    abort(429)
    with closing(get_db()) as db:
        g.user = db.execute("SELECT id,name,handle,rating,synced_at FROM users WHERE id=?",
                            (session.get("uid"),)).fetchone()
    if not g.user and request.endpoint != "auth":
        if request.is_json:
            return jsonify(error="ログインが必要です"), 401
        return redirect("/auth")


@app.after_request
def no_cache(response):
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    if PUBLIC:
        response.headers["Strict-Transport-Security"] = "max-age=86400"
    return response


@app.errorhandler(429)
def too_many_requests(error):
    return "送信回数が多いため、5分ほど待ってから再度お試しください。", 429


@app.route("/auth", methods=["GET", "POST"])
def auth():
    if g.user:
        return redirect("/")
    with closing(get_db()) as db, db:
        pending = 0 if PUBLIC else db.execute("SELECT count(*) FROM study_history WHERE owner IS NULL").fetchone()[0]
        if request.method == "GET":
            return render_template("auth.html", pending=pending)
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")
        if request.form.get("action") == "register":
            if not re.fullmatch(r"[\w-]{1,30}", name) or not 8 <= len(password) <= 128:
                flash("名前は文字・数字・_・- の1〜30文字、パスワードは8〜128文字にしてください。")
                return redirect("/auth")
            try:
                uid = db.execute("INSERT INTO users(name,password_hash) VALUES (?,?)",
                                 (name, generate_password_hash(password))).lastrowid
            except sqlite3.IntegrityError:
                flash("このユーザー名は使用されています。")
                return redirect("/auth")
            # 初回登録と履歴移行を同じトランザクションで実行する。
            if not PUBLIC and uid == 1:
                db.execute("UPDATE study_history SET owner=? WHERE owner IS NULL", (uid,))
        else:
            user = db.execute("SELECT * FROM users WHERE name=?", (name,)).fetchone()
            if not user or not check_password_hash(user["password_hash"], password):
                flash("ユーザー名またはパスワードが違います。")
                return redirect("/auth")
            uid = user["id"]
    session.clear()
    session["uid"] = uid
    handle = request.form.get("handle", "").strip()
    if handle:
        sync_rating(uid, handle, "login")
    return redirect("/")


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/auth")


@app.post("/delete-account")
def delete_account():
    uid = g.user["id"]
    with closing(get_db()) as db, db:
        row = db.execute("SELECT password_hash FROM users WHERE id=?", (uid,)).fetchone()
        if (not row or request.form.get("confirm") != "yes" or
                not check_password_hash(row[0], request.form.get("password", ""))):
            flash("確認欄とパスワードをご確認ください。")
            return redirect("/#account")
        db.execute("DELETE FROM study_history WHERE owner=?", (uid,))
        db.execute("DELETE FROM users WHERE id=?", (uid,))
    session.clear()
    flash("アカウントと学習履歴を削除しました。")
    return redirect("/auth")


def sync_rating(owner, handle, category="message"):
    try:
        value = fetch_rating(handle)
    except ValueError as error:
        flash(f"AtCoder連携を更新できませんでした。{error}", category)
        return
    with closing(get_db()) as db, db:
        db.execute("""UPDATE users SET handle=?, rating=?,
                   synced_at=datetime('now','+9 hours') WHERE id=?""", (handle, value, owner))
    flash(f"AtCoder · {handle} のレーティングを取得しました（{value}）。", category)


@app.post("/rating")
def rating():
    owner = g.user["id"]
    if request.form.get("action") == "unlink":
        with closing(get_db()) as db, db:
            db.execute("UPDATE users SET handle=NULL,rating=NULL,synced_at=NULL WHERE id=?", (owner,))
        flash("連携を解除しました。")
    else:
        sync_rating(owner, request.form.get("handle", "").strip())
    return redirect("/#account")


def review_queue(db, owner):
    latest = db.execute("""
        SELECT *, datetime(created_at,'+9 hours') AS jst FROM study_history
        WHERE id IN (SELECT max(id) FROM study_history WHERE owner=? AND mode!='input'
                     GROUP BY problem_name) AND is_correct=0 ORDER BY id DESC
    """, (owner,))
    catalog = {p["name"]: p for p in PROBLEMS.values()}
    return [(catalog[r["problem_name"]], r) for r in latest if r["problem_name"] in catalog]


def current_level(history):
    if history and history[0]["difficulty"]:
        return next_level(history[0])
    return suggested_level(g.user["rating"] or 0)


@app.get("/")
def index():
    owner = g.user["id"]
    with closing(get_db()) as db:
        history = recent_history(db, owner)
        recent = db.execute("""
            SELECT *, datetime(created_at,'+9 hours') AS jst FROM study_history
            WHERE owner=? AND mode!='input' ORDER BY id DESC LIMIT 10
        """, (owner,)).fetchall()
        stats = db.execute("""
            SELECT count(*) AS total, coalesce(sum(is_correct), 0) AS solved
            FROM study_history WHERE owner=? AND mode!='input'
        """, (owner,)).fetchone()
        topics = db.execute("""
            SELECT topic, count(*) AS total, sum(is_correct) AS solved
            FROM study_history WHERE owner=? AND mode!='input' AND topic IS NOT NULL
            GROUP BY topic
        """, (owner,)).fetchall()
        practice_history = db.execute("""
            SELECT *, datetime(created_at,'+9 hours') AS jst FROM study_history
            WHERE owner=? AND mode='input' ORDER BY id DESC LIMIT 10
        """, (owner,)).fetchall()
        days, peak, axes = charts(db, owner, topics)
        queue = review_queue(db, owner)
    level = current_level(history)
    problem, reason = recommend(history, level)
    return render_template("index.html", levels=LEVELS, history=recent,
                           stats=stats, days=days, peak=peak, axes=axes,
                           level=level, initial=not history or not history[0]["difficulty"],
                           queue=queue, practice_history=practice_history, card_count=len(DRILLS),
                           rating_level=suggested_level(g.user["rating"] or 0),
                           problem=problem, reason=reason)


@app.get("/challenge")
def challenge():
    owner = g.user["id"]
    mode = request.args.get("mode", "challenge")
    key = request.args.get("key")
    with closing(get_db()) as db:
        if mode == "input":
            cards = list(DRILLS.values())
            start = list(DRILLS).index(key) if key in DRILLS else 0
            return render_template("cards.html", cards=cards[start:] + cards[:start])
        elif mode == "review":
            options = {p["key"]: p for p, _ in review_queue(db, owner)}
            if key not in options:
                return redirect("/#review")
            problem = options[key]
            reason = "復習モードです。正解すると復習リストから外れます。"
        elif mode == "challenge":
            history = recent_history(db, owner)
            level = current_level(history)
            if not history or not history[0]["difficulty"]:
                selected = request.args.get("level", type=int)
                if selected in LEVELS:
                    level = selected
            problem, reason = recommend(history, level)
        else:
            abort(404)
    return render_template("challenge.html", p=problem, reason=reason, mode=mode,
                           attempt=uuid4().hex, limit=LIMIT)


@app.post("/save_result")
def save_result():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="JSON が必要です"), 400
    mode = data.get("mode", "challenge")
    if mode not in ("challenge", "review", "input"):
        abort(400)
    p = (DRILLS if mode == "input" else PROBLEMS).get(str(data.get("problem")))
    seconds = data.get("solve_time")
    outcome = data.get("outcome")
    attempt = data.get("attempt")
    notes = [data.get(k, "") for k in ("algorithm", "weakness")]
    if (not p or type(seconds) is not int or not 0 <= seconds <= (2147483647 if mode == "input" else LIMIT)
            or outcome not in ("correct", "timeout", "stop")
            or not isinstance(attempt, str) or len(attempt) != 32
            or any(not isinstance(s, str) or len(s) > 300 for s in notes)):
        return jsonify(error="記録内容を確認してください"), 400

    # 自動保存後の振り返りや再送では同じ挑戦のメモだけを更新する。
    with closing(get_db()) as db, db:
        saved = db.execute("""
            INSERT INTO study_history
            (owner, mode, attempt, problem_name, difficulty, topic, is_correct, solve_time,
             outcome, algorithm, weakness) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(attempt) DO UPDATE SET
                algorithm=excluded.algorithm, weakness=excluded.weakness
            WHERE study_history.owner=excluded.owner AND study_history.mode=excluded.mode
              AND study_history.problem_name=excluded.problem_name
        """, (g.user["id"], mode, attempt, p["name"], p["level"], p["topic"], outcome == "correct",
              seconds, outcome, *(s.strip() for s in notes)))
        if not saved.rowcount:
            abort(409)
    return jsonify(status="success")


init_db()

if __name__ == "__main__":
    app.run(port=5001)
