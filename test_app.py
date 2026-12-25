import io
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
        self.client = app.app.test_client()

    def save(self, key, outcome, seconds, **extra):
        data = dict(problem=key, outcome=outcome, solve_time=seconds, attempt=uuid4().hex)
        data.update(extra)
        self.assertEqual(self.client.post("/save_result", json=data).status_code, 200)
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
        for p in app.PROBLEMS.values():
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

    def test_progress_and_ceiling(self):
        for _ in range(2):
            self.save("abc086_c", "correct", 300)
        self.assertIn("1/3 問クリア", self.client.get("/").text)
        self.assertIn("PROGROW Lv.5", self.client.get("/challenge").text)
        self.save("abc086_c", "timeout", 900)
        self.assertIn("PROGROW Lv.4", self.client.get("/challenge").text)
