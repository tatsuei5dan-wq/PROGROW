"""AtCoder 過去問 の練習用要約。レベルは PROGROW 独自。"""


def problem(key, title, level, topic, description, inputs, hint, solution, cases, task_id=None):
    contest, task = key.split("_")
    label = f"{contest.upper()} {task.upper()}"
    return dict(key=key, url=f"https://atcoder.jp/contests/{contest}/tasks/{task_id or key}", name=f"{label} - {title}", label=label, title=title,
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
            [("3\n2 7 4", 5), ("1\n100", 100), ("4\n5 5 5 5", 0), ("4\n1 9 2 5", 5)]),
    problem("abc087_a", "Buying Sweets", 1, "余り",
            "X 円から A 円のケーキを1個買い、残りで B 円のドーナツをできるだけ多く買います。残金を求めてください。1 ≤ A ≤ X ≤ 1000、1 ≤ B ≤ 1000。",
            "X\nA\nB", "先にケーキ代を引きます。残額をドーナツの単価で割った余りが、使い切れない金額です。",
            """x = int(input())
a = int(input())
b = int(input())
print((x - a) % b)""",
            [("850\n300\n120", 70), ("100\n100\n5", 0), ("20\n7\n14", 13), ("21\n3\n6", 0)]),
    problem("abc086_b", "1 21", 2, "文字列",
            "整数 a と b（各1〜100）の十進表記をこの順に連結します。できた数が平方数なら Yes、そうでなければ No を出力してください。",
            "a b", "文字列のまま連結します。整数平方根を2乗して元に戻るか調べると、丸め誤差を避けられます。",
            """from math import isqrt
a, b = input().split()
n = int(a + b)
print("Yes" if isqrt(n) ** 2 == n else "No")""",
            [("1 21", "Yes"), ("1 1", "No"), ("8 1", "Yes"), ("100 100", "No"), ("12 25", "Yes")]),
    problem("abc087_b", "Coins", 3, "全探索",
            "500円、100円、50円の硬貨が順に A、B、C 枚あります。合計 X 円になる枚数の組を数えてください。各0〜50枚で合計1枚以上、X は50〜20000の50の倍数です。",
            "A\nB\nC\nX", "500円と100円の枚数を決めると残額は50の倍数です。0円以上で、50円硬貨の総額以内なら1通りです。",
            """a, b, c, x = [int(input()) for _ in range(4)]
count = 0
for i in range(a + 1):
    for j in range(b + 1):
        if 0 <= x - 500*i - 100*j <= 50*c:
            count += 1
print(count)""",
            [("2\n2\n2\n100", 2), ("1\n0\n0\n50", 0), ("0\n0\n3\n150", 1), ("1\n5\n10\n500", 7)]),
    problem("abc083_c", "Multiple Gift", 4, "貪欲法",
            "X 以上 Y 以下の整数で狭義単調増加列を作ります。各項が直前の項の倍数となる列の最大の長さを求めてください。1 ≤ X ≤ Y ≤ 10¹⁸。",
            "X Y", "次の数は少なくとも今の2倍です。X から毎回2倍にすると各位置の値が最小になり、最も長く続けられます。",
            """x, y = map(int, input().split())
count = 0
while x <= y:
    count += 1
    x *= 2
print(count)""",
            [("3 25", 4), ("5 5", 1), ("4 7", 1), ("1 1000000000000000000", 60)], "arc088_a"),
    problem("abc049_c", "白昼夢", 4, "文字列",
            "英小文字列 S（長さ1〜10万）を dream、dreamer、erase、eraser の繰り返しで作れるなら YES、作れないなら NO を出力してください。",
            "S", "先頭の dream と dreamer は区別しにくい一方、末尾で一致する単語は高々1つです。末尾位置だけを動かすと文字列全体のコピーを避けられます。",
            """s = input()
end = len(s)
while end:
    for word in ("dream", "dreamer", "erase", "eraser"):
        if s.endswith(word, 0, end):
            end -= len(word)
            break
    else:
        break
print("YES" if end == 0 else "NO")""",
            [("dreamerase", "YES"), ("dreamerer", "NO"), ("eraserdreamer", "YES"), ("aerase", "NO"), ("dream", "YES")], "arc065_a"),
    problem("abc095_c", "Half and Half", 4, "全探索",
            "ピザA、B、両方を半分ずつ含むABの価格は順に A、B、C 円です。ABを2枚でAとB各1枚に交換できます。AをX枚以上、BをY枚以上そろえる最小費用を求めてください。価格は1〜5000、枚数は1〜10万です。",
            "A B C X Y", "ABを2枚ずつ買う組数を決め、不足分だけ単品で買います。多い側の必要枚数まで試せば、余分に買う方が安い場合も拾えます。",
            """a, b, c, x, y = map(int, input().split())
print(min(2*c*k + a*max(0, x-k) + b*max(0, y-k)
          for k in range(max(x, y) + 1)))""",
            [("100 150 90 3 2", 460), ("10 10 20 2 1", 30), ("100 200 1 1 5", 10), ("10 20 5 2 2", 20)], "arc096_a"),
    problem("abc086_c", "Traveling", 5, "偶奇判定",
            "時刻0に原点を出発し、毎秒必ず上下左右へ1マス進みます。指定時刻ごとに指定座標にいられるなら Yes、無理なら No を出力してください。1 ≤ N ≤ 10万、時刻は1〜10万で昇順、各座標は0〜10万です。",
            "N\nt₁ x₁ y₁\n…\ntₙ xₙ yₙ", "各区間の最短距離は縦横の差の絶対値の和です。余った時間は往復で2秒ずつ消費できるので、余りが非負かつ偶数か確認します。",
            """t = x = y = 0
ok = True
for _ in range(int(input())):
    nt, nx, ny = map(int, input().split())
    spare = nt - t - abs(nx-x) - abs(ny-y)
    if spare < 0 or spare % 2:
        ok = False
    t, x, y = nt, nx, ny
print("Yes" if ok else "No")""",
            [("2\n3 1 2\n6 1 1", "Yes"), ("1\n1 0 0", "No"), ("1\n2 4 0", "No"), ("2\n2 2 0\n4 0 4", "No"), ("1\n4 0 0", "Yes")], "arc089_a"),
    problem("abc088_c", "Takahashi's Information", 5, "式変形",
            "3行3列の整数表 C（各要素0〜100）が与えられます。すべてのマスで Cᵢⱼ = aᵢ + bⱼ となる整数列 a, b が存在すれば Yes、存在しなければ No を出力してください。",
            "C₁₁ C₁₂ C₁₃\nC₂₁ C₂₂ C₂₃\nC₃₁ C₃₂ C₃₃", "a の先頭を0と置き、1行目を b にします。各行の先頭と左上の差がその行の a です。この候補で全マスを再現できるか調べます。",
            """c = [list(map(int, input().split())) for _ in range(3)]
ok = all(row[j] == row[0] - c[0][0] + c[0][j]
         for row in c for j in range(3))
print("Yes" if ok else "No")""",
            [("1 2 3\n2 3 4\n3 4 5", "Yes"), ("1 2 3\n2 3 4\n3 4 6", "No"), ("8 9 8\n0 1 0\n3 4 3", "Yes"), ("0 0 0\n0 1 0\n0 0 0", "No")]),
    problem("abc077_c", "Snuke Festival", 5, "二分探索",
            "長さ N の整数列 A, B, C から1個ずつ選んで Aᵢ < Bⱼ < Cₖ となる添字の組数を求めてください。同じ値でも位置が違えば別に数えます。1 ≤ N ≤ 10万、各値は1〜10⁹です。",
            "N\nA₁ … Aₙ\nB₁ … Bₙ\nC₁ … Cₙ", "中央の値を固定します。ソート済みの A でそれ未満の個数、C でそれより大きい個数を二分探索で求め、積を加算します。等しい値は両方から除きます。",
            """from bisect import bisect_left, bisect_right
n = int(input())
a = sorted(map(int, input().split()))
b = list(map(int, input().split()))
c = sorted(map(int, input().split()))
print(sum(bisect_left(a, x) * (n - bisect_right(c, x)) for x in b))""",
            [("2\n1 3\n2 4\n3 5", 4), ("1\n2\n2\n3", 0), ("2\n1 1\n2 2\n3 3", 8), ("2\n5 1\n4 2\n4 2", 1)], "arc084_a")
]}
