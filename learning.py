"""標準入力の練習問題と、学習履歴から表示用データを作る関数。"""
from datetime import datetime, timedelta, timezone
from math import cos, sin, tau

from problems import PROBLEMS


def drill(number, title, description, solution, examples):
    key = f"input_{number}"
    return dict(key=key, name=f"カード {number} · {title}", title=title,
                description=description, solution=solution, level=number, topic="標準入力",
                tests=[dict(input=value, expected=value) for value in examples])


DRILLS = {p["key"]: p for p in [
    drill(1, "整数を1つ読む", "整数 N を読み、N をそのまま出力します。",
          "n = int(input())\nprint(n)", ["42", "0", "-17"]),
    drill(2, "空白区切りの整数", "整数 A と B を読み、同じ順に空白区切りで出力します。",
          "a, b = map(int, input().split())\nprint(a, b)", ["8 3", "1 9", "-3 0"]),
    drill(3, "文字列を読む", "1行を文字列として読み、先頭のゼロや途中の空白もそのまま出力します。",
          "s = input()\nprint(s)", ["007", "hello world", "A01"]),
    drill(4, "数列を読む", "個数 N と整数列を読み、N と数列を入力と同じ2行で出力します。",
          "n = int(input())\na = list(map(int, input().split()))\nprint(n)\nprint(*a)",
          ["4\n5 2 9 3", "1\n8", "3\n-8 0 -1"]),
    drill(5, "複数行のペア", "行数 N を読み、続く N 組の整数とともに元の順で出力します。",
          "n = int(input())\nprint(n)\nfor _ in range(n):\n    a, b = map(int, input().split())\n    print(a, b)",
          ["2\n10 3\n20 4", "1\n7 0", "3\n2 2\n1 5\n3 1"]),
    drill(6, "グリッドを読む", "高さ H と幅 W、続く H 行の文字列を読み、サイズも含めて出力します。",
          "h, w = map(int, input().split())\nprint(h, w)\nfor _ in range(h):\n    print(input())",
          ["2 3\n#..\n.##", "1 1\n.", "3 1\n#\n.\n#"])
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
