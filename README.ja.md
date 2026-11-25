<div align="center">

<img src="docs/banner.svg" alt="OsintFsocietyHunter" width="100%">

[🇬🇧 English](README.md) · [🇪🇸 Español](README.es.md) · **🇯🇵 日本語**

# OsintFsocietyHunter — Advanced Intelligence Platform

**DISCOVER · CORRELATE · VERIFY · UNDERSTAND**

ローカルで動作するモジュール型 OSINT ワークステーション。公開情報を、構造化・検証可能・説明可能なインテリジェンスに変換します。有料 API は必須ではありません。

</div>

---

## 主な機能

- **調査ワークスペース** — ケース、エンティティ、関係グラフ、ノート、信頼度スコア。
- **OSINT 収集** — ユーザー名、メール、電話、人物、ドメイン、IP、URL、文書、画像、暗号資産、チリ公開記録、脅威インテリジェンス。
- **証拠管理** — UUID、SHA-256、出典、収集日時、検証状態を備えた追記型エビデンス。
- **相関エンジン** — 別名類似性、共有インフラ、コミュニティ、中心性、異常、仮説と矛盾。身元を自動確認しません。
- **GEOINT / タイムライン** — 精度と出典を保持した GeoJSON、イベント日・公開日・収集日の分離。
- **ローカル AI（任意）** — Ollama / OpenAI 互換エンドポイント、10 エージェント、証拠に基づく RAG、プロンプトインジェクション対策。
- **レポート** — PDF / HTML / Markdown / JSON / CSV。

## クイックスタート

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app
```

Windows は `start.bat`、Linux/macOS は `./start.sh`。実行後 `http://127.0.0.1:8787` を開きます。

### 実行ファイルのビルド

```bat
build_exe.bat
```

```bash
bash scripts/build_linux.sh
bash scripts/build_macos.sh
```

## セキュリティとプライバシー

- `127.0.0.1` のみで待ち受け、テレメトリはありません。
- SSRF 対策、アップロード検証、CSP、CSRF、API キーの暗号化保存。
- 地図タイルは OpenStreetMap を開いた時のみ読み込みます。
- 公開情報のみを対象とし、不正アクセスや監視行為を目的としません。

## ドキュメント

[INSTALLATION](INSTALLATION.md) · [ARCHITECTURE](ARCHITECTURE.md) · [SECURITY](SECURITY.md) · [USER_GUIDE](USER_GUIDE.md) · [SOURCE_CATALOG](SOURCE_CATALOG.md) · [CHANGELOG](CHANGELOG.md)

## 帰属

[letox4/OsintHunter](https://github.com/letox4/OsintHunter)（MIT）の独立したリブランド／アーキテクチャ進化版です。元の著作権とライセンスは [LICENSE](LICENSE) に保持されています。

<sub>MIT © 2026 letox4 and OsintFsocietyHunter contributors</sub>
