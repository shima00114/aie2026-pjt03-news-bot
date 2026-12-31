# aie2026-pjt03-news-bot

松尾研「AIエンジニアリング実践講座2026」最終課題 PJT03（AIE受講生向けニュース共有ツール）向けのリポジトリです。
外部RSS/フィードからAI関連ニュースを自動収集し、第1回〜第13回講義との関連付け・ダイジェスト生成・定期配信（検証用Slack Webhook / ドライラン）を行います。

## パイプライン構成

1. **収集（`src/fetch_feeds.py`）**: `config/feeds.txt` に登録したフィードを取得し、`data/snapshots/snapshot_*.jsonl` へ保存（XMLエラーが確認されたDeepMindフィードは無効化済み）。
2. **講義紐づけ（`src/map_lectures.py`）**: `config/lectures.json` のキーワードをもとに記事をスコアリングし、`data/mapped/mapped_*.jsonl` を出力。
3. **ダイジェスト生成（`src/build_digest.py`）**: 重複排除・講義別上限を設けて Markdown 形式のダイジェスト（`data/digest/digest_*.md`）を生成。
4. **配信（`src/notify_slack.py`）**: `SLACK_WEBHOOK_URL` 設定時は Slack へ投稿、未設定時は標準出力へドライラン表示。
5. **定期実行（`.github/workflows/daily_digest.yml`）**: 毎日 JST 08:00（UTC 23:00）および手動実行（`workflow_dispatch`）で上記パイプラインを実行。

## 利用規約・著作権への配慮

- 本ツールは記事本文の全文転載を行わず、**タイトル・出典URL・短い要約スニペット（抜粋）** のみを扱います。
- 各配信元サイトの利用規約・RSSポリシーを尊重し、必要に応じて対象フィードや取得件数上限を調整してください。
- スナップショット・マッピング結果・ダイジェスト等の生成物は `.gitignore` によりリポジトリから除外しています。

## 実行手順

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt  # 必要な場合
    python src/fetch_feeds.py
    python src/map_lectures.py
    python src/build_digest.py
    python src/notify_slack.py

### Slack 配信を有効にする場合

- ローカル: `export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."`
- GitHub Actions: リポジトリの **Settings → Secrets and variables → Actions** に `SLACK_WEBHOOK_URL` を登録

## ライセンス

[Apache License 2.0](LICENSE)（Copyright 2026 Hidenobu Nagashima）
