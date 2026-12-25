"""ユーザー操作時のみ公開の Algorithm 成績を参照する。"""
import json
import re
from urllib.request import urlopen


def fetch_rating(handle):
    if not re.fullmatch(r"[a-zA-Z0-9_]{1,32}", handle):
        raise ValueError("AtCoder ID は英数字と _ で入力してください。")
    try:
        with urlopen(f"https://atcoder.jp/users/{handle}/history/json", timeout=6) as res:
            rows = json.loads(res.read(4_000_000))
        if not isinstance(rows, list):
            raise TypeError
        for row in reversed(rows):
            if row["IsRated"] and type(row["NewRating"]) is int:
                return row["NewRating"]
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise ValueError("取得できません。IDと通信状況を確認し、後でもう一度お試しください。") from exc
    raise ValueError("レーティング対象のコンテスト履歴が見つかりません。")


def suggested_level(rating):
    return 1 + sum(rating >= threshold for threshold in (200, 400, 800, 1200))
