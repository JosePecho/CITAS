-- MariaDB 10.4. Migracion aditiva: conserva columnas antiguas para compatibilidad.
USE lumbre_db;
SET NAMES utf8mb4;
SET SESSION sql_mode = 'STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ZERO_DATE,NO_ZERO_IN_DATE,NO_ENGINE_SUBSTITUTION';
CREATE TABLE IF NOT EXISTS esquema_migraciones (
 version VARCHAR(80) PRIMARY KEY, aplicada_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
ALTER TABLE usuarios
 ADD COLUMN IF NOT EXISTS correo_verificado_en DATETIME NULL,
 ADD COLUMN IF NOT EXISTS telefono_verificado_en DATETIME NULL,
 ADD COLUMN IF NOT EXISTS eliminado_en DATETIME NULL;
ALTER TABLE perfiles
 ADD COLUMN IF NOT EXISTS fecha_nacimiento DATE NULL,
 MODIFY edad TINYINT UNSIGNED NOT NULL DEFAULT 18 CHECK (edad BETWEEN 18 AND 120),
 MODIFY ultima_conexion TIMESTAMP NULL DEFAULT NULL;
-- No se inventa una fecha de nacimiento a partir de una edad aproximada.
ALTER TABLE preferencias_busqueda MODIFY preferencia_genero
 ENUM('mujer','varon','ambos','hombre','no_binario','todos') NOT NULL DEFAULT 'todos';
UPDATE preferencias_busqueda SET preferencia_genero='hombre' WHERE preferencia_genero='varon';
ALTER TABLE preferencias_busqueda MODIFY preferencia_genero
 ENUM('mujer','hombre','no_binario','ambos','todos') NOT NULL DEFAULT 'todos';
ALTER TABLE fotos_perfil
 ADD COLUMN IF NOT EXISTS clave_archivo VARCHAR(512) NULL,
 ADD COLUMN IF NOT EXISTS estado_moderacion ENUM('pendiente','aprobada','rechazada') NOT NULL DEFAULT 'pendiente',
 ADD COLUMN IF NOT EXISTS moderada_en DATETIME NULL,
 ADD COLUMN IF NOT EXISTS motivo_rechazo VARCHAR(255) NULL;
CREATE TABLE IF NOT EXISTS identidades_auth (
 id INT AUTO_INCREMENT PRIMARY KEY, usuario_id INT NOT NULL,
 proveedor ENUM('directo','google','apple') NOT NULL,
 identificador VARCHAR(255) COLLATE utf8mb4_bin NOT NULL,
 contrasena_hash VARCHAR(255) NULL,
 creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY identidad_unica(proveedor,identificador),
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
INSERT INTO identidades_auth(usuario_id,proveedor,identificador,contrasena_hash)
 SELECT id,proveedor_auth,CASE WHEN proveedor_auth='directo' THEN CONCAT('usuario:',id)
 ELSE id_proveedor_externo END,contrasena_hash FROM usuarios
 ON DUPLICATE KEY UPDATE id=identidades_auth.id;
CREATE TABLE IF NOT EXISTS sesiones (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, usuario_id INT NOT NULL,
 token_hash BINARY(32) NOT NULL UNIQUE,
 creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 expira_en DATETIME NOT NULL, revocada_en DATETIME NULL,
 INDEX(usuario_id,expira_en), CHECK(expira_en>creado_en),
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS tokens_cuenta (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, usuario_id INT NOT NULL,
 finalidad ENUM('verificar_correo','verificar_telefono','recuperar_contrasena') NOT NULL,
 destino VARCHAR(255) NOT NULL, token_hash BINARY(32) NOT NULL UNIQUE,
 creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 expira_en DATETIME NOT NULL, usado_en DATETIME NULL,
 INDEX(usuario_id,finalidad,expira_en), CHECK(expira_en>creado_en),
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS matches (
 id INT AUTO_INCREMENT PRIMARY KEY,
 usuario_1_id INT NOT NULL, usuario_2_id INT NOT NULL,
 estado ENUM('activo','deshecho','bloqueado') NOT NULL DEFAULT 'activo',
 creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, cerrado_en DATETIME NULL,
 CHECK(usuario_1_id<usuario_2_id), UNIQUE KEY pareja(usuario_1_id,usuario_2_id),
 FOREIGN KEY(usuario_1_id) REFERENCES usuarios(id) ON DELETE CASCADE,
 FOREIGN KEY(usuario_2_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB;
-- Solo se migran matches demostrados por dos acciones positivas.
INSERT INTO matches(usuario_1_id,usuario_2_id)
 SELECT a.usuario_emisor_id,a.usuario_receptor_id FROM chispas a JOIN chispas b
 ON b.usuario_emisor_id=a.usuario_receptor_id AND b.usuario_receptor_id=a.usuario_emisor_id
 WHERE a.usuario_emisor_id<a.usuario_receptor_id
 AND a.tipo_accion IN ('like','super_chispa') AND b.tipo_accion IN ('like','super_chispa')
 ON DUPLICATE KEY UPDATE id=matches.id;
ALTER TABLE conversaciones
 ADD COLUMN IF NOT EXISTS match_id INT NULL,
 MODIFY ultimo_mensaje_fecha TIMESTAMP NULL DEFAULT NULL;
UPDATE conversaciones c JOIN matches m ON m.usuario_1_id=c.pareja_menor_id AND m.usuario_2_id=c.pareja_mayor_id
 SET c.match_id=m.id WHERE c.match_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS conversacion_match ON conversaciones(match_id);
ALTER TABLE conversaciones ADD FOREIGN KEY IF NOT EXISTS fk_conversacion_match(match_id) REFERENCES matches(id) ON DELETE CASCADE;
ALTER TABLE mensajes
 ADD COLUMN IF NOT EXISTS tipo ENUM('texto','imagen','archivo') NOT NULL DEFAULT 'texto',
 ADD COLUMN IF NOT EXISTS clave_adjunto VARCHAR(512) NULL,
 ADD COLUMN IF NOT EXISTS editado_en DATETIME NULL,
 ADD COLUMN IF NOT EXISTS eliminado_en DATETIME NULL,
 ADD COLUMN IF NOT EXISTS entregado_en DATETIME NULL,
 ADD COLUMN IF NOT EXISTS leido_en DATETIME NULL;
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
CREATE TABLE IF NOT EXISTS bloqueos (
 bloqueador_id INT NOT NULL, bloqueado_id INT NOT NULL,
 creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(bloqueador_id,bloqueado_id), CHECK(bloqueador_id<>bloqueado_id),
 FOREIGN KEY(bloqueador_id) REFERENCES usuarios(id) ON DELETE CASCADE,
 FOREIGN KEY(bloqueado_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS reportes (
 id BIGINT AUTO_INCREMENT PRIMARY KEY,
 denunciante_id INT NULL, denunciado_id INT NULL, mensaje_id INT NULL,
 motivo VARCHAR(100) NOT NULL CHECK(CHAR_LENGTH(TRIM(motivo))>0), detalle TEXT NULL,
 estado ENUM('pendiente','en_revision','resuelto','descartado') NOT NULL DEFAULT 'pendiente',
 resolucion TEXT NULL, creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, resuelto_en DATETIME NULL,
 CHECK(denunciante_id<>denunciado_id), INDEX(estado,creado_en),
 FOREIGN KEY(denunciante_id) REFERENCES usuarios(id) ON DELETE SET NULL,
 FOREIGN KEY(denunciado_id) REFERENCES usuarios(id) ON DELETE SET NULL,
 FOREIGN KEY(mensaje_id) REFERENCES mensajes(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
ALTER TABLE suscripciones_lumbre_plus
 ADD COLUMN IF NOT EXISTS proveedor_pago VARCHAR(50) NULL,
 ADD COLUMN IF NOT EXISTS id_externo VARCHAR(191) COLLATE utf8mb4_bin NULL,
 ADD COLUMN IF NOT EXISTS cancelada_en DATETIME NULL,
 ADD COLUMN IF NOT EXISTS renovar_automaticamente BOOLEAN NOT NULL DEFAULT FALSE;
CREATE UNIQUE INDEX IF NOT EXISTS suscripcion_externa ON suscripciones_lumbre_plus(proveedor_pago,id_externo);
CREATE TABLE IF NOT EXISTS pagos (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, usuario_id INT NULL, suscripcion_id INT NULL,
 proveedor VARCHAR(50) NOT NULL, id_externo VARCHAR(191) COLLATE utf8mb4_bin NOT NULL,
 clave_idempotencia VARCHAR(191) COLLATE utf8mb4_bin NOT NULL UNIQUE,
 importe DECIMAL(12,2) NOT NULL CHECK(importe>=0), moneda CHAR(3) NOT NULL,
 estado ENUM('pendiente','aprobado','fallido','reembolsado') NOT NULL DEFAULT 'pendiente',
 creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY pago_externo(proveedor,id_externo),
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL,
 FOREIGN KEY(suscripcion_id) REFERENCES suscripciones_lumbre_plus(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS eventos_pago (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, proveedor VARCHAR(50) NOT NULL,
 id_evento VARCHAR(191) COLLATE utf8mb4_bin NOT NULL, tipo VARCHAR(100) NOT NULL,
 recibido_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, procesado_en DATETIME NULL,
 estado ENUM('pendiente','procesado','error') NOT NULL DEFAULT 'pendiente', error TEXT NULL,
 UNIQUE KEY evento_unico(proveedor,id_evento)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE OR REPLACE VIEW perfiles_actuales AS
 SELECT p.*,TIMESTAMPDIFF(YEAR,p.fecha_nacimiento,CURDATE()) AS edad_actual FROM perfiles p;
CREATE OR REPLACE VIEW usuarios_premium AS
 SELECT u.id,EXISTS(SELECT 1 FROM suscripciones_lumbre_plus s WHERE s.usuario_id=u.id
 AND s.estado IN ('activa','cancelada') AND s.fecha_inicio<=NOW() AND s.fecha_expiracion>NOW())
 AND u.eliminado_en IS NULL AS premium_vigente FROM usuarios u;
CREATE OR REPLACE VIEW chispas_actuales AS
 SELECT c.id,c.usuario_emisor_id,c.usuario_receptor_id,c.tipo_accion,c.visto,c.creado_en,
 EXISTS(SELECT 1 FROM matches m WHERE m.usuario_1_id=LEAST(c.usuario_emisor_id,c.usuario_receptor_id)
 AND m.usuario_2_id=GREATEST(c.usuario_emisor_id,c.usuario_receptor_id) AND m.estado='activo') AS match_vigente
 FROM chispas c;
UPDATE conversaciones c SET
 ultimo_mensaje_texto=(SELECT contenido FROM mensajes WHERE conversacion_id=c.id AND eliminado_en IS NULL ORDER BY enviado_en DESC,id DESC LIMIT 1),
 ultimo_mensaje_fecha=(SELECT enviado_en FROM mensajes WHERE conversacion_id=c.id AND eliminado_en IS NULL ORDER BY enviado_en DESC,id DESC LIMIT 1);
INSERT IGNORE INTO esquema_migraciones(version) VALUES('002_funcionalidad');
