# PROGROW

Python 3.11 と Flask で動くローカル学習アプリです。プロジェクトのルートで起動し、[ダッシュボード](http://127.0.0.1:5001/) を開きます。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app app run --port 5001
```

## 初回の登録

この端末で最初に「新規登録」を押したアカウントに、旧バージョンの学習履歴がすべて引き継がれます。自分のアカウントを先に登録してください。名前とパスワードはPROGROW専用です。パスワードの再発行機能はありません。

履歴、アカウント、セッション署名鍵を SQLite の `progrow.db` に保存します。移行前にバックアップする場合はサーバーを停止してこのファイルをコピーしてください。保存先は環境変数 `PROGROW_DATABASE` で変更できます。DBは共有しないでください。

## 練習と分析

- 通常問題は15分です。最終結果を自動保存し、メモは「振り返りを保存」で追記できます。終了前に画面を離れた場合は未記録です。
- 通常問題で10分以内に正解すると1段階上がり、10分を超えて正解すると維持、不正解で1段階下がります。直近20件の通常問題から同レベル内の優先順位を決めます。
- 復習には各問題の最新結果が不正解のものが並びます。復習結果は正解率とチャートに含み、次のレベル判定からは除きます。
- 入力練習は時間制限なしのカード6枚です。入力をそのまま出力し、⌘ または Ctrl と Enter でチェック、正解後は Enter で次へ進みます。出力の一致を判定し、通常問題とは別に記録します。
- 登録・ログイン画面または連携設定で任意のAtCoder IDを指定すると公開のAlgorithm成績を取得します。更新は手動です。初回の目安は200、400、800、1200を境にLv.1〜5に分ける独自評価です。通常問題の履歴がある場合はそちらを優先します。

## 実行環境

Monaco Editor と Pyodide は jsDelivr から読み込みます。採点にはインターネット接続が必要です。AtCoderへの提出は行いません。コードはブラウザ内で実行し、独自テストの結果を保存します。ローカルの自己学習向けで、公開サービスや厳密な競技判定は想定していません。

## テスト

```sh
.venv/bin/python -m unittest -v
```

テスト用に一時DBを作り、履歴移行、ユーザー分離、採点例、復習、入力練習、レーティング連携を検証します。

## PythonAnywhere 公開用

1. ローカルで `.venv/bin/python build_release.py` を実行します。配布対象は `instance/progrow-public.zip` のみです。
2. PythonAnywhere のホームにZIPをアップロードし、Bashコンソールで次のコマンドを実行します。

```sh
unzip progrow-public.zip -d ~/progrow
python3.11 -m venv ~/.virtualenvs/progrow
~/.virtualenvs/progrow/bin/python -m pip install -r ~/progrow/requirements.txt
```

3. WebでManual configurationを選び、同じPython版と仮想環境を指定します。WSGI設定ファイルの内容を次に置き換えます。

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "progrow"))
from wsgi import application
```

4. HTTPSを強制し、WebアプリをReloadします。公開DBはホームの `.progrow/public.sqlite3` に作成されます。ホームやプロジェクト全体を静的配信の対象にしないでください。
5. HTTPSで登録、通常問題、入力練習、復習、ログアウトと再ログイン、退会を確認します。公開環境の外部通信制限によりAtCoderの成績取得が失敗しても練習は可能です。
