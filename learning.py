"""標準入力の練習問題と、学習履歴から表示用データを作る関数。"""
from datetime import datetime, timedelta, timezone
from math import cos, sin, tau

from problems import PROBLEMS, problem


def drill(number, title, description, inputs, hint, solution, cases):
    key = f"input_{number}"
    item = problem(key, title, number, "標準入力", description, inputs, hint, solution, cases)
    item.update(label=f"INPUT {number:02}", name=f"入力 {number} · {title}", url=None)
    return item


DRILLS = {p["key"]: p for p in [
    drill(1, "整数を読む", "整数 N を読み、1 を加えた値を出力してください。", "N",
          "input() の戻り値は文字列です。int で整数に変換して計算します。",
          "n = int(input())\nprint(n + 1)", [("5", 6), ("0", 1), ("-9", -8)]),
    drill(2, "空白区切りの2整数", "同じ行の整数 A と B を読み、A から B を引いた値を出力してください。",
          "A B", "split() で空白ごとに分け、map で両方を整数に変換します。",
          "a, b = map(int, input().split())\nprint(a - b)", [("8 3", 5), ("1 9", -8), ("-3 -3", 0)]),
    drill(3, "文字列を保つ", "1行目の文字列 S を2行目の整数 N 回、区切りなしで繰り返してください。",
          "S\nN", "数字だけの文字列でも、先頭のゼロを残すには文字列のまま使います。",
          "s = input()\nn = int(input())\nprint(s * n)", [("Hi\n3", "HiHiHi"), ("02\n2", "0202"), ("a b\n1", "a b")]),
    drill(4, "数列を読む", "2行目の N 個の整数の最大値と最小値の差を求めてください。N は1以上です。",
          "N\nA₁ … Aₙ", "map の結果を list にすると、最大値と最小値を別々に調べられます。",
          "n = int(input())\na = list(map(int, input().split()))\nprint(max(a) - min(a))",
          [("4\n5 2 9 3", 7), ("1\n8", 0), ("3\n-8 0 -1", 8)]),
    drill(5, "複数行のペア", "N 行に書かれた単価と個数を読み、合計金額を出力してください。",
          "N\n単価₁ 個数₁\n…\n単価ₙ 個数ₙ", "先に行数を読み、各行で2個の整数を取り出して積を足します。",
          "total = 0\nfor _ in range(int(input())):\n    price, count = map(int, input().split())\n    total += price * count\nprint(total)",
          [("2\n10 3\n20 4", 110), ("1\n7 0", 0), ("3\n2 2\n1 5\n3 1", 12)]),
    drill(6, "グリッドの読み込み", "縦 H 行、横 W 列の文字列の中にある # の総数を出力してください。各マスは # または . です。",
          "H W\nS₁\n…\nSₕ", "列ごとの空白がないので、各行を文字列として読み、count を使えます。",
          "h, w = map(int, input().split())\nprint(sum(input().count('#') for _ in range(h)))",
          [("2 3\n#..\n.##", 3), ("1 1\n.", 0), ("3 1\n#\n#\n#", 3)])
]}


def charts(db, owner, topics):
    today = datetime.now(timezone(timedelta(hours=9))).date()
    dates = [today - timedelta(days=i) for i in reversed(range(7))]
    counts = {r["day"]: r for r in db.execute("""
        SELECT date(created_at, '+9 hours') AS day, count(*) AS total,
               sum(is_correct) AS solved FROM study_history
        WHERE owner=? AND mode != 'input' AND date(created_at, '+9 hours') BETWEEN ? AND ?
        GROUP BY day
    """, (owner, dates[0], today))}
    days = []
    for date in dates:
        row = counts.get(date.isoformat(), {"solved": 0, "total": 0})
        days.append(dict(label=f"{date.month}/{date.day}", total=row["total"], solved=row["solved"]))

    rates = {r["topic"]: r["solved"] / r["total"] for r in topics}
    labels = sorted({p["topic"] for p in PROBLEMS.values()})
    axes = []
    for i, label in enumerate(labels):
        angle = tau * i / len(labels)
        x, y = sin(angle), -cos(angle)
        rate = rates.get(label)
        axes.append(dict(label=label, x=x, y=y, rate=rate,
                         percent=round(100 * rate) if rate is not None else None))
    return days, max(1, max(d["total"] for d in days)), axes
