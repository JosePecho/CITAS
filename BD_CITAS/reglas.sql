USE lumbre_db;
DELIMITER //
CREATE OR REPLACE PROCEDURE validar_chat(IN p_conversacion INT, IN p_remitente INT)
BEGIN
 IF NOT EXISTS(SELECT 1 FROM conversaciones c JOIN matches m ON m.id=c.match_id
 JOIN usuarios u1 ON u1.id=c.usuario_1_id JOIN usuarios u2 ON u2.id=c.usuario_2_id
 WHERE c.id=p_conversacion AND p_remitente IN(c.usuario_1_id,c.usuario_2_id)
 AND m.estado='activo' AND u1.estado='activo' AND u2.estado='activo'
 AND u1.eliminado_en IS NULL AND u2.eliminado_en IS NULL
 AND NOT EXISTS(SELECT 1 FROM bloqueos b WHERE
 (b.bloqueador_id=c.usuario_1_id AND b.bloqueado_id=c.usuario_2_id) OR
 (b.bloqueador_id=c.usuario_2_id AND b.bloqueado_id=c.usuario_1_id))) THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Chat cerrado, bloqueado o remitente no autorizado';
 END IF;
END//
CREATE OR REPLACE TRIGGER perfiles_nacimiento_insert BEFORE INSERT ON perfiles FOR EACH ROW
BEGIN
 IF NEW.fecha_nacimiento IS NULL OR TIMESTAMPDIFF(YEAR,NEW.fecha_nacimiento,CURDATE()) NOT BETWEEN 18 AND 120 THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Fecha de nacimiento obligatoria: edad entre 18 y 120';
 END IF;
 SET NEW.edad=TIMESTAMPDIFF(YEAR,NEW.fecha_nacimiento,CURDATE());
END//
CREATE OR REPLACE TRIGGER perfiles_nacimiento_update BEFORE UPDATE ON perfiles FOR EACH ROW
BEGIN
 IF NEW.fecha_nacimiento IS NOT NULL THEN
 IF TIMESTAMPDIFF(YEAR,NEW.fecha_nacimiento,CURDATE()) NOT BETWEEN 18 AND 120 THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Edad fuera de rango';
 END IF;
 SET NEW.edad=TIMESTAMPDIFF(YEAR,NEW.fecha_nacimiento,CURDATE());
 ELSEIF OLD.fecha_nacimiento IS NOT NULL THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='No se puede borrar la fecha de nacimiento';
 END IF;
END//
CREATE OR REPLACE PROCEDURE validar_match(IN p_u1 INT, IN p_u2 INT)
BEGIN
 IF NOT EXISTS(SELECT 1 FROM chispas a JOIN chispas b
 ON b.usuario_emisor_id=a.usuario_receptor_id AND b.usuario_receptor_id=a.usuario_emisor_id
 JOIN usuarios u1 ON u1.id=a.usuario_emisor_id JOIN usuarios u2 ON u2.id=a.usuario_receptor_id
 WHERE a.usuario_emisor_id=p_u1 AND a.usuario_receptor_id=p_u2
 AND a.tipo_accion IN('like','super_chispa') AND b.tipo_accion IN('like','super_chispa')
 AND u1.estado='activo' AND u2.estado='activo' AND u1.eliminado_en IS NULL AND u2.eliminado_en IS NULL)
 OR EXISTS(SELECT 1 FROM bloqueos WHERE
 (bloqueador_id=p_u1 AND bloqueado_id=p_u2) OR (bloqueador_id=p_u2 AND bloqueado_id=p_u1)) THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Match requiere likes mutuos y cuentas activas sin bloqueo';
 END IF;
END//
CREATE OR REPLACE TRIGGER matches_insert BEFORE INSERT ON matches FOR EACH ROW
BEGIN
 IF NEW.estado='activo' THEN CALL validar_match(NEW.usuario_1_id,NEW.usuario_2_id); END IF;
END//
CREATE OR REPLACE TRIGGER matches_update BEFORE UPDATE ON matches FOR EACH ROW
BEGIN
 IF NEW.usuario_1_id<>OLD.usuario_1_id OR NEW.usuario_2_id<>OLD.usuario_2_id THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Participantes del match inmutables'; END IF;
 IF NEW.estado='activo' AND OLD.estado<>'activo' THEN
 CALL validar_match(NEW.usuario_1_id,NEW.usuario_2_id); SET NEW.cerrado_en=NULL;
 ELSEIF NEW.estado<>'activo' AND OLD.estado='activo' THEN SET NEW.cerrado_en=NOW(); END IF;
END//
CREATE OR REPLACE PROCEDURE validar_conversacion(IN p_match INT,IN p_u1 INT,IN p_u2 INT)
BEGIN
 IF p_match IS NULL OR NOT EXISTS(SELECT 1 FROM matches WHERE id=p_match
 AND usuario_1_id=LEAST(p_u1,p_u2) AND usuario_2_id=GREATEST(p_u1,p_u2) AND estado='activo') THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Conversacion requiere el match activo de su pareja'; END IF;
 CALL validar_match(LEAST(p_u1,p_u2),GREATEST(p_u1,p_u2));
END//
CREATE OR REPLACE TRIGGER conversaciones_insert BEFORE INSERT ON conversaciones FOR EACH ROW
BEGIN CALL validar_conversacion(NEW.match_id,NEW.usuario_1_id,NEW.usuario_2_id); END//
CREATE OR REPLACE TRIGGER conversaciones_match_update BEFORE UPDATE ON conversaciones FOR EACH ROW
BEGIN
 IF NOT(NEW.match_id<=>OLD.match_id) THEN
 IF OLD.match_id IS NOT NULL THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Match de conversacion inmutable'; END IF;
 CALL validar_conversacion(NEW.match_id,NEW.usuario_1_id,NEW.usuario_2_id);
 END IF;
END//
CREATE OR REPLACE TRIGGER mensajes_chat_insert BEFORE INSERT ON mensajes FOR EACH ROW
BEGIN
 CALL validar_chat(NEW.conversacion_id,NEW.remitente_id);
 IF NEW.tipo<>'texto' AND (NEW.clave_adjunto IS NULL OR CHAR_LENGTH(TRIM(NEW.clave_adjunto))=0) THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Adjunto requiere clave de almacenamiento'; END IF;
 IF NEW.tipo='texto' AND NEW.clave_adjunto IS NOT NULL THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Mensaje de texto no admite adjunto'; END IF;
END//
CREATE OR REPLACE TRIGGER mensajes_chat_update BEFORE UPDATE ON mensajes FOR EACH ROW
BEGIN
 IF NEW.conversacion_id<>OLD.conversacion_id OR NEW.remitente_id<>OLD.remitente_id OR NEW.enviado_en<>OLD.enviado_en THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Autor, conversacion y fecha de envio inmutables'; END IF;
 IF NOT(NEW.contenido<=>OLD.contenido) OR NEW.tipo<>OLD.tipo OR NOT(NEW.clave_adjunto<=>OLD.clave_adjunto) THEN
 CALL validar_chat(NEW.conversacion_id,NEW.remitente_id);
 IF OLD.eliminado_en IS NOT NULL THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Mensaje eliminado no editable'; END IF;
 SET NEW.editado_en=NOW();
 END IF;
 IF OLD.eliminado_en IS NOT NULL AND NEW.eliminado_en IS NULL THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Mensaje eliminado no restaurable'; END IF;
 IF NEW.tipo<>'texto' AND (NEW.clave_adjunto IS NULL OR CHAR_LENGTH(TRIM(NEW.clave_adjunto))=0) THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Adjunto requiere clave de almacenamiento'; END IF;
 IF NEW.tipo='texto' AND NEW.clave_adjunto IS NOT NULL THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Mensaje de texto no admite adjunto'; END IF;
 IF NEW.leido_en IS NOT NULL THEN
 SET NEW.leido=1;
 IF NEW.entregado_en IS NULL THEN SET NEW.entregado_en=NEW.leido_en; END IF;
 END IF;
 IF (NEW.entregado_en IS NOT NULL AND NEW.entregado_en<NEW.enviado_en)
 OR (NEW.leido_en IS NOT NULL AND NEW.leido_en<NEW.entregado_en) THEN
 SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Fechas de entrega y lectura fuera de orden'; END IF;
END//
CREATE OR REPLACE PROCEDURE refrescar_ultimo_mensaje(IN p_id INT)
BEGIN
 UPDATE conversaciones SET
 ultimo_mensaje_texto=(SELECT contenido FROM mensajes WHERE conversacion_id=p_id AND eliminado_en IS NULL ORDER BY enviado_en DESC,id DESC LIMIT 1),
 ultimo_mensaje_fecha=(SELECT enviado_en FROM mensajes WHERE conversacion_id=p_id AND eliminado_en IS NULL ORDER BY enviado_en DESC,id DESC LIMIT 1)
 WHERE id=p_id;
END//
CREATE OR REPLACE TRIGGER mensajes_ultimo_insert AFTER INSERT ON mensajes FOR EACH ROW
BEGIN CALL refrescar_ultimo_mensaje(NEW.conversacion_id); END//
CREATE OR REPLACE TRIGGER mensajes_ultimo_update AFTER UPDATE ON mensajes FOR EACH ROW
BEGIN CALL refrescar_ultimo_mensaje(NEW.conversacion_id); END//
CREATE OR REPLACE TRIGGER mensajes_ultimo_delete AFTER DELETE ON mensajes FOR EACH ROW
BEGIN CALL refrescar_ultimo_mensaje(OLD.conversacion_id); END//
CREATE OR REPLACE TRIGGER bloqueos_cerrar AFTER INSERT ON bloqueos FOR EACH ROW
BEGIN
 UPDATE matches SET estado='bloqueado',cerrado_en=NOW()
 WHERE usuario_1_id=LEAST(NEW.bloqueador_id,NEW.bloqueado_id) AND usuario_2_id=GREATEST(NEW.bloqueador_id,NEW.bloqueado_id);
END//
CREATE OR REPLACE TRIGGER chispas_cerrar_update AFTER UPDATE ON chispas FOR EACH ROW
BEGIN
 IF NEW.tipo_accion='dislike' THEN UPDATE matches SET estado='deshecho',cerrado_en=NOW()
 WHERE usuario_1_id=LEAST(NEW.usuario_emisor_id,NEW.usuario_receptor_id)
 AND usuario_2_id=GREATEST(NEW.usuario_emisor_id,NEW.usuario_receptor_id) AND estado='activo'; END IF;
END//
CREATE OR REPLACE TRIGGER chispas_cerrar_delete AFTER DELETE ON chispas FOR EACH ROW
BEGIN
 UPDATE matches SET estado='deshecho',cerrado_en=NOW()
 WHERE usuario_1_id=LEAST(OLD.usuario_emisor_id,OLD.usuario_receptor_id)
 AND usuario_2_id=GREATEST(OLD.usuario_emisor_id,OLD.usuario_receptor_id) AND estado='activo';
END//
CREATE OR REPLACE TRIGGER usuarios_eliminar AFTER UPDATE ON usuarios FOR EACH ROW
BEGIN
 IF OLD.eliminado_en IS NULL AND NEW.eliminado_en IS NOT NULL THEN
 UPDATE sesiones SET revocada_en=NOW() WHERE usuario_id=NEW.id AND revocada_en IS NULL;
 UPDATE tokens_cuenta SET usado_en=NOW() WHERE usuario_id=NEW.id AND usado_en IS NULL;
 UPDATE matches SET estado='deshecho',cerrado_en=NOW() WHERE (usuario_1_id=NEW.id OR usuario_2_id=NEW.id) AND estado='activo';
 END IF;
END//
DELIMITER ;
