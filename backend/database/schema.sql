CREATE DATABASE IF NOT EXISTS phishing_detector
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE phishing_detector;

CREATE TABLE IF NOT EXISTS detections (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  url VARCHAR(2048) NOT NULL,
  classification ENUM('Safe', 'Suspicious', 'Phishing') NOT NULL,
  risk_score TINYINT UNSIGNED NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  INDEX idx_detections_created_at (created_at),
  INDEX idx_detections_classification (classification)
);
