# OsintFsocietyHunter 3.0

**Advanced Intelligence & Evidence Platform** — 公開データを、構造化され・証拠に紐づき・説明可能な
インテリジェンスへ変換するローカルファーストの OSINT / SOCMINT / GEOINT / CTI ワークステーションです。

> **EVIDENCE FIRST · PRIVACY FIRST · LOCAL FIRST · EXPLAINABLE INTELLIGENCE**
>
> 必須のクラウドサービスなし。テレメトリなし。シミュレーション結果なし。AI なしでも動作します。

[English](README.md) · [Español](README.es.md) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY.md)

## 3.0 の主な機能

- 49 アダプターの実状態と、説明可能な信頼性スコア
- エンティティ候補・同姓同名リスク・人間によるレビュー
- 時間的インテリジェンス（有効期間、スナップショット、リプレイ）
- グラフ分析（コミュニティ、PageRank、中心性、経路、時間グラフ）
- GEOINT の精度レベル・座標削減・仮名化
- CTI（IOC、TLP、STIX 2.1、MITRE ATT&CK、MISP ペイロード）
- 隔離された文書パーサー（実行ファイル・マクロ・ZIP bomb・XXE を拒否）
- 署名付きチェックポイントによる証拠の完全性
- 16 エージェントのローカル AI オーケストレーター（予算・引用検証・インジェクション対策）
- ローカル RAG、21 セクションのレポート、プライバシー治理、評価ラボ
- 12 のワークベンチを備えた Command Center UI

## クイックスタート

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app
```

**http://127.0.0.1:8787** を開きます。サーバーはループバックのみにバインドされます。

```bash
pip install -r requirements-dev.txt
python -m compileall app
pytest -q
```

このリリースの結果: **156 passed**。

## 明示的な制限

- 公開ソースは利用不能・制限・不完全な場合があります。実際の状態が UI に表示されます。
- 別名・写真・共有インフラの一致は身元を確認しません。検証は人間が行います。
- IP ジオロケーションは概算であり、人物の物理的位置ではありません。
- ヒューリスティックな信頼度は較正確率ではありません。
- ライブ TAXII/MISP、実 OCR、各 OS のパッケージ済みバイナリは本環境では `NOT_VERIFIED` です。
- `pip-audit` は実際に実行して記録した場合のみ PASS と記載します。

## ライセンス

[LICENSE](LICENSE) を参照してください。公開データと正当な権限の範囲でのみ使用してください。
