USE lumbre_db;
CREATE TABLE IF NOT EXISTS reacciones_mensaje (
 mensaje_id INT NOT NULL,
 usuario_id INT NOT NULL,
 reaccion ENUM('heart','happy','angry','sad') NOT NULL,
 creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 PRIMARY KEY(mensaje_id, usuario_id),
 INDEX idx_reacciones_mensaje_usuario(usuario_id),
 FOREIGN KEY(mensaje_id) REFERENCES mensajes(id) ON DELETE CASCADE,
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
ALTER TABLE reacciones_mensaje MODIFY reaccion ENUM('heart','happy','angry','sad') NOT NULL;
INSERT IGNORE INTO esquema_migraciones(version) VALUES ('004_reacciones_mensajes');
