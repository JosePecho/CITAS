USE lumbre_db;
CREATE TABLE IF NOT EXISTS firebase_chat_outbox (
    match_id INT NOT NULL PRIMARY KEY,
    revision BIGINT UNSIGNED NOT NULL DEFAULT 1,
    actualizado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_firebase_outbox_match FOREIGN KEY (match_id) REFERENCES matches(id) ON DELETE CASCADE
) ENGINE=InnoDB;
INSERT IGNORE INTO esquema_migraciones(version) VALUES ('003_firebase_chat');
