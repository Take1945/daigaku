-- =====================================================================
-- KemoGuard（ケモガード）データベース初期化スクリプト
-- MySQL 8.0 / utf8mb4
--   * テーブル作成（7テーブル）と初期サンプルデータ投入を一括で行います。
--   * 目撃日時は NOW() からの相対値で投入されるため、いつ読み込んでも
--     「直近1時間以内〜過去数日」のデータになります。
-- 使い方（XAMPP 等）: mysql -u root -p < database/init.sql
-- =====================================================================

SET NAMES utf8mb4;
SET time_zone = '+09:00';

CREATE DATABASE IF NOT EXISTS kemoguard
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE kemoguard;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS trap_logs;
DROP TABLE IF EXISTS traps;
DROP TABLE IF EXISTS alerts;
DROP TABLE IF EXISTS sighting_updates;
DROP TABLE IF EXISTS sightings;
DROP TABLE IF EXISTS zones;
DROP TABLE IF EXISTS users;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- 1. users : 利用者（地域住民・農家・自治体管理者）
-- ---------------------------------------------------------------------
CREATE TABLE users (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  name        VARCHAR(100) NOT NULL,
  email       VARCHAR(255) NOT NULL UNIQUE,
  role        ENUM('RESIDENT','FARMER','ADMIN') NOT NULL DEFAULT 'RESIDENT',
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 2. sightings : 目撃情報
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- 3. sighting_updates : 対応ステータス更新履歴
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- 4. zones : 監視エリア（通学路・農地・住宅地）
-- ---------------------------------------------------------------------
CREATE TABLE zones (
  id             INT AUTO_INCREMENT PRIMARY KEY,
  name           VARCHAR(120) NOT NULL,
  zone_type      ENUM('RESIDENTIAL','FARMLAND','SCHOOL_ROUTE') NOT NULL,
  center_lat     DOUBLE NOT NULL,
  center_lng     DOUBLE NOT NULL,
  radius_meters  DOUBLE NOT NULL DEFAULT 500,
  alert_enabled  TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- 5. alerts : 自動生成アラート
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- traps：わな（箱わな・くくりわな・囲いわな）
-- ---------------------------------------------------------------------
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

-- ---------------------------------------------------------------------
-- trap_logs：わなの見回り・捕獲ログ
-- ---------------------------------------------------------------------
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

-- =====================================================================
-- 初期サンプルデータ（神奈川県相模原市緑区 津久井・相模湖周辺）
-- =====================================================================

INSERT INTO users (id, name, email, role, created_at) VALUES
  (1, '佐藤 健太', 'kenta.sato@example.jp',      'RESIDENT', NOW() - INTERVAL 30 DAY),
  (2, '鈴木 美咲', 'misaki.suzuki@example.jp',   'FARMER',   NOW() - INTERVAL 25 DAY),
  (3, '高橋 誠（緑区役所 鳥獣対策担当）', 'makoto.takahashi@example.jp', 'ADMIN', NOW() - INTERVAL 60 DAY);

INSERT INTO zones (id, name, zone_type, center_lat, center_lng, radius_meters, alert_enabled) VALUES
  (1, '津久井中央小学校 通学路エリア',   'SCHOOL_ROUTE', 35.5868, 139.2715, 600, 1),
  (2, '根小屋地区 観光農園・畑エリア',   'FARMLAND',     35.5795, 139.2470, 800, 1),
  (3, '相模湖駅前 住宅周辺エリア',       'RESIDENTIAL',  35.6145, 139.1905, 700, 1);

INSERT INTO sightings
  (id, user_id, animal_type, risk_level, status, latitude, longitude, location_label, head_count, description, image_url, sighted_at, created_at)
VALUES
  (1, 1, 'BEAR', 'HIGH', 'UNVERIFIED', 35.5880, 139.2690,
   '中野 津久井中央小学校 通学路（県道沿い）', 1,
   '通学路脇の竹林から体長1m程度のツキノワグマが出てくるのを目撃。車のクラクションで山側へ戻っていった。',
   'assets/img/sample_bear.svg',
   NOW() - INTERVAL 35 MINUTE, NOW() - INTERVAL 30 MINUTE),

  (2, 2, 'BOAR', 'MEDIUM', 'VERIFYING', 35.5810, 139.2455,
   '根小屋 観光農園（ブルーベリー畑）', 3,
   '親1頭・子2頭のイノシシが畑の畝を掘り返していた。電気柵の一部が倒れている。',
   'assets/img/sample_boar.svg',
   NOW() - INTERVAL 3 HOUR, NOW() - INTERVAL 170 MINUTE),

  (3, 1, 'BEAR', 'HIGH', 'VERIFYING', 35.5915, 139.2600,
   '津久井湖城山公園 北側登山道', 1,
   '登山道の中腹で木に爪痕と糞を発見。直後に斜面を移動する黒い影を確認。',
   NULL,
   NOW() - INTERVAL 6 HOUR, NOW() - INTERVAL 5 HOUR),

  (4, 2, 'DEER', 'LOW', 'RESOLVED', 35.6070, 139.2340,
   '青山 県道513号沿いの畑', 2,
   'ニホンジカ2頭が夕方に道路を横断。農作物の被害はなし。',
   'assets/img/sample_deer.svg',
   TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '17:20:00'), TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '17:45:00')),

  (5, 1, 'BOAR', 'HIGH', 'RESOLVED', 35.6150, 139.1920,
   '相模湖駅前 与瀬 住宅街', 1,
   '深夜、住宅街のゴミ集積所をイノシシ（成獣）が荒らしていた。体が大きく興奮していたため警戒。',
   NULL,
   TIMESTAMP(CURDATE() - INTERVAL 2 DAY, '23:10:00'), TIMESTAMP(CURDATE() - INTERVAL 2 DAY, '23:25:00')),

  (6, 2, 'DEER', 'MEDIUM', 'UNVERIFIED', 35.6035, 139.2170,
   '三ヶ木 畑周辺（道志川沿い）', 4,
   '夜間にシカの群れ（4頭）が畑に侵入し、キャベツの食害が発生。',
   NULL,
   NOW() - INTERVAL 10 HOUR, NOW() - INTERVAL 9 HOUR),

  (7, 3, 'BEAR', 'HIGH', 'RESOLVED', 35.5650, 139.2280,
   '鳥屋 宮ヶ瀬方面 林道入口', 2,
   '親子とみられるクマ2頭を林道入口付近で目撃。林道を一時通行止めとし、注意看板を設置。',
   NULL,
   TIMESTAMP(CURDATE() - INTERVAL 3 DAY, '06:15:00'), TIMESTAMP(CURDATE() - INTERVAL 3 DAY, '06:40:00')),

  (8, 1, 'OTHER', 'LOW', 'UNVERIFIED', 35.5960, 139.2650,
   '太井 民家裏の物置付近', 1,
   'ハクビシンらしき動物が屋根伝いに移動しているのを目撃。',
   NULL,
   NOW() - INTERVAL 20 HOUR, NOW() - INTERVAL 19 HOUR),

  (9, 2, 'BOAR', 'MEDIUM', 'UNVERIFIED', 35.5780, 139.2500,
   '根小屋 サツマイモ畑（電気柵付近）', 2,
   '電気柵の外側を2頭のイノシシがうろついていた。柵内への侵入はなし。',
   NULL,
   TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '05:30:00'), TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '06:00:00')),

  (10, 1, 'DEER', 'LOW', 'VERIFYING', 35.6090, 139.1980,
   '相模湖 嵐山 登山口', 1,
   '登山口付近でオスのシカ1頭が角を木にこすりつけていた。',
   'assets/img/sample_deer.svg',
   TIMESTAMP(CURDATE() - INTERVAL 4 DAY, '13:05:00'), TIMESTAMP(CURDATE() - INTERVAL 4 DAY, '13:30:00'));

INSERT INTO sighting_updates (sighting_id, user_id, prev_status, next_status, note, created_at) VALUES
  (2, 3, 'UNVERIFIED', 'VERIFYING', '津久井猟友会へ連絡済み。本日午後に現地確認と電気柵の点検を実施予定。', NOW() - INTERVAL 2 HOUR),
  (3, 3, 'UNVERIFIED', 'VERIFYING', '公園管理事務所と連携し、北側登山道を一時閉鎖。周辺パトロールを開始。', NOW() - INTERVAL 4 HOUR),
  (4, 3, 'UNVERIFIED', 'VERIFYING', '現地を確認。シカの足跡を確認。', TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '18:30:00')),
  (4, 3, 'VERIFYING',  'RESOLVED',  '農作物被害なし。ドライバー向け注意看板を設置し対応完了。', TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '20:00:00')),
  (5, 3, 'UNVERIFIED', 'VERIFYING', '警察・猟友会と合同で夜間パトロールを実施。', TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '00:30:00')),
  (5, 3, 'VERIFYING',  'RESOLVED',  '箱わなを設置し翌朝捕獲。ゴミ集積所にネットを追加設置し対応完了。', TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '09:00:00')),
  (7, 3, 'UNVERIFIED', 'VERIFYING', '林道を通行止めとし、猟友会がパトロールを実施。', TIMESTAMP(CURDATE() - INTERVAL 3 DAY, '08:00:00')),
  (7, 3, 'VERIFYING',  'RESOLVED',  '3日間出没なし。注意看板を残して通行止めを解除。', TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '10:00:00')),
  (10, 3, 'UNVERIFIED', 'VERIFYING', '登山者向けに注意喚起を掲示。経過観察中。', TIMESTAMP(CURDATE() - INTERVAL 3 DAY, '10:00:00'));

INSERT INTO alerts (sighting_id, zone_id, message, is_read, created_at) VALUES
  (1, 1,    '【通学路】津久井中央小学校 通学路エリア内（中心から約260m）でクマの目撃情報（危険度：高）', 0, NOW() - INTERVAL 30 MINUTE),
  (2, 2,    '【農地】根小屋地区 観光農園・畑エリア内（中心から約220m）でイノシシ3頭の目撃情報', 0, NOW() - INTERVAL 170 MINUTE),
  (3, NULL, '【高危険度】津久井湖城山公園 北側登山道でクマの目撃情報', 0, NOW() - INTERVAL 5 HOUR),
  (5, 3,    '【住宅地】相模湖駅前 住宅周辺エリア内（中心から約140m）でイノシシの目撃情報（危険度：高）', 1, TIMESTAMP(CURDATE() - INTERVAL 2 DAY, '23:25:00')),
  (7, NULL, '【高危険度】鳥屋 宮ヶ瀬方面 林道入口でクマ2頭の目撃情報', 1, TIMESTAMP(CURDATE() - INTERVAL 3 DAY, '06:40:00')),
  (9, 2,    '【農地】根小屋地区 観光農園・畑エリア内（中心から約320m）でイノシシ2頭の目撃情報', 1, TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '06:00:00'));

INSERT INTO traps (id, name, trap_type, target_animal, status, latitude, longitude, location_label, manager_user_id, installed_at, last_checked_at) VALUES
  (1, '根小屋 観光農園 箱わな A', 'BOX',       'BOAR', 'ACTIVE',   35.5788, 139.2482, '根小屋 観光農園 北側の竹林際',       3, NOW() - INTERVAL 20 DAY, NOW() - INTERVAL 3 HOUR),
  (2, '根小屋 サツマイモ畑 くくりわな', 'SNARE', 'BOAR', 'CAPTURED', 35.5772, 139.2510, '根小屋 サツマイモ畑 電気柵外側の獣道', 2, NOW() - INTERVAL 12 DAY, NOW() - INTERVAL 50 MINUTE),
  (3, '三ヶ木 道志川沿い 囲いわな', 'ENCLOSURE', 'DEER', 'ACTIVE', 35.6028, 139.2160, '三ヶ木 道志川沿いの休耕地',         3, NOW() - INTERVAL 30 DAY, NOW() - INTERVAL 40 HOUR),
  (4, '津久井湖城山公園 クマ用箱わな', 'BOX',   'BEAR', 'ACTIVE',   35.5925, 139.2585, '津久井湖城山公園 北側登山道入口',     3, NOW() - INTERVAL 5 HOUR, NULL),
  (5, '相模湖駅北 箱わな', 'BOX',               'BOAR', 'INACTIVE', 35.6160, 139.1930, '相模湖駅北 与瀬神社裏',               3, NOW() - INTERVAL 15 DAY, NOW() - INTERVAL 1 DAY);

INSERT INTO trap_logs (trap_id, user_id, result, captured_animal, captured_count, note, checked_at) VALUES
  (1, 2, 'EMPTY',       NULL,   0, '異常なし。餌（米ぬか）の減りあり、足跡多数。',           NOW() - INTERVAL 27 HOUR),
  (1, 3, 'MAINTENANCE', NULL,   0, '扉のバネを調整し、餌を補充。',                         NOW() - INTERVAL 3 HOUR),
  (2, 2, 'EMPTY',       NULL,   0, '異常なし。',                                           NOW() - INTERVAL 1 DAY),
  (2, 2, 'CAPTURED',    'BOAR', 1, 'イノシシ（成獣オス・推定60kg）を捕獲。猟友会へ止め刺しを依頼。', NOW() - INTERVAL 50 MINUTE),
  (3, 3, 'TRIGGERED',   NULL,   0, '空はじき。ゲートのセンサー位置を調整。',               NOW() - INTERVAL 40 HOUR),
  (5, 3, 'CAPTURED',    'BOAR', 1, 'ゴミ集積所を荒らしていた個体を捕獲。止め刺し・処分完了。', TIMESTAMP(CURDATE() - INTERVAL 1 DAY, '07:30:00')),
  (5, 3, 'MAINTENANCE', NULL,   0, '捕獲完了のため一時撤去（停止）。',                     NOW() - INTERVAL 1 DAY);

ALTER TABLE users AUTO_INCREMENT = 4;
ALTER TABLE zones AUTO_INCREMENT = 4;
ALTER TABLE sightings AUTO_INCREMENT = 11;
ALTER TABLE traps AUTO_INCREMENT = 6;
