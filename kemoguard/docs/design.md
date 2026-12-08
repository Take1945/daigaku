# KemoGuard（ケモガード） 設計資料

クマ・イノシシ・シカ等の害獣出没情報を地域住民・農家・自治体で共有し、
監視エリア（通学路・農地・住宅地）への接近を自動で警告する地域連携型 Web サービス。

生成済みの高解像度 PNG 図（`docs/tools/generate_diagrams.py` で稼働中 DB のスキーマから自動生成）：

| 図 | ファイル |
| --- | --- |
| システム構成図 | [`images/architecture.png`](images/architecture.png) |
| ER 図（全7テーブル・全カラム・PK/FK） | [`images/er_diagram.png`](images/er_diagram.png) |
| 業務・システムフロー | [`images/flowchart.png`](images/flowchart.png) |
| シーケンス図 | [`images/sequence_diagram.png`](images/sequence_diagram.png) |
| 画面遷移図 | [`images/screen_flow.png`](images/screen_flow.png) |
| DDL | [`schema.sql`](schema.sql) |

## 1. システム構成

| 層 | 技術 |
| --- | --- |
| フロントエンド | HTML5 / Tailwind CSS (CDN) / Vanilla JavaScript (Fetch API) |
| 地図・グラフ | Leaflet 1.9 + OpenStreetMap タイル / Chart.js 4 |
| バックエンド | PHP 8.2（PDO プリペアドステートメント、JSON REST API、画面レンダリング） |
| データベース | MySQL 8.0（utf8mb4） |
| 実行環境 | Docker Compose（php:8.2-apache + mysql:8.0 + phpMyAdmin）/ XAMPP |

```mermaid
flowchart LR
  subgraph Browser[ブラウザ]
    UI[index.php / sighting_detail.php / analytics.php / traps.php<br/>Tailwind + Leaflet + Chart.js]
  end
  subgraph Web[PHP 8.2 + Apache]
    Pages[画面 PHP<br/>includes/header.php・footer.php]
    API[api/sightings.php<br/>api/update_status.php<br/>api/zones.php<br/>api/alerts.php<br/>api/stats.php<br/>api/traps.php<br/>api/upload.php]
    Logic[includes/functions.php<br/>ハバーサイン距離計算・アラート判定]
  end
  Up[(uploads/<br/>投稿写真)]
  DB[(MySQL 8.0<br/>kemoguard)]
  OSM[(OpenStreetMap<br/>タイル)]
  UI -- HTML --> Pages
  UI -- Fetch JSON --> API
  API --> Logic
  Pages --> DB
  API --> DB
  API --> Up
  UI -- タイル取得 --> OSM
```

## 2. 画面・API 一覧

| 区分 | パス | 内容 |
| --- | --- | --- |
| 画面 | `index.php` | サマリーカード4枚・緊急アラートバナー・目撃マップ（獣種別色分けピン、監視エリア円）・絞り込み一覧 |
| 画面 | `sighting_detail.php?id=` | 目撃詳細・ミニ地図・周辺エリア距離・対応ステータス更新フォーム・対応履歴タイムライン |
| 画面 | `analytics.php` | 獣種別（棒・円）・時間帯別・7日推移グラフ、監視エリアの一覧／追加／ON・OFF／削除 |
| 画面 | `traps.php` | わな設置マップ・一覧（稼働中／捕獲あり／停止中、24時間超の要見回り表示）・見回りログ記録・わな新規設置・停止／再稼働 |
| 共通 | ヘッダー | 未読アラートバッジ付き通知ドロワー、ナビゲーション、新規投稿モーダル |
| API | `GET /api/sightings.php` | 目撃一覧（`animal_type` / `risk_level` / `status` で絞り込み）、`?id=` で1件 |
| API | `POST /api/sightings.php` | 目撃登録＋自動アラート判定（JSON / フォーム両対応） |
| API | `GET /api/update_status.php?sighting_id=` | 対応履歴取得 |
| API | `POST /api/update_status.php` | ステータス更新＋`sighting_updates` へ履歴保存 |
| API | `GET/POST /api/zones.php` | 監視エリア一覧（エリア内目撃件数付き）・追加・`toggle`・`delete` |
| API | `GET/POST /api/alerts.php` | 未読件数＋アラート一覧、`read` / `read_all` |
| API | `GET /api/stats.php` | サマリー・獣種別・危険度別・時間帯別・日別統計 |
| API | `GET /api/traps.php` | わな一覧＋サマリー（稼働中・捕獲あり・要見回り・30日捕獲数）、`?id=` で1件＋見回りログ |
| API | `POST /api/traps.php` | わな新規設置、`action=log`（見回りログ記録・捕獲時は状態を CAPTURED に）、`action=set_status`（ACTIVE / INACTIVE） |
| API | `POST /api/upload.php` | 写真アップロード（multipart `photo`、JPEG/PNG/WebP/GIF・5MB 以下）→ `uploads/` の URL を返す |

エラー時は `{"error": "...", "details": {...}}` を返し、HTTP ステータスは 400 / 404 / 405 / 422 / 500 を使い分ける。

## 3. ER 図

```mermaid
erDiagram
  users ||--o{ sightings : "投稿する"
  users ||--o{ sighting_updates : "対応する"
  sightings ||--o{ sighting_updates : "履歴を持つ"
  sightings ||--o{ alerts : "発信する"
  zones ||--o{ alerts : "対象エリア"
  users ||--o{ traps : "管理する"
  traps ||--o{ trap_logs : "見回り記録"
  users ||--o{ trap_logs : "記録する"

  users {
    INT id PK
    VARCHAR name
    VARCHAR email UK
    ENUM role "RESIDENT / FARMER / ADMIN"
    DATETIME created_at
  }
  sightings {
    INT id PK
    INT user_id FK "NULL可"
    ENUM animal_type "BEAR / BOAR / DEER / OTHER"
    ENUM risk_level "LOW / MEDIUM / HIGH"
    ENUM status "UNVERIFIED / VERIFYING / RESOLVED"
    DOUBLE latitude
    DOUBLE longitude
    VARCHAR location_label
    INT head_count
    TEXT description
    TEXT image_url "NULL可"
    DATETIME sighted_at
    DATETIME created_at
  }
  sighting_updates {
    INT id PK
    INT sighting_id FK
    INT user_id FK "NULL可"
    VARCHAR prev_status
    VARCHAR next_status
    TEXT note
    DATETIME created_at
  }
  zones {
    INT id PK
    VARCHAR name
    ENUM zone_type "RESIDENTIAL / FARMLAND / SCHOOL_ROUTE"
    DOUBLE center_lat
    DOUBLE center_lng
    DOUBLE radius_meters
    TINYINT alert_enabled
  }
  alerts {
    INT id PK
    INT sighting_id FK
    INT zone_id FK "NULL可"
    VARCHAR message
    TINYINT is_read
    DATETIME created_at
  }
  traps {
    INT id PK
    VARCHAR name
    ENUM trap_type "BOX / SNARE / ENCLOSURE"
    ENUM target_animal "BEAR / BOAR / DEER / OTHER"
    ENUM status "ACTIVE / CAPTURED / INACTIVE"
    DOUBLE latitude
    DOUBLE longitude
    VARCHAR location_label
    INT manager_user_id FK "NULL可"
    DATETIME installed_at
    DATETIME last_checked_at "NULL可"
  }
  trap_logs {
    INT id PK
    INT trap_id FK
    INT user_id FK "NULL可"
    ENUM result "EMPTY / CAPTURED / TRIGGERED / MAINTENANCE"
    ENUM captured_animal "NULL可"
    INT captured_count
    TEXT note
    DATETIME checked_at
  }
```

## 4. フローチャート：目撃投稿と自動アラート判定

```mermaid
flowchart TD
  A([利用者が地図をクリック]) --> B[緯度・経度を取得し<br/>「この地点の目撃情報を投稿する」]
  B --> C[投稿モーダルに緯度・経度を自動入力]
  C --> D{獣種 = クマ?}
  D -- はい --> E[危険度を「高：警戒」に自動選択]
  D -- いいえ --> F[危険度を利用者が選択]
  E --> G[POST /api/sightings.php]
  F --> G
  G --> H{入力検証 OK?}
  H -- いいえ --> I[422 エラー・項目別メッセージ表示] --> C
  H -- はい --> J[トランザクション開始<br/>sightings へ INSERT]
  J --> K[有効な zones を取得]
  K --> L[各エリアとの距離を<br/>ハバーサイン公式で計算]
  L --> M{距離 ≤ radius_meters?}
  M -- はい --> N[エリア名付きアラートを<br/>alerts へ INSERT]
  M -- いいえ --> O{全エリア判定済み?}
  N --> O
  O -- いいえ --> L
  O -- はい --> P{risk_level = HIGH かつ<br/>エリアアラート 0 件?}
  P -- はい --> Q[高危険度アラートを INSERT]
  P -- いいえ --> R[COMMIT]
  Q --> R
  R --> S[201: 登録結果・生成アラート・未読件数を返却]
  S --> T[未読バッジ・緊急バナー・地図・サマリーを即時更新<br/>新しいピンへフォーカス]
```

## 5. シーケンス図

### 5.1 目撃投稿 → アラート生成

```mermaid
sequenceDiagram
  actor U as 住民・農家
  participant B as ブラウザ (dashboard.js / common.js)
  participant S as api/sightings.php
  participant F as functions.php
  participant DB as MySQL

  U->>B: 地図をクリック
  B->>B: 緯度・経度取得 → 投稿モーダル表示
  U->>B: 獣種・危険度・日時・頭数などを入力して「投稿する」
  B->>S: POST /api/sightings.php (JSON)
  S->>S: 入力検証
  S->>DB: BEGIN / INSERT INTO sightings
  S->>F: generate_alerts()
  F->>DB: SELECT * FROM zones WHERE alert_enabled = 1
  loop 各監視エリア
    F->>F: haversine_distance()
    alt 半径内
      F->>DB: INSERT INTO alerts (zone_id あり)
    end
  end
  opt HIGH かつエリア該当なし
    F->>DB: INSERT INTO alerts (zone_id NULL)
  end
  S->>DB: COMMIT
  S-->>B: 201 {sighting, alerts, unread_count}
  B->>B: トースト表示・バッジ／バナー／地図を更新
```

### 5.2 対応ステータス更新

```mermaid
sequenceDiagram
  actor A as 自治体・猟友会
  participant B as ブラウザ (detail.js)
  participant P as api/update_status.php
  participant DB as MySQL

  A->>B: 次のステータス・対応メモを入力
  B->>P: POST /api/update_status.php
  P->>DB: BEGIN / SELECT status ... FOR UPDATE
  P->>DB: UPDATE sightings SET status
  P->>DB: INSERT INTO sighting_updates (prev, next, note)
  opt next_status = RESOLVED
    P->>DB: UPDATE alerts SET is_read = 1
  end
  P->>DB: COMMIT
  P-->>B: 200 {status, updates[]}
  B->>B: ステッパー・バッジ・タイムラインを再描画
```

## 6. アラート判定ロジック

2点間距離（メートル）はハバーサイン公式で算出する（`includes/functions.php` の `haversine_distance()`）。

\[
d = 2R \cdot \operatorname{atan2}\left(\sqrt{a}, \sqrt{1-a}\right),\quad
a = \sin^2\frac{\Delta\varphi}{2} + \cos\varphi_1 \cos\varphi_2 \sin^2\frac{\Delta\lambda}{2},\quad R = 6{,}371{,}000\,\text{m}
\]

| 条件 | 生成されるアラート |
| --- | --- |
| 有効な監視エリアの半径内 | エリアごとに1件（例：`【通学路】津久井中央小学校 通学路エリア内（中心から約260m）でクマの目撃情報（危険度：高）`） |
| `risk_level = HIGH` でどのエリアにも該当しない | 1件（例：`【高危険度】津久井湖城山公園 北側登山道でクマの目撃情報`） |
| 上記以外 | 生成しない |

ステータスを「対応済」にすると、その目撃に紐づくアラートは既読になる。

## 7. DB スキーマ（MySQL 8.0 DDL）

[`schema.sql`](schema.sql) に単体で、`database/init.sql` に初期データと合わせて収録している。

```sql
CREATE TABLE users (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  name        VARCHAR(100) NOT NULL,
  email       VARCHAR(255) NOT NULL UNIQUE,
  role        ENUM('RESIDENT','FARMER','ADMIN') NOT NULL DEFAULT 'RESIDENT',
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE sightings (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  user_id         INT NULL,
  animal_type     ENUM('BEAR','BOAR','DEER','OTHER') NOT NULL,
  risk_level      ENUM('LOW','MEDIUM','HIGH') NOT NULL DEFAULT 'LOW',
  status          ENUM('UNVERIFIED','VERIFYING','RESOLVED') NOT NULL DEFAULT 'UNVERIFIED',
  latitude        DOUBLE NOT NULL,
  longitude       DOUBLE NOT NULL,
  location_label  VARCHAR(200) NOT NULL,
  head_count      INT NOT NULL DEFAULT 1,
  description     TEXT,
  image_url       TEXT NULL,
  sighted_at      DATETIME NOT NULL,
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_sightings_sighted_at (sighted_at),
  INDEX idx_sightings_filter (animal_type, risk_level, status),
  CONSTRAINT fk_sightings_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE sighting_updates (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  sighting_id  INT NOT NULL,
  user_id      INT NULL,
  prev_status  VARCHAR(20) NOT NULL,
  next_status  VARCHAR(20) NOT NULL,
  note         TEXT,
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_updates_sighting (sighting_id, created_at),
  CONSTRAINT fk_updates_sighting FOREIGN KEY (sighting_id)
    REFERENCES sightings(id) ON DELETE CASCADE,
  CONSTRAINT fk_updates_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE zones (
  id             INT AUTO_INCREMENT PRIMARY KEY,
  name           VARCHAR(120) NOT NULL,
  zone_type      ENUM('RESIDENTIAL','FARMLAND','SCHOOL_ROUTE') NOT NULL,
  center_lat     DOUBLE NOT NULL,
  center_lng     DOUBLE NOT NULL,
  radius_meters  DOUBLE NOT NULL DEFAULT 500,
  alert_enabled  TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE alerts (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  sighting_id  INT NOT NULL,
  zone_id      INT NULL,
  message      VARCHAR(255) NOT NULL,
  is_read      TINYINT(1) NOT NULL DEFAULT 0,
  created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_alerts_unread (is_read, created_at),
  CONSTRAINT fk_alerts_sighting FOREIGN KEY (sighting_id)
    REFERENCES sightings(id) ON DELETE CASCADE,
  CONSTRAINT fk_alerts_zone FOREIGN KEY (zone_id)
    REFERENCES zones(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE traps (
  id               INT AUTO_INCREMENT PRIMARY KEY,
  name             VARCHAR(120) NOT NULL,
  trap_type        ENUM('BOX','SNARE','ENCLOSURE') NOT NULL,
  target_animal    ENUM('BEAR','BOAR','DEER','OTHER') NOT NULL,
  status           ENUM('ACTIVE','CAPTURED','INACTIVE') NOT NULL DEFAULT 'ACTIVE',
  latitude         DOUBLE NOT NULL,
  longitude        DOUBLE NOT NULL,
  location_label   VARCHAR(200) NOT NULL,
  manager_user_id  INT NULL,
  installed_at     DATETIME NOT NULL,
  last_checked_at  DATETIME NULL,
  INDEX idx_traps_status (status, last_checked_at),
  CONSTRAINT fk_traps_manager FOREIGN KEY (manager_user_id)
    REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE trap_logs (
  id               INT AUTO_INCREMENT PRIMARY KEY,
  trap_id          INT NOT NULL,
  user_id          INT NULL,
  result           ENUM('EMPTY','CAPTURED','TRIGGERED','MAINTENANCE') NOT NULL,
  captured_animal  ENUM('BEAR','BOAR','DEER','OTHER') NULL,
  captured_count   INT NOT NULL DEFAULT 0,
  note             TEXT,
  checked_at       DATETIME NOT NULL,
  INDEX idx_trap_logs_trap (trap_id, checked_at),
  CONSTRAINT fk_trap_logs_trap FOREIGN KEY (trap_id)
    REFERENCES traps(id) ON DELETE CASCADE,
  CONSTRAINT fk_trap_logs_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

## 8. 初期サンプルデータ概要（相模原市緑区 津久井・相模湖周辺）

| テーブル | 件数 | 内容 |
| --- | --- | --- |
| users | 3 | 佐藤 健太（地域住民）、鈴木 美咲（農家）、高橋 誠（緑区役所 鳥獣対策担当） |
| zones | 3 | 津久井中央小学校 通学路エリア（600m）、根小屋地区 観光農園・畑エリア（800m）、相模湖駅前 住宅周辺エリア（700m） |
| sightings | 10 | クマ3・イノシシ3・シカ3・その他1。未確認4／確認中3／対応済3。35分前〜4日前 |
| sighting_updates | 9 | 確認中・対応済への遷移履歴 |
| alerts | 6 | 未読3件（通学路のクマ、農園のイノシシ、城山公園のクマ）＋既読3件 |
| traps | 5 | 箱わな3・くくりわな1・囲いわな1。稼働中3（うち要見回り1）／捕獲あり1／停止中1 |
| trap_logs | 7 | 異常なし・整備・空はじき・捕獲（イノシシ）などの見回り記録 |

日時は `NOW()` からの相対値で投入するため、いつ読み込んでも「直近1時間以内の目撃」が含まれる。

## 9. セキュリティ・品質上の配慮

- SQL はすべて PDO プリペアドステートメント（`ATTR_EMULATE_PREPARES = false`）で実行。
- 画面出力は `htmlspecialchars`（PHP）／`esc()`（JS）でエスケープし XSS を防止。
- 列挙値（獣種・危険度・ステータス・エリア種別）はホワイトリストで検証。画像URLは `http(s)://`・サンプル画像・`uploads/` のみ許可。
- 写真アップロードはサイズ（5MB）・`finfo` による MIME・`getimagesize` による画像内容を検証し、ランダムなファイル名で保存。`uploads/.htaccess` で PHP 実行を無効化し画像以外の配信を拒否。
- 登録・ステータス更新はトランザクションで原子的に実行（ステータス更新は `SELECT ... FOR UPDATE`）。
- `.htaccess` で `config/`・`database/`・`includes/` などへの直接アクセスを拒否。
