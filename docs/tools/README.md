# ドキュメント生成スクリプト

`generate_docs.py` はリポジトリのソースコード（Gradle 設定・Entity・ナビゲーション・列挙型・DAO・テストなど）を解析し、次のファイルを生成します。

| 出力 | 内容 |
|---|---|
| `docs/app_specification.docx` | アプリ仕様書（表紙＋第1〜6章） |
| `docs/app_presentation.pptx` | プレゼン資料（16:9・10枚） |
| `docs/images/*.png` | 画面遷移図・ER図・処理フローチャート（Graphviz） |
| `docs/source_code.zip` | git 管理下のソースコード一式（`docs/` を除く） |

`docs/images/screenshots/` はエミュレータで撮影した画面で、スクリプトはこれを読み込むだけです。

## 必要な環境（Ubuntu の例）

```bash
sudo apt-get install -y fonts-noto-cjk graphviz          # 必須：日本語フォントと dot コマンド
sudo apt-get install -y libreoffice-writer libreoffice-impress poppler-utils  # 任意：PDF プレビュー
pip install -r docs/tools/requirements.txt
```

## 実行

```bash
python3 docs/tools/generate_docs.py                      # 生成
python3 docs/tools/generate_docs.py --date 2026-12-08    # 作成日を指定
python3 docs/tools/generate_docs.py --preview-dir /tmp/preview  # PDF と各ページの PNG も出力
```

文書のフォントは Noto Sans CJK JP を指定しています。フォントがない環境で docx / pptx を開くと、別の日本語フォントで表示されます。
