from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
import os

import pymysql
from pymysql.cursors import DictCursor
from lumbre.infrastructure.dating_mariadb import DatingMariaMixin

from lumbre.domain.models import Account, Conflict, InvalidInput, Profile, Unauthorized


@dataclass(frozen=True)
class DatabaseConfig:
    host: str = "127.0.0.1"
    port: int = 3306
    database: str = "lumbre_db"
    user: str = "lumbre_app"
    password: str = field(default="", repr=False)

    @classmethod
    def from_environment(cls):
        return cls(
            host=os.getenv("LUMBRE_DB_HOST", "127.0.0.1"),
            port=int(os.getenv("LUMBRE_DB_PORT", "3306")),
            database=os.getenv("LUMBRE_DB_NAME", "lumbre_db"),
            user=os.getenv("LUMBRE_DB_USER", "lumbre_app"),
            password=os.getenv("LUMBRE_DB_PASSWORD", ""),
        )


class MariaRepository(DatingMariaMixin):
    def __init__(self, config: DatabaseConfig, firebase_enabled: bool = False):
        self.config = config
        self.firebase_enabled = firebase_enabled
        self.before_chat_block = None

    @contextmanager
    def transaction(self):
        connection = pymysql.connect(
            host=self.config.host, port=self.config.port, database=self.config.database,
            user=self.config.user, password=self.config.password, charset="utf8mb4",
            cursorclass=DictCursor, autocommit=False, connect_timeout=5,
            read_timeout=10, write_timeout=10,
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute("SET SESSION time_zone = '+00:00'")
                cursor.execute("SET SESSION sql_mode = 'STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ZERO_DATE,NO_ZERO_IN_DATE,NO_ENGINE_SUBSTITUTION'")
                yield cursor
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def create_account(self, email: str, password_hash: str) -> Account:
        try:
            with self.transaction() as cursor:
                cursor.execute("INSERT INTO usuarios(correo_electronico) VALUES(%s)", (email,))
                user_id = cursor.lastrowid
                cursor.execute(
                    "INSERT INTO identidades_auth(usuario_id,proveedor,identificador,contrasena_hash) VALUES(%s,'directo',%s,%s)",
                    (user_id, f"usuario:{user_id}", password_hash),
                )
                cursor.execute("INSERT INTO preferencias_busqueda(usuario_id) VALUES(%s)", (user_id,))
            return Account(user_id, email, password_hash)
        except pymysql.err.IntegrityError as exc:
            if exc.args[0] == 1062:
                raise Conflict("El correo ya está registrado") from exc
            raise

    def find_account(self, email: str) -> Account | None:
        with self.transaction() as cursor:
            cursor.execute(
                "SELECT u.id,u.correo_electronico,a.contrasena_hash FROM usuarios u "
                "JOIN identidades_auth a ON a.usuario_id=u.id AND a.proveedor='directo' "
                "WHERE u.correo_electronico=%s AND u.estado='activo' AND u.eliminado_en IS NULL "
                "AND a.contrasena_hash IS NOT NULL LIMIT 1", (email,),
            )
            row = cursor.fetchone()
        return Account(row["id"], row["correo_electronico"], row["contrasena_hash"]) if row else None

    def save_session(self, user_id: int, digest: bytes, expires_at: datetime) -> None:
        with self.transaction() as cursor:
            cursor.execute("SELECT id FROM usuarios WHERE id=%s AND estado='activo' AND eliminado_en IS NULL FOR UPDATE", (user_id,))
            if not cursor.fetchone():
                raise Unauthorized("Cuenta no disponible")
            cursor.execute("INSERT INTO sesiones(usuario_id,token_hash,expira_en) VALUES(%s,%s,%s)",
                           (user_id, digest, expires_at.replace(tzinfo=None)))
            cursor.execute("UPDATE perfiles SET ultima_conexion=UTC_TIMESTAMP() WHERE usuario_id=%s", (user_id,))

    def google_account(self, uid: str, email: str) -> int:
        identity = 'firebase:' + uid
        try:
            with self.transaction() as cursor:
                cursor.execute("SELECT u.id,u.estado,u.eliminado_en FROM identidades_auth a JOIN usuarios u ON u.id=a.usuario_id WHERE a.proveedor='google' AND a.identificador=%s FOR UPDATE", (identity,))
                existing = cursor.fetchone()
                if existing:
                    if existing['estado'] != 'activo' or existing['eliminado_en'] is not None:
                        raise Unauthorized('Esta cuenta ya no está disponible.')
                    return existing['id']
                cursor.execute('SELECT id,estado,eliminado_en FROM usuarios WHERE correo_electronico=%s FOR UPDATE', (email,))
                owner = cursor.fetchone()
                if owner:
                    if owner['estado'] != 'activo' or owner['eliminado_en'] is not None:
                        raise Unauthorized('Esta cuenta ya no está disponible.')
                    user_id = owner['id']
                    cursor.execute("SELECT id FROM identidades_auth WHERE usuario_id=%s AND proveedor='google'", (user_id,))
                    if cursor.fetchone():
                        raise Conflict('Este perfil ya está vinculado a otra identidad de Google.')
                    cursor.execute('UPDATE usuarios SET correo_verificado_en=COALESCE(correo_verificado_en,UTC_TIMESTAMP()) WHERE id=%s', (user_id,))
                else:
                    cursor.execute('INSERT INTO usuarios(correo_electronico,correo_verificado_en) VALUES(%s,UTC_TIMESTAMP())', (email,))
                    user_id = cursor.lastrowid
                    cursor.execute('INSERT INTO preferencias_busqueda(usuario_id) VALUES(%s)', (user_id,))
                cursor.execute("INSERT INTO identidades_auth(usuario_id,proveedor,identificador) VALUES(%s,'google',%s)", (user_id, identity))
                return user_id
        except pymysql.err.IntegrityError as exc:
            if exc.args[0] == 1062:
                raise Conflict('La cuenta cambió mientras iniciabas sesión. Inténtalo nuevamente.') from exc
            raise

    def session_user(self, digest: bytes) -> int | None:
        with self.transaction() as cursor:
            cursor.execute(
                "SELECT u.id FROM sesiones s JOIN usuarios u ON u.id=s.usuario_id "
                "WHERE s.token_hash=%s AND s.revocada_en IS NULL AND s.expira_en>UTC_TIMESTAMP() "
                "AND u.estado='activo' AND u.eliminado_en IS NULL", (digest,),
            )
            row = cursor.fetchone()
        return row["id"] if row else None

    def revoke_session(self, digest: bytes) -> None:
        with self.transaction() as cursor:
            cursor.execute("UPDATE sesiones SET revocada_en=UTC_TIMESTAMP() WHERE token_hash=%s AND revocada_en IS NULL", (digest,))

    def delete_account(self, user_id: int) -> None:
        with self.transaction() as cursor:
            cursor.execute("SELECT id FROM usuarios WHERE id=%s AND estado='activo' AND eliminado_en IS NULL FOR UPDATE", (user_id,))
            if not cursor.fetchone():
                raise Unauthorized('Cuenta no disponible')
            cursor.execute('SELECT id FROM matches WHERE usuario_1_id=%s OR usuario_2_id=%s ORDER BY id FOR UPDATE', (user_id, user_id))
            connections = [row['id'] for row in cursor.fetchall()]
            for match_id in connections:
                if self.before_chat_block is not None:
                    self.before_chat_block(match_id)
                self._queue_firebase(cursor, match_id)
            cursor.execute("UPDATE usuarios SET estado='inactivo',eliminado_en=UTC_TIMESTAMP() WHERE id=%s", (user_id,))

    def save_profile(self, user_id: int, profile: Profile) -> None:
        with self.transaction() as cursor:
            cursor.execute("SELECT id FROM usuarios WHERE id=%s AND estado='activo' AND eliminado_en IS NULL FOR UPDATE", (user_id,))
            if not cursor.fetchone():
                raise Unauthorized("Cuenta no disponible")
            if profile.interest_ids:
                placeholders = ",".join(["%s"] * len(profile.interest_ids))
                cursor.execute(f"SELECT id FROM intereses WHERE id IN ({placeholders})", profile.interest_ids)
                if len(cursor.fetchall()) != len(profile.interest_ids):
                    raise InvalidInput("Uno o más intereses no existen")
            cursor.execute(
                "INSERT INTO perfiles(usuario_id,nombre,apellido,fecha_nacimiento,identidad_genero,ciudad,vibra_biografia) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE "
                "nombre=VALUES(nombre),apellido=VALUES(apellido),fecha_nacimiento=VALUES(fecha_nacimiento),"
                "identidad_genero=VALUES(identidad_genero),ciudad=VALUES(ciudad),vibra_biografia=VALUES(vibra_biografia)",
                (user_id, profile.name.strip(), profile.surname.strip(), profile.birth_date,
                 profile.gender, profile.city, profile.biography),
            )
            cursor.execute("DELETE FROM usuario_intereses WHERE usuario_id=%s", (user_id,))
            for interest_id in profile.interest_ids:
                cursor.execute("INSERT INTO usuario_intereses(usuario_id,interes_id) VALUES(%s,%s)", (user_id, interest_id))
            cursor.execute(
                "INSERT INTO preferencias_busqueda(usuario_id,preferencia_genero,edad_minima,edad_maxima) VALUES(%s,%s,%s,%s) "
                "ON DUPLICATE KEY UPDATE preferencia_genero=VALUES(preferencia_genero),edad_minima=VALUES(edad_minima),edad_maxima=VALUES(edad_maxima)",
                (user_id, profile.preference, profile.minimum_age, profile.maximum_age),
            )
            cursor.execute("UPDATE usuarios SET cuenta_completada=%s,paso_onboarding=%s WHERE id=%s",
                           (profile.completed, 6 if profile.completed else 2, user_id))
            cursor.execute(
                "UPDATE perfiles SET porcentaje_completado=ROUND((3+%s+%s+"
                "EXISTS(SELECT 1 FROM fotos_perfil f WHERE f.usuario_id=%s AND f.estado_moderacion='aprobada'))*100/6) WHERE usuario_id=%s",
                (bool(profile.biography and profile.biography.strip()), len(profile.interest_ids)>=2, user_id, user_id),
            )

    def get_profile(self, user_id: int) -> dict | None:
        with self.transaction() as cursor:
            cursor.execute(
                "SELECT p.usuario_id,p.nombre,p.apellido,p.fecha_nacimiento,p.edad_actual,"
                "p.identidad_genero,p.ciudad,p.vibra_biografia,p.porcentaje_completado,v.premium_vigente,"
                "u.correo_electronico,u.cuenta_completada,b.preferencia_genero,b.edad_minima,b.edad_maxima "
                "FROM perfiles_actuales p JOIN usuarios u ON u.id=p.usuario_id "
                "JOIN usuarios_premium v ON v.id=u.id LEFT JOIN preferencias_busqueda b ON b.usuario_id=u.id WHERE p.usuario_id=%s "
                "AND u.estado='activo' AND u.eliminado_en IS NULL", (user_id,),
            )
            profile = cursor.fetchone()
            if profile:
                cursor.execute("SELECT i.id,i.nombre FROM intereses i JOIN usuario_intereses ui ON ui.interes_id=i.id WHERE ui.usuario_id=%s ORDER BY i.id", (user_id,))
                profile["intereses"] = list(cursor.fetchall())
                cursor.execute("SELECT clave_archivo FROM fotos_perfil WHERE usuario_id=%s AND clave_archivo IS NOT NULL ORDER BY orden", (user_id,))
                profile['fotos'] = ['/fotos/' + row['clave_archivo'] for row in cursor.fetchall()]
            return profile

    def replace_photos(self, user_id, photos):
        with self.transaction() as cursor:
            cursor.execute("SELECT id FROM usuarios WHERE id=%s AND estado='activo' AND eliminado_en IS NULL FOR UPDATE", (user_id,))
            if not cursor.fetchone():
                raise Unauthorized('Cuenta no disponible')
            cursor.execute("SELECT clave_archivo,estado_moderacion FROM fotos_perfil WHERE usuario_id=%s", (user_id,))
            existing = {row['clave_archivo']: row['estado_moderacion'] for row in cursor.fetchall()}
            if len({key for key, _ in photos}) != len(photos) or any(state is None and key not in existing for key, state in photos):
                raise InvalidInput('Foto no disponible en tu cuenta')
            cursor.execute('DELETE FROM fotos_perfil WHERE usuario_id=%s', (user_id,))
            for index, (key, state) in enumerate(photos, 1):
                cursor.execute('INSERT INTO fotos_perfil(usuario_id,url_foto,clave_archivo,orden,es_principal,estado_moderacion) VALUES(%s,%s,%s,%s,%s,%s)',
                               (user_id, '/fotos/' + key, key, index, index == 1, state or existing[key]))
            cursor.execute("UPDATE perfiles SET porcentaje_completado=ROUND((3+(COALESCE(TRIM(vibra_biografia),'')<>'')+(SELECT COUNT(*)>=2 FROM usuario_intereses WHERE usuario_id=%s)+EXISTS(SELECT 1 FROM fotos_perfil WHERE usuario_id=%s AND estado_moderacion='aprobada'))*100/6) WHERE usuario_id=%s", (user_id, user_id, user_id))

    def can_read_photo(self, viewer, key):
        with self.transaction() as cursor:
            cursor.execute("SELECT f.usuario_id FROM fotos_perfil f JOIN usuarios u ON u.id=f.usuario_id WHERE f.clave_archivo=%s AND u.estado='activo' AND u.eliminado_en IS NULL AND (u.id=%s OR (u.cuenta_completada=1 AND f.estado_moderacion='aprobada' AND NOT EXISTS(SELECT 1 FROM bloqueos b WHERE (b.bloqueador_id=%s AND b.bloqueado_id=u.id) OR (b.bloqueador_id=u.id AND b.bloqueado_id=%s))))", (key, viewer, viewer, viewer))
            return cursor.fetchone() is not None

    def interests(self) -> list[dict]:
        with self.transaction() as cursor:
            cursor.execute("SELECT id,nombre FROM intereses ORDER BY id")
            return list(cursor.fetchall())
