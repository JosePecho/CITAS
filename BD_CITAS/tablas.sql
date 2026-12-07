-- Esquema base compatible con instalaciones antiguas.
-- Instalacion completa: levantar-local.ps1 (base + migraciones + reglas).
SET NAMES utf8mb4;
SET SESSION sql_mode = 'STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ZERO_DATE,NO_ZERO_IN_DATE,NO_ENGINE_SUBSTITUTION';
CREATE DATABASE IF NOT EXISTS lumbre_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE lumbre_db;

-- -----------------------------------------------------
-- 1. TABLA DE USUARIOS Y AUTENTICACIÓN
-- (Login, Registro por Correo/Teléfono, Social OAuth)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tipo_registro ENUM('correo', 'telefono') NOT NULL DEFAULT 'correo',
    correo_electronico VARCHAR(255) NULL UNIQUE,
    telefono_prefijo VARCHAR(10) NULL,
    telefono_numero VARCHAR(20) NULL,
    contrasena_hash VARCHAR(255) NULL,
    proveedor_auth ENUM('directo', 'google', 'apple') NOT NULL DEFAULT 'directo',
    id_proveedor_externo VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NULL,
    UNIQUE KEY telefono_unico (telefono_prefijo, telefono_numero),
    UNIQUE KEY proveedor_unico (proveedor_auth, id_proveedor_externo),
    CONSTRAINT chk_telefono CHECK ((telefono_prefijo IS NULL AND telefono_numero IS NULL) OR (telefono_prefijo IS NOT NULL AND telefono_numero IS NOT NULL)),
    CONSTRAINT chk_contacto CHECK ((proveedor_auth = 'directo' AND ((tipo_registro = 'correo' AND correo_electronico IS NOT NULL) OR (tipo_registro = 'telefono' AND telefono_numero IS NOT NULL))) OR (proveedor_auth <> 'directo' AND id_proveedor_externo IS NOT NULL)),
    es_premium BOOLEAN NOT NULL DEFAULT FALSE, -- Flag para suscripción Lumbre+
    paso_onboarding TINYINT UNSIGNED NOT NULL DEFAULT 1 CHECK (paso_onboarding >= 1),
    cuenta_completada BOOLEAN NOT NULL DEFAULT FALSE,
    estado ENUM('activo', 'inactivo', 'suspendido') NOT NULL DEFAULT 'activo',
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 2. PERFILES Y GEOLOCALIZACIÓN
-- (Información personal, ubicación para Mapa y Descubrir)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS perfiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    apellido VARCHAR(100) NOT NULL,
    edad TINYINT UNSIGNED NOT NULL CHECK (edad BETWEEN 18 AND 120),
    identidad_genero ENUM('mujer', 'hombre', 'no_binario', 'prefiero_no_decir') NOT NULL,
    ciudad VARCHAR(100) NULL, -- Ej: "Madrid"
    vibra_biografia VARCHAR(250) NULL,
    latitud DECIMAL(10, 8) NULL CHECK (latitud BETWEEN -90 AND 90),
    longitud DECIMAL(11, 8) NULL CHECK (longitud BETWEEN -180 AND 180),
    CONSTRAINT chk_coordenadas CHECK ((latitud IS NULL AND longitud IS NULL) OR (latitud IS NOT NULL AND longitud IS NOT NULL)),
    INDEX idx_perfiles_ciudad (ciudad),
    porcentaje_completado TINYINT UNSIGNED NOT NULL DEFAULT 0 CHECK (porcentaje_completado BETWEEN 0 AND 100), -- Ej: 76%
    ultima_conexion TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 3. INTERESES DE LOS USUARIOS (N:M)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS intereses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS usuario_intereses (
    usuario_id INT NOT NULL,
    interes_id INT NOT NULL,
    PRIMARY KEY (usuario_id, interes_id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (interes_id) REFERENCES intereses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO intereses (nombre) VALUES 
('Café'), ('Cine'), ('Paseos'), ('Música'), ('Viajes'), ('Mascotas'), ('Cocina'), ('Libros'), ('Escapadas') ON DUPLICATE KEY UPDATE nombre = VALUES(nombre);

-- -----------------------------------------------------
-- 4. PREFERENCIAS DE BÚSQUEDA Y FILTROS
-- (Configuración de descubrimientos)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS preferencias_busqueda (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL UNIQUE,
    preferencia_genero ENUM('mujer', 'varon', 'ambos') NOT NULL DEFAULT 'ambos',
    edad_minima TINYINT UNSIGNED NOT NULL DEFAULT 18 CHECK (edad_minima BETWEEN 18 AND 120),
    edad_maxima TINYINT UNSIGNED NOT NULL DEFAULT 70 CHECK (edad_maxima BETWEEN edad_minima AND 120),
    radio_busqueda_km INT NOT NULL DEFAULT 10 CHECK (radio_busqueda_km > 0),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 5. FOTOS DEL PERFIL
-- (Hasta 6 imágenes)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS fotos_perfil (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    url_foto VARCHAR(512) NOT NULL,
    orden TINYINT NOT NULL CHECK (orden BETWEEN 1 AND 6),
    es_principal BOOLEAN NOT NULL DEFAULT FALSE CHECK (es_principal IN (0, 1)),
    principal_usuario_id INT GENERATED ALWAYS AS (CASE WHEN es_principal = 1 THEN usuario_id ELSE NULL END) VIRTUAL,
    UNIQUE KEY foto_orden_unico (usuario_id, orden),
    UNIQUE KEY foto_principal_unica (principal_usuario_id),
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 6. CHISPAS, LIKES Y MATCHES
-- (Manejo de "Te dieron chispa" y "Lumbre Encendida")
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS chispas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_emisor_id INT NOT NULL,
    usuario_receptor_id INT NOT NULL,
    tipo_accion ENUM('like', 'dislike', 'super_chispa') NOT NULL,
    es_match BOOLEAN NOT NULL DEFAULT FALSE,
    visto BOOLEAN NOT NULL DEFAULT FALSE,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_emisor_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_receptor_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    CONSTRAINT chk_chispa_distintos CHECK (usuario_emisor_id <> usuario_receptor_id),
    INDEX idx_chispas_receptor (usuario_receptor_id, tipo_accion, visto),
    UNIQUE KEY interaccion_unica (usuario_emisor_id, usuario_receptor_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 7. CHATS Y MENSAJES
-- (Historial de conversaciones y mensajes no leídos)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS conversaciones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_1_id INT NOT NULL,
    usuario_2_id INT NOT NULL,
    ultimo_mensaje_texto TEXT NULL,
    ultimo_mensaje_fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_1_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_2_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    pareja_menor_id INT GENERATED ALWAYS AS (LEAST(usuario_1_id, usuario_2_id)) VIRTUAL,
    pareja_mayor_id INT GENERATED ALWAYS AS (GREATEST(usuario_1_id, usuario_2_id)) VIRTUAL,
    CONSTRAINT chk_conversacion_distintos CHECK (usuario_1_id <> usuario_2_id),
    UNIQUE KEY pareja_conversacion (pareja_menor_id, pareja_mayor_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS mensajes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    conversacion_id INT NOT NULL,
    remitente_id INT NOT NULL,
    contenido TEXT NOT NULL CHECK (CHAR_LENGTH(TRIM(contenido)) > 0),
    INDEX idx_mensajes_historial (conversacion_id, enviado_en, id),
    INDEX idx_mensajes_no_leidos (conversacion_id, leido, remitente_id),
    leido BOOLEAN NOT NULL DEFAULT FALSE,
    enviado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversacion_id) REFERENCES conversaciones(id) ON DELETE CASCADE,
    FOREIGN KEY (remitente_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS reacciones_mensaje (
    mensaje_id INT NOT NULL,
    usuario_id INT NOT NULL,
    reaccion ENUM('heart','happy','angry','sad') NOT NULL,
    creado_en DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (mensaje_id, usuario_id),
    INDEX idx_reacciones_mensaje_usuario (usuario_id),
    FOREIGN KEY (mensaje_id) REFERENCES mensajes(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------
-- 8. SUSCRIPCIONES Y PLANES (Lumbre+)
-- -----------------------------------------------------
CREATE TABLE IF NOT EXISTS suscripciones_lumbre_plus (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    plan ENUM('mensual', 'trimestral', 'anual') NOT NULL,
    estado ENUM('activa', 'cancelada', 'expirada') NOT NULL DEFAULT 'activa',
    fecha_inicio TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_expiracion DATETIME NOT NULL CHECK (fecha_expiracion > fecha_inicio),
    INDEX idx_suscripciones_usuario_estado (usuario_id, estado, fecha_expiracion),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
