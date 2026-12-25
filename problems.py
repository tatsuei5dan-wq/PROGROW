"""AtCoder Beginners Selection の練習用要約。レベルは PROGROW 独自。"""


def problem(key, title, level, topic, description, inputs, hint, solution, cases):
    contest, task = key.split("_")
    label = f"{contest.upper()} {task.upper()}"
    return dict(key=key, name=f"{label} - {title}", label=label, title=title,
                level=level, topic=topic, description=description, inputs=inputs,
                hint=hint, solution=solution,
                tests=[dict(input=i, expected=str(o)) for i, o in cases])


PROBLEMS = {p["key"]: p for p in [
    problem("abc086_a", "Product", 1, "偶奇判定",
            "1〜10000 の整数 A, B の積が偶数なら Even、奇数なら Odd を出力してください。",
            "A B", "積を 2 で割った余りが 0 なら偶数です。",
            """a, b = map(int, input().split())
print("Even" if a * b % 2 == 0 else "Odd")""",
            [("3 4", "Even"), ("1 3", "Odd"), ("2 2", "Even"),
             ("10000 101", "Even"), ("5 7", "Odd")]),
    problem("abc081_a", "Placing Marbles", 1, "文字列",
            "0 と 1 からなる長さ 3 の文字列で、1 が何個あるか出力してください。",
            "s", "文字列のまま読めば先頭の 0 も残ります。count で指定した文字を数えます。",
            'print(input().count("1"))',
            [(s, s.count("1")) for s in ("101", "000", "001", "111", "010", "100", "011", "110")]),
    problem("abc081_b", "Shift only", 2, "偶奇判定",
            "N 個の整数がすべて偶数の間、全要素を同時に 2 で割ります。何回操作できますか。1 ≤ N ≤ 200、各値は 1〜10⁹ です。",
            "N\nA₁ … Aₙ", "1 個でも奇数が現れたら終了です。各回で全要素を整数除算します。",
            """n = int(input())
a = list(map(int, input().split()))
count = 0
while all(x % 2 == 0 for x in a):
    a = [x // 2 for x in a]
    count += 1
print(count)""",
            [("3\n8 12 40", 2), ("2\n2 1", 0), ("1\n1024", 10), ("3\n6 8 4", 1)]),
    problem("abc085_b", "Kagami Mochi", 2, "集合",
            "直径が上から下へ厳密に増えるように餅を積みます。N 個から選んで作れる最大段数を求めてください。N と直径は 1〜100 の整数です。",
            "N\nd₁\n⋮\ndₙ", "同じ直径は 1 個しか使えません。異なる直径は小さい順にすべて積めるため、集合の大きさが答えです。",
            """n = int(input())
print(len({int(input()) for _ in range(n)}))""",
            [("4\n8\n10\n8\n6", 3), ("1\n100", 1), ("3\n4\n4\n4", 1), ("3\n3\n1\n2", 3)]),
    problem("abc083_b", "Some Sums", 3, "全探索",
            "1 から N までの整数のうち、十進表記の各桁の和が A 以上 B 以下になる整数をすべて足してください。1 ≤ N ≤ 10000、1 ≤ A ≤ B ≤ 36。",
            "N A B", "各数を文字列に変換し、1 桁ずつ整数に戻して合計します。条件を満たしたら元の数を加算します。",
            """n, a, b = map(int, input().split())
print(sum(i for i in range(1, n + 1) if a <= sum(map(int, str(i))) <= b))""",
            [("20 2 5", 84), ("1 1 1", 1), ("10 2 2", 2), ("10000 36 36", 9999)]),
    problem("abc088_b", "Card Game for Two", 3, "貪欲法",
            "N 枚のカードから 2 人が交互に 1 枚ずつ取り、点数を合計します。両者が自分の得点を最大化するとき、先手の合計から後手の合計を引いた値を求めてください。N と各点数は 1〜100 の整数です。",
            "N\na₁ … aₙ", "最大のカードを残すと次に相手が取れます。降順に並べ、添字が偶数のカードを先手、奇数を後手に配ります。",
            """n = int(input())
a = sorted(map(int, input().split()), reverse=True)
print(sum(a[::2]) - sum(a[1::2]))""",
            [("3\n2 7 4", 5), ("1\n100", 100), ("4\n5 5 5 5", 0), ("4\n1 9 2 5", 5)])
]}
