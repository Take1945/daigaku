-- =====================================================================
-- KemoGuard（ケモガード）データベーススキーマ定義（DDL）
-- MySQL 8.0 / utf8mb4
--   * 7テーブルの CREATE TABLE 文（サンプルデータは database/init.sql）
-- 使い方（XAMPP 等）: mysql -u root -p < docs/schema.sql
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
