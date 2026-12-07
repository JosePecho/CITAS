-- Ejecutar después de tablas.sql. Compatible con MariaDB 10.4.
USE lumbre_db;
DELIMITER //
CREATE TRIGGER IF NOT EXISTS mensajes_validar_insert
BEFORE INSERT ON mensajes FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM conversaciones WHERE id = NEW.conversacion_id
        AND NEW.remitente_id IN (usuario_1_id, usuario_2_id)) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'El remitente no pertenece a la conversacion';
    END IF;
END//
CREATE TRIGGER IF NOT EXISTS mensajes_validar_update
BEFORE UPDATE ON mensajes FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM conversaciones WHERE id = NEW.conversacion_id
        AND NEW.remitente_id IN (usuario_1_id, usuario_2_id)) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'El remitente no pertenece a la conversacion';
    END IF;
END//
CREATE TRIGGER IF NOT EXISTS conversaciones_validar_update
BEFORE UPDATE ON conversaciones FOR EACH ROW
BEGIN
    IF NEW.usuario_1_id <> OLD.usuario_1_id OR NEW.usuario_2_id <> OLD.usuario_2_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Los participantes de una conversacion son inmutables';
    END IF;
END//
DELIMITER ;
