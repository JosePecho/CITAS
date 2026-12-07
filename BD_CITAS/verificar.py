"""Pruebas reales en MariaDB; crea y elimina unicamente bases temporales propias."""
from pathlib import Path
import argparse
import subprocess
import uuid

parser = argparse.ArgumentParser()
parser.add_argument('--cliente', default=r'C:\xampp2\mysql\bin\mysql.exe')
parser.add_argument('--puerto', default='3306')
parser.add_argument('--usuario', default='root')
args = parser.parse_args()
root = Path(__file__).resolve().parent

def ejecutar(sql):
    resultado = subprocess.run([args.cliente, '--no-defaults', '--default-character-set=utf8mb4',
        '-h', '127.0.0.1', '-P', args.puerto, '-u', args.usuario, '-N', '-B'],
        input=sql.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if resultado.returncode:
        raise RuntimeError(resultado.stderr.decode('utf-8', errors='replace'))
    return resultado.stdout.decode('utf-8', errors='replace').replace('\r', '')

pruebas = r"""
DELIMITER //
CREATE PROCEDURE comprobar(IN ok BOOLEAN)
BEGIN IF ok IS NULL OR NOT ok THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Asercion fallida'; END IF; END//
CREATE PROCEDURE rechazar(IN sentencia TEXT)
BEGIN
 DECLARE rechazado BOOLEAN DEFAULT FALSE;
 SET @sentencia=sentencia;
 PREPARE prueba FROM @sentencia;
 BEGIN DECLARE CONTINUE HANDLER FOR SQLEXCEPTION SET rechazado=TRUE;
 EXECUTE prueba; END;
 DEALLOCATE PREPARE prueba;
 CALL comprobar(rechazado);
END//
DELIMITER ;
START TRANSACTION;
INSERT INTO usuarios(correo_electronico) VALUES('prueba-a@example.invalid'); SET @a=LAST_INSERT_ID();
INSERT INTO usuarios(correo_electronico) VALUES('prueba-b@example.invalid'); SET @b=LAST_INSERT_ID();
INSERT INTO usuarios(correo_electronico) VALUES('prueba-c@example.invalid'); SET @c=LAST_INSERT_ID();
INSERT INTO perfiles(usuario_id,nombre,apellido,edad,identidad_genero,fecha_nacimiento)
VALUES(@a,'A','Prueba',18,'hombre',DATE_SUB(CURDATE(),INTERVAL 25 YEAR));
CALL comprobar((SELECT edad_actual=25 AND ultima_conexion IS NULL FROM perfiles_actuales WHERE usuario_id=@a));
CALL rechazar('INSERT INTO perfiles(usuario_id,nombre,apellido,edad,identidad_genero,fecha_nacimiento) VALUES(@b,"B","Prueba",18,"mujer",CURDATE())');
CALL rechazar('INSERT INTO matches(usuario_1_id,usuario_2_id) VALUES(@a,@b)');
INSERT INTO chispas(usuario_emisor_id,usuario_receptor_id,tipo_accion) VALUES(@a,@b,'like'),(@b,@a,'super_chispa');
INSERT INTO matches(usuario_1_id,usuario_2_id) VALUES(@a,@b); SET @match=LAST_INSERT_ID();
INSERT INTO conversaciones(usuario_1_id,usuario_2_id,match_id) VALUES(@a,@b,@match); SET @chat=LAST_INSERT_ID();
CALL rechazar('INSERT INTO conversaciones(usuario_1_id,usuario_2_id,match_id) VALUES(@b,@a,@match)');
CALL rechazar('INSERT INTO conversaciones(usuario_1_id,usuario_2_id) VALUES(@a,@c)');
CALL rechazar('INSERT INTO mensajes(conversacion_id,remitente_id,contenido) VALUES(@chat,@c,"intruso")');
CALL rechazar('INSERT INTO mensajes(conversacion_id,remitente_id,contenido) VALUES(@chat,@a,"   ")');
CALL rechazar('INSERT INTO mensajes(conversacion_id,remitente_id,contenido,tipo) VALUES(@chat,@a,"foto","imagen")');
INSERT INTO mensajes(conversacion_id,remitente_id,contenido) VALUES(@chat,@a,'hola'); SET @msg=LAST_INSERT_ID();
CALL comprobar((SELECT ultimo_mensaje_texto='hola' FROM conversaciones WHERE id=@chat));
UPDATE mensajes SET contenido='hola editado' WHERE id=@msg;
CALL comprobar((SELECT editado_en IS NOT NULL FROM mensajes WHERE id=@msg));
CALL comprobar((SELECT ultimo_mensaje_texto='hola editado' FROM conversaciones WHERE id=@chat));
UPDATE mensajes SET leido_en=NOW() WHERE id=@msg;
CALL comprobar((SELECT leido=1 AND entregado_en IS NOT NULL FROM mensajes WHERE id=@msg));
UPDATE mensajes SET eliminado_en=NOW() WHERE id=@msg;
CALL comprobar((SELECT ultimo_mensaje_texto IS NULL AND ultimo_mensaje_fecha IS NULL FROM conversaciones WHERE id=@chat));
CALL rechazar('UPDATE mensajes SET contenido="restaurado" WHERE id=@msg');
INSERT INTO fotos_perfil(usuario_id,url_foto,orden,es_principal) VALUES(@a,'foto-a',1,1);
CALL rechazar('INSERT INTO fotos_perfil(usuario_id,url_foto,orden,es_principal) VALUES(@a,"foto-b",2,1)');
CALL rechazar('INSERT INTO fotos_perfil(usuario_id,url_foto,orden) VALUES(@a,"foto-c",7)');
INSERT INTO identidades_auth(usuario_id,proveedor,identificador) VALUES(@a,'google','google-a'),(@a,'apple','apple-a');
CALL rechazar('INSERT INTO identidades_auth(usuario_id,proveedor,identificador) VALUES(@b,"google","google-a")');
INSERT INTO sesiones(usuario_id,token_hash,expira_en) VALUES(@a,UNHEX(SHA2('prueba',256)),DATE_ADD(NOW(),INTERVAL 1 DAY));
CALL rechazar('INSERT INTO sesiones(usuario_id,token_hash,expira_en) VALUES(@b,UNHEX(SHA2("invalida",256)),"2000-01-01")');
INSERT INTO suscripciones_lumbre_plus(usuario_id,plan,fecha_expiracion) VALUES(@a,'mensual',DATE_ADD(NOW(),INTERVAL 1 MONTH)); SET @suscripcion=LAST_INSERT_ID();
CALL comprobar((SELECT premium_vigente=1 FROM usuarios_premium WHERE id=@a));
UPDATE suscripciones_lumbre_plus SET estado='cancelada' WHERE id=@suscripcion;
CALL comprobar((SELECT premium_vigente=1 FROM usuarios_premium WHERE id=@a));
INSERT INTO pagos(usuario_id,suscripcion_id,proveedor,id_externo,clave_idempotencia,importe,moneda)
VALUES(@a,@suscripcion,'prueba','pago-1','clave-1',10,'PEN');
CALL rechazar('INSERT INTO pagos(proveedor,id_externo,clave_idempotencia,importe,moneda) VALUES("prueba","pago-1","clave-2",10,"PEN")');
INSERT INTO eventos_pago(proveedor,id_evento,tipo) VALUES('prueba','evento-1','pago.aprobado');
CALL rechazar('INSERT INTO eventos_pago(proveedor,id_evento,tipo) VALUES("prueba","evento-1","pago.aprobado")');
INSERT INTO bloqueos(bloqueador_id,bloqueado_id) VALUES(@a,@b);
CALL comprobar((SELECT estado='bloqueado' FROM matches WHERE id=@match));
CALL rechazar('INSERT INTO mensajes(conversacion_id,remitente_id,contenido) VALUES(@chat,@a,"bloqueado")');
CALL rechazar('UPDATE matches SET estado="activo" WHERE id=@match');
DELETE FROM bloqueos WHERE bloqueador_id=@a;
UPDATE matches SET estado='activo' WHERE id=@match;
UPDATE chispas SET tipo_accion='dislike' WHERE usuario_emisor_id=@a AND usuario_receptor_id=@b;
CALL comprobar((SELECT estado='deshecho' FROM matches WHERE id=@match));
INSERT INTO reportes(denunciante_id,denunciado_id,mensaje_id,motivo) VALUES(@a,@b,@msg,'prueba'); SET @reporte=LAST_INSERT_ID();
UPDATE usuarios SET eliminado_en=NOW() WHERE id=@a;
CALL comprobar((SELECT revocada_en IS NOT NULL FROM sesiones WHERE usuario_id=@a));
CALL comprobar((SELECT premium_vigente=0 FROM usuarios_premium WHERE id=@a));
DELETE FROM usuarios WHERE id=@a;
CALL comprobar((SELECT COUNT(*)=0 FROM conversaciones WHERE id=@chat));
CALL comprobar((SELECT denunciante_id IS NULL AND mensaje_id IS NULL FROM reportes WHERE id=@reporte));
CALL comprobar((SELECT usuario_id IS NULL AND suscripcion_id IS NULL FROM pagos WHERE id_externo='pago-1'));
ROLLBACK;
SELECT 'Pruebas de integridad y flujos: OK';
"""

for escenario in ('nueva', 'existente'):
    database = 'lumbre_verificacion_' + uuid.uuid4().hex
    def archivo(nombre):
        return (root / nombre).read_text(encoding='utf-8-sig').replace('lumbre_db', database)
    try:
        ejecutar(archivo('tablas.sql') + '\n' + archivo('integridad.sql'))
        if escenario == 'existente':
            ejecutar(f"USE {database}; INSERT INTO usuarios(correo_electronico) VALUES('legado@example.invalid');"
                "INSERT INTO perfiles(usuario_id,nombre,apellido,edad,identidad_genero) VALUES(1,'Legado','Prueba',30,'hombre');"
                "INSERT INTO preferencias_busqueda(usuario_id,preferencia_genero) VALUES(1,'varon');")
        ejecutar(archivo('migraciones/002_funcionalidad.sql') + '\n' + archivo('reglas.sql'))
        # Reinstalar las reglas debe ser seguro.
        ejecutar(archivo('reglas.sql'))
        if escenario == 'existente':
            salida = ejecutar(f"USE {database}; SELECT edad,fecha_nacimiento IS NULL FROM perfiles WHERE usuario_id=1;"
                "SELECT preferencia_genero FROM preferencias_busqueda WHERE usuario_id=1;")
            assert salida.strip() == '30\t1\nhombre', salida
        print(escenario + ': ' + ejecutar(f'USE {database};\n' + pruebas).strip())
    finally:
        # El nombre proviene exclusivamente del UUID generado en esta ejecucion.
        ejecutar(f'DROP DATABASE IF EXISTS `{database}`;')
