# KemoGuard（ケモガード）

クマ・イノシシ・シカ等の害獣出没情報を、地域住民・農家・自治体で共有する地域連携型 Web サービスです。
地図上で目撃情報を投稿・閲覧でき、監視エリア（通学路・農地・住宅地）内の出没や高危険度の目撃は自動でアラートが発信されます。

- PHP 8.2 / MySQL 8.0（utf8mb4）/ PDO プリペアドステートメント
- HTML5 + Tailwind CSS (CDN) + Vanilla JavaScript (Fetch API)
- Leaflet + OpenStreetMap（APIキー不要）/ Chart.js
- 設計資料（ER図・フローチャート・シーケンス図・DDL）：[`docs/design.md`](docs/design.md)、PNG 図は [`docs/images/`](docs/images/)、DDL は [`docs/schema.sql`](docs/schema.sql)
- 提出資料：レポート [`docs/report.docx`](docs/report.docx)（PDF版 [`docs/report.pdf`](docs/report.pdf)）、プレゼン [`docs/presentation.pptx`](docs/presentation.pptx)（PDF版 [`docs/presentation.pdf`](docs/presentation.pdf)）

## 起動手順

### A. Docker（推奨・コマンド1つ）

前提：Docker Desktop（または Docker Engine + Compose v2）

```bash
cd kemoguard
docker compose up -d --build
```

| URL | 内容 |
| --- | --- |
| http://localhost:8080 | KemoGuard 本体 |
| http://localhost:8081 | phpMyAdmin（DB の中身確認用） |

- 初回起動時に `database/init.sql` が自動で読み込まれ、サンプルデータが投入されます（MySQL の初期化に 20〜30 秒ほどかかります）。
- **サンプルデータを初期状態に戻す**（デモ撮影前に推奨）：

  ```bash
  docker compose down -v && docker compose up -d
  ```

  目撃日時は読み込み時刻からの相対値で投入されるため、毎回「35分前のクマ目撃」などが再現されます。
- 停止：`docker compose down`
- ポートを変更したい場合は `docker-compose.yml` の `8080:80` / `8081:80` / `3307:3306` を編集してください。

### B. XAMPP / MAMP 等の既存 PHP + MySQL 環境

1. `kemoguard` フォルダを公開ディレクトリにコピー（例：`C:\xampp\htdocs\kemoguard`）。
2. MySQL を起動し、初期化 SQL を読み込む。
   - phpMyAdmin の「インポート」で `database/init.sql` を選択、または
   - `mysql -u root -p < database/init.sql`
   - `kemoguard` データベースの作成からテーブル作成・サンプルデータ投入まで一括で行われます（再実行すると初期状態に戻ります）。
3. 必要に応じて `config/database.php` の接続情報（デフォルト：`127.0.0.1:3306` / `root` / パスワードなし）を編集。
4. ブラウザで http://localhost/kemoguard/ を開く。

### C. PHP ビルトインサーバー + MySQL

```bash
mysql -u root -p < database/init.sql
cd kemoguard
DB_USER=root DB_PASS=yourpass php -S localhost:8000
# → http://localhost:8000
```

`pdo_mysql` 拡張が有効な PHP 8.2 以上が必要です。接続情報は環境変数 `DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASS` でも上書きできます。

> 地図タイル・Tailwind・Leaflet・Chart.js は CDN から読み込むため、インターネット接続が必要です。

## 画面と機能

| 画面 | 主な機能 |
| --- | --- |
| ダッシュボード・目撃マップ（`index.php`） | サマリーカード4枚（総件数／直近24時間／高危険度／未確認・対応中）、緊急アラートバナー、獣種別色分けピン（クマ=赤・イノシシ=オレンジ・シカ=黄・その他=グレー）、監視エリアの半透明円、地図クリック→その地点で投稿、獣種・危険度・ステータスの絞り込み、一覧クリックでピンへフォーカス |
| 新規投稿モーダル（全画面共通ヘッダーの「目撃情報を投稿」） | 獣種／危険度（クマ選択で自動的に「高：警戒」）／地図クリックまたはプリセット地点で位置指定／日時（初期値＝現在時刻）／頭数 1〜10／メモ／写真アップロード（JPEG・PNG・WebP・GIF、5MB まで）または画像URL（サンプル画像ボタンあり） |
| 目撃詳細（`sighting_detail.php?id=`） | 詳細情報・ミニ地図・周辺監視エリアとの距離、対応ステータス更新（未確認→確認中→対応済＋対応メモ）、対応履歴タイムライン |
| 出没傾向分析・監視エリア（`analytics.php`） | 獣種別棒グラフ・円グラフ、時間帯別（早朝・日中・夕方・夜間）グラフ、7日間推移、監視エリアの追加・アラート ON/OFF・削除 |
| わな監視・捕獲ログ（`traps.php`） | わな設置マップ・一覧（稼働中／捕獲あり／停止中、最終見回りから24時間超で「要見回り」）、見回り結果（異常なし／捕獲あり／空はじき／整備）の記録、捕獲時は状態を「捕獲あり」に自動更新、わなの新規設置・停止／再稼働 |
| 通知ドロワー（ヘッダーのベル） | 未読件数バッジ、アラート一覧、クリックで既読＆詳細へ、すべて既読 |

### 自動アラート判定

`POST /api/sightings.php` で目撃情報を保存すると、PHP 側で次の判定を行い `alerts` テーブルへ自動 INSERT します。

1. アラート有効な各監視エリアについて、中心点との距離を**ハバーサイン公式**で計算し、半径内ならエリア名付きアラートを生成。
2. `risk_level = HIGH` でどのエリアにも該当しない場合は「高危険度」アラートを生成。

生成結果はレスポンスで返され、画面上の未読バッジ・緊急バナー・トーストに即時反映されます。

## API

| メソッド | パス | 内容 |
| --- | --- | --- |
| GET | `/api/sightings.php?animal_type=&risk_level=&status=` | 目撃一覧（絞り込み） |
| GET | `/api/sightings.php?id=1` | 目撃1件 |
| POST | `/api/sightings.php` | 目撃登録＋アラート判定 |
| GET | `/api/update_status.php?sighting_id=1` | 対応履歴 |
| POST | `/api/update_status.php` | ステータス更新＋履歴保存 |
| GET / POST | `/api/zones.php` | 監視エリア一覧・追加・`toggle`・`delete` |
| GET / POST | `/api/alerts.php` | 未読件数・一覧・`read`・`read_all` |
| GET | `/api/stats.php` | サマリー・グラフ用統計 |
| GET | `/api/traps.php`（`?id=1`） | わな一覧＋サマリー／1件＋見回りログ |
| POST | `/api/traps.php` | わな設置、`action=log`（見回りログ）、`action=set_status` |
| POST | `/api/upload.php` | 写真アップロード（multipart `photo`） |

例：

```bash
curl -X POST http://localhost:8080/api/sightings.php \
  -H 'Content-Type: application/json' \
  -d '{"animal_type":"BEAR","risk_level":"HIGH","latitude":35.5866,"longitude":139.2712,
       "location_label":"津久井中央小学校 前","head_count":1,"user_id":1}'
```

## ディレクトリ構成

```
kemoguard/
├── index.php / sighting_detail.php / analytics.php / traps.php   画面
├── api/            sightings.php, update_status.php, zones.php, alerts.php, stats.php, traps.php, upload.php
├── includes/       bootstrap.php（PDO接続）, functions.php（定数・ハバーサイン・アラート判定）, header.php, footer.php
├── assets/         js/（common, dashboard, detail, analytics, traps）, css/app.css, img/（サンプル画像）
├── config/database.php
├── database/init.sql   CREATE TABLE + サンプルデータ INSERT
├── uploads/            投稿写真の保存先（.htaccess でスクリプト実行禁止）
├── docs/
│   ├── design.md       ER図・フローチャート・シーケンス図（Mermaid）・DDL
│   ├── schema.sql      DB スキーマ定義（7テーブル）
│   ├── images/         設計図 PNG・画面スクリーンショット
│   ├── report.docx / report.pdf              提出用レポート
│   ├── presentation.pptx / presentation.pdf  プレゼン資料
│   └── tools/          図・レポート・スライドの生成スクリプト（Python）
├── docker/Dockerfile
└── docker-compose.yml
```

## サンプルデータ（相模原市緑区 津久井・相模湖周辺）

- ユーザー：佐藤 健太（地域住民）、鈴木 美咲（農家）、高橋 誠（緑区役所 鳥獣対策担当）
- 監視エリア：津久井中央小学校 通学路エリア／根小屋地区 観光農園・畑エリア／相模湖駅前 住宅周辺エリア
- 目撃情報 10 件（クマ3・イノシシ3・シカ3・その他1、未確認／確認中／対応済が混在、35分前〜4日前）
- 対応履歴 9 件、アラート 6 件（うち未読 3 件）
- わな 5 基（稼働中3・捕獲あり1・停止中1）、見回りログ 7 件

## おすすめデモ操作シナリオ（約2分）

撮影前に `docker compose down -v && docker compose up -d` でデータを初期化しておくと、未読アラート3件の状態から始められます。

| 時間 | 操作 | 見せるポイント |
| --- | --- | --- |
| 0:00〜0:15 | ダッシュボードを表示 | 赤い緊急アラートバナー、サマリーカード4枚、ベルの未読バッジ「3」 |
| 0:15〜0:30 | 地図を拡大・ピンをクリック | 獣種別の色分けピン（クマは点滅）、通学路・農地・住宅地の円、ポップアップの情報 |
| 0:30〜0:40 | 右の一覧で「獣種：クマ」に絞り込み → 1件クリック | 地図がピンへフォーカスしてポップアップ表示 |
| 0:40〜1:05 | 「条件をクリア」→ 地図上の**津久井中央小学校の青い円の中**をクリック →「この地点の目撃情報を投稿する」 | 緯度・経度が自動入力される。獣種で「イノシシ」→「クマ」と切り替え、危険度が自動で「高：警戒」になる様子。サンプル画像ボタン、メモを入力して投稿 |
| 1:05〜1:15 | 投稿直後 | 「アラート発信」トースト、未読バッジ 3→4、バナーが新しい通学路アラートに更新、新しいピンへ自動フォーカス |
| 1:15〜1:40 | ポップアップの「詳細を見る」→ 詳細画面 | ミニ地図とエリア距離（エリア内）、ステータスを「確認中」にしてメモ「猟友会へ出動を要請・パトロール実施」で更新 → 「対応済」+「電気柵点検完了」で更新、タイムラインに履歴が積まれる |
| 1:40〜2:00 | 「出没傾向分析・監視エリア」へ | 獣種別・時間帯別グラフ、監視エリアのアラート ON/OFF 切り替え、地図クリックで新しいエリアを追加 |
| 2:00〜2:20 | 「わな監視・捕獲ログ」へ | 「捕獲あり」「要見回り」のわな、見回りログのタイムライン。「三ヶ木 道志川沿い 囲いわな」を選び「異常なし」で記録すると要見回りが解消される |

## トラブルシューティング

- **「データベースに接続できません」画面が出る**：MySQL の初期化中の可能性があります。30秒ほど待って再読み込みしてください。XAMPP の場合は `config/database.php` を確認してください。
- **文字化けする**：`init.sql` は UTF-8 で保存されています。phpMyAdmin でインポートする際は文字コード `utf-8` を選択してください。
- **ポート 8080 / 3307 が使用中**：`docker-compose.yml` のポート番号を変更してください。
