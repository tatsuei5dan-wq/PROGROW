import io
import sqlite3
from contextlib import closing
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from uuid import uuid4

# 起動時のテーブル初期化も学習用DBから隔離する。
with patch.dict(os.environ, PROGROW_DATABASE=":memory:"):
    import app


class LearningTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        database = patch.object(app, "DATABASE", os.path.join(tmp.name, "test.db"))
        database.start()
        self.addCleanup(database.stop)
        app.init_db()
        self.client = self.register("first")

    def register(self, name, handle=""):
        client = app.app.test_client()
        client.get("/auth")
        with client.session_transaction() as session:
            token = session["csrf"]
        response = client.post("/auth", data=dict(name=name, password="test-only-1234",
                               action="register", handle=handle, csrf=token), follow_redirects=True)
        self.assertIn("Dashboard", response.text)
        return client

    def post(self, path, **kwargs):
        with self.client.session_transaction() as session:
            token = session["csrf"]
        return self.client.post(path, headers={"X-CSRF-Token": token}, **kwargs)

    def save(self, key, outcome, seconds, **extra):
        data = dict(problem=key, outcome=outcome, solve_time=seconds, attempt=uuid4().hex)
        data.update(extra)
        self.assertEqual(self.post("/save_result", json=data).status_code, 200)
        return data["attempt"]

    def test_review(self):
        attempt = self.save("abc081_a", "stop", 60)
        self.save("abc081_a", "stop", 60, attempt=attempt, weakness="先頭の0")
        home = self.client.get("/").text
        self.assertIn("先頭の0", home)
        self.assertIn("苦手ポイントを復習", home)
        self.assertIn("Placing Marbles", self.client.get("/challenge").text)
        self.save("abc081_a", "timeout", 900)
        self.assertNotIn("Placing Marbles", self.client.get("/challenge").text)

    def test_levels(self):
        for seconds, expected in [(600, 3), (601, 2)]:
            self.save("abc085_b", "correct", seconds)
            self.assertIn(f"PROGROW Lv.{expected}", self.client.get("/challenge").text)
        self.save("abc085_b", "timeout", 900)
        self.assertIn("PROGROW Lv.1", self.client.get("/challenge").text)

    def test_examples(self):
        for p in [*app.PROBLEMS.values(), *app.DRILLS.values()]:
            for case in p["tests"]:
                with self.subTest(key=p["key"], case=case):
                    output = io.StringIO()
                    with patch("sys.stdin", io.StringIO(case["input"])), redirect_stdout(output):
                        exec(p["solution"], {})
                    self.assertEqual(output.getvalue().strip(), case["expected"])

    def test_catalog(self):
        for level in app.LEVELS:
            candidates = [p for p in app.PROBLEMS.values() if p["level"] == level]
            self.assertGreaterEqual(len(candidates), 3)
            html = self.client.get(f"/challenge?level={level}").text
            self.assertIn(f"PROGROW Lv.{level}", html)
            self.assertIn(candidates[0]["url"], html)

    def test_charts_and_ceiling(self):
        for _ in range(2):
            self.save("abc086_c", "correct", 300)
        home = self.client.get("/").text
        self.assertNotIn("レベル別の進捗", home)
        self.assertNotIn("分野別の実力分析", home)
        self.assertIn("直近7日間の挑戦", home)
        self.assertIn("<polygon", home)
        self.assertIn("PROGROW Lv.5", self.client.get("/challenge").text)
        self.save("abc086_c", "timeout", 900)
        self.assertIn("PROGROW Lv.4", self.client.get("/challenge").text)

    def test_migrate_once(self):
        with patch.object(app, "DATABASE", app.DATABASE + ".legacy"):
            with closing(sqlite3.connect(app.DATABASE)) as db, db:
                db.execute("""CREATE TABLE study_history(id INTEGER PRIMARY KEY,
                    problem_name TEXT, is_correct INTEGER, solve_time INTEGER, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
                db.executemany("INSERT INTO study_history(problem_name,is_correct,solve_time) VALUES (?,1,15)",
                               [(f"legacy-{i}",) for i in range(3)])
            app.init_db()
            first = self.register("owner")
            app.init_db()
            second = self.register("other")
            self.assertEqual(first.get("/").text.count("legacy-"), 3)
            self.assertNotIn("legacy-", second.get("/").text)

    def test_isolation(self):
        attempt = self.save("abc086_a", "stop", 5, weakness="only-me")
        first = self.client
        self.client = self.register("second")
        self.assertNotIn("only-me", self.client.get("/").text)
        payload = dict(attempt=attempt, problem="abc086_a", outcome="stop", solve_time=5)
        self.assertEqual(self.post("/save_result", json=payload).status_code, 409)
        self.assertEqual(self.client.post("/save_result", json=payload).status_code, 403)
        self.assertIn("only-me", first.get("/").text)
        self.post("/logout")
        self.assertEqual(self.client.get("/").location, "/auth")

    def test_modes(self):
        self.save("abc085_b", "stop", 10)
        path = "/challenge?mode=review&key=abc085_b"
        self.assertIn("復習モード", self.client.get(path).text)
        self.save("abc085_b", "correct", 10, mode="review")
        self.assertEqual(self.client.get(path).location, "/#review")
        self.save("input_1", "correct", 30, mode="input")
        self.assertIn("カード 1 · 整数を1つ読む", self.client.get("/").text)
        self.assertIn("PROGROW Lv.1", self.client.get("/challenge").text)
        with closing(app.get_db()) as db:
            days, peak, _ = app.charts(db, 1, [])
            self.assertEqual((days[-1]["solved"], peak), (1, 2))

    def test_rating(self):
        with patch("app.fetch_rating", return_value=900):
            self.post("/rating", data={"handle": "demo"})
        self.assertIn("PROGROW Lv.4", self.client.get("/challenge").text)
        self.post("/rating", data={"handle": "a/b"})
        self.assertIn("Rating 900", self.client.get("/").text)
        self.save("abc086_a", "correct", 120)
        self.assertIn("PROGROW Lv.2", self.client.get("/challenge").text)
        self.post("/rating", data={"action": "unlink"})
        self.assertNotIn("Rating 900", self.client.get("/").text)

    def test_cards(self):
        page = self.client.get("/challenge?mode=input").text
        self.assertIn("cards.js", page)
        self.assertNotIn('id="timer"', page)
        for card in app.DRILLS.values():
            for case in card["tests"]:
                self.assertEqual(case["expected"], case["input"])
        self.save("input_3", "correct", 901, mode="input")

    def test_optional_rating(self):
        with patch("app.fetch_rating", return_value=810):
            self.client = self.register("linked", "example")
        self.assertIn("Rating 810", self.client.get("/").text)
        self.post("/logout")
        self.client.get("/auth")
        with patch("app.fetch_rating", side_effect=ValueError("通信エラー")):
            self.post("/auth", data=dict(name="linked", password="test-only-1234", handle="other"))
        home = self.client.get("/").text
        self.assertIn("通信エラー", home)
        self.assertIn("Rating 810", home)

    def test_public_signup_does_not_claim_old_history(self):
        with patch.object(app, "DATABASE", app.DATABASE + ".public"), patch.object(app, "PUBLIC", True):
            app.init_db()
            with closing(app.get_db()) as db, db:
                db.execute("INSERT INTO study_history(problem_name,is_correct,solve_time) VALUES ('private',1,5)")
            client = self.register("public")
            self.assertNotIn("private", client.get("/").text)
            self.assertTrue(app.allowed("test", "user", 1, 60))
            self.assertFalse(app.allowed("test", "user", 1, 60))

    def test_delete_only_my_account(self):
        other = self.register("other")
        self.save("abc086_a", "correct", 30)
        self.post("/delete-account", data=dict(password="wrong", confirm="yes"))
        self.assertIn("Dashboard", self.client.get("/").text)
        self.post("/delete-account", data=dict(password="test-only-1234", confirm="yes"))
        self.assertEqual(self.client.get("/").location, "/auth")
        self.assertIn("Dashboard", other.get("/").text)
        with closing(app.get_db()) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM study_history").fetchone()[0], 0)
