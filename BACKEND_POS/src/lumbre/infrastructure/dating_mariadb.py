"""Consultas de descubrimiento y operaciones de parejas dentro de transacciones."""
import math
import unicodedata

from lumbre.domain.models import Conflict, NotFound


BLOCKED = """NOT EXISTS(SELECT 1 FROM bloqueos b WHERE
 (b.bloqueador_id=%s AND b.bloqueado_id=u.id) OR
 (b.bloqueador_id=u.id AND b.bloqueado_id=%s))"""

# City centers used only for approximate distance when a profile has no GPS point.
CITY_CENTERS = {
    "lima": (-12.0464, -77.0428), "callao": (-12.0566, -77.1181),
    "arequipa": (-16.4090, -71.5375), "cusco": (-13.5320, -71.9675),
    "trujillo": (-8.1116, -79.0288), "chiclayo": (-6.7714, -79.8409),
    "piura": (-5.1945, -80.6328), "iquitos": (-3.7437, -73.2516),
    "huancayo": (-12.0651, -75.2049), "puno": (-15.8402, -70.0219),
    "tacna": (-18.0066, -70.2463), "ayacucho": (-13.1631, -74.2236),
    "cajamarca": (-7.1617, -78.5128), "huanuco": (-9.9306, -76.2422),
    "tumbes": (-3.5669, -80.4515), "moquegua": (-17.1939, -70.9337),
    "ica": (-14.0678, -75.7286), "pucallpa": (-8.3791, -74.5539),
    "chimbote": (-9.0633, -78.5890), "tarapoto": (-6.4825, -76.3728),
    "huaraz": (-9.5278, -77.5278), "abancay": (-13.6339, -72.8814),
    "cerro de pasco": (-10.6864, -76.2567), "puerto maldonado": (-12.5933, -69.1891),
    # Department selections use their capital as the approximate reference point.
    "amazonas": (-6.2317, -77.8700), "ancash": (-9.5278, -77.5278),
    "apurimac": (-13.6339, -72.8814), "huancavelica": (-12.7869, -74.9764),
    "junin": (-12.0651, -75.2049), "la libertad": (-8.1116, -79.0288),
    "lambayeque": (-6.7714, -79.8409), "madre de dios": (-12.5933, -69.1891),
    "san martin": (-6.0342, -76.9717), "ucayali": (-8.3791, -74.5539),
}


def _city_key(value):
    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(char for char in normalized if not unicodedata.combining(char)).strip().lower().split(",")[0].strip()


def _point(profile):
    if profile.get("latitud") is not None and profile.get("longitud") is not None:
        return float(profile["latitud"]), float(profile["longitud"])
    return CITY_CENTERS.get(_city_key(profile.get("ciudad")))


def _distance_km(first, second):
    if first is None or second is None:
        return None
    lat1, lon1 = map(math.radians, first)
    lat2, lon2 = map(math.radians, second)
    a = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 6371 * 2 * math.asin(math.sqrt(min(1, a)))


def _distance_between(cursor, first_user, second_user):
    cursor.execute(
        "SELECT usuario_id,ciudad,latitud,longitud FROM perfiles_actuales WHERE usuario_id IN (%s,%s)",
        (first_user, second_user),
    )
    points = {row["usuario_id"]: _point(row) for row in cursor.fetchall()}
    return _distance_km(points.get(first_user), points.get(second_user))


class DatingMariaMixin:
    def _queue_firebase(self, cursor, match_id: int):
        if self.firebase_enabled:
            cursor.execute("INSERT INTO firebase_chat_outbox(match_id) VALUES(%s) ON DUPLICATE KEY UPDATE revision=revision+1", (match_id,))

    def _public_profile(self, cursor, user_id: int, distance=None) -> dict:
        cursor.execute(
            "SELECT usuario_id AS id,nombre,edad_actual AS edad,ciudad,vibra_biografia AS biografia "
            "FROM perfiles_actuales WHERE usuario_id=%s", (user_id,),
        )
        profile = cursor.fetchone()
        if not profile:
            raise NotFound("Perfil no disponible")
        cursor.execute("SELECT i.nombre FROM intereses i JOIN usuario_intereses ui ON ui.interes_id=i.id WHERE ui.usuario_id=%s ORDER BY i.id", (user_id,))
        profile["intereses"] = [row["nombre"] for row in cursor.fetchall()]
        profile["distancia_km"] = round(float(distance), 1) if distance is not None else None
        cursor.execute("SELECT clave_archivo FROM fotos_perfil WHERE usuario_id=%s AND estado_moderacion='aprobada' AND clave_archivo IS NOT NULL ORDER BY orden", (user_id,))
        profile['fotos'] = ['/fotos/' + row['clave_archivo'] for row in cursor.fetchall()]
        # No exponer correos, apellidos, coordenadas ni URLs de fotos sin firmar.
        return profile

    def discover(self, user_id: int, radius: int, after: int, limit: int) -> dict:
        with self.transaction() as cursor:
            cursor.execute(
                "SELECT p.* FROM perfiles_actuales p "
                "JOIN usuarios u ON u.id=p.usuario_id "
                "WHERE u.id=%s AND u.cuenta_completada=1 AND u.estado='activo' AND u.eliminado_en IS NULL "
                "AND p.edad_actual BETWEEN 18 AND 120", (user_id,),
            )
            own = cursor.fetchone()
            if not own:
                return {"perfiles": [], "siguiente": None, "ubicacion_disponible": False, "perfil_pendiente": True}
            conditions = ["u.id<>%s", "u.id>%s", "u.estado='activo'", "u.eliminado_en IS NULL", "u.cuenta_completada=1",
                          "p.edad_actual BETWEEN 18 AND 120", BLOCKED,
                          "NOT EXISTS(SELECT 1 FROM chispas c WHERE c.usuario_emisor_id=%s AND c.usuario_receptor_id=u.id)"]
            arguments = [user_id, after, user_id, user_id, user_id]
            own_point = _point(own)
            located = own_point is not None
            sql = ("SELECT u.id,p.ciudad,p.latitud,p.longitud FROM usuarios u JOIN perfiles_actuales p ON p.usuario_id=u.id "
                   "WHERE " + " AND ".join(conditions))
            sql += " ORDER BY u.id LIMIT %s"
            cursor.execute(sql, (*arguments, limit + 1))
            rows = list(cursor.fetchall())
            profiles = [self._public_profile(cursor, row["id"], _distance_km(own_point, _point(row))) for row in rows[:limit]]
            return {"perfiles": profiles, "siguiente": rows[limit-1]["id"] if len(rows) > limit else None,
                    "ubicacion_disponible": located, "perfil_pendiente": False}

    def _lock_pair(self, cursor, first: int, second: int):
        pair = sorted((first, second))
        for user_id in pair:
            cursor.execute("SELECT id FROM usuarios WHERE id=%s AND estado='activo' AND eliminado_en IS NULL FOR UPDATE", (user_id,))
            if not cursor.fetchone():
                raise NotFound("Cuenta no disponible")
        cursor.execute("SELECT 1 FROM bloqueos WHERE (bloqueador_id=%s AND bloqueado_id=%s) OR (bloqueador_id=%s AND bloqueado_id=%s) FOR UPDATE", (*pair, *reversed(pair)))
        if cursor.fetchone():
            raise NotFound("Perfil no disponible")
        return pair

    def react(self, user_id: int, target_id: int, action: str) -> dict:
        with self.transaction() as cursor:
            pair = self._lock_pair(cursor, user_id, target_id)
            cursor.execute("SELECT usuario_id FROM perfiles_actuales p JOIN usuarios u ON u.id=p.usuario_id WHERE u.id IN (%s,%s) AND u.cuenta_completada=1 AND p.edad_actual BETWEEN 18 AND 120", tuple(pair))
            if len(cursor.fetchall()) != 2:
                raise Conflict("Completa el perfil antes de enviar chispas")
            cursor.execute(
                "INSERT INTO chispas(usuario_emisor_id,usuario_receptor_id,tipo_accion) VALUES(%s,%s,%s) "
                "ON DUPLICATE KEY UPDATE tipo_accion=VALUES(tipo_accion),creado_en=UTC_TIMESTAMP()", (user_id, target_id, action),
            )
            match = None
            if action == "like":
                cursor.execute("SELECT id FROM chispas WHERE usuario_emisor_id=%s AND usuario_receptor_id=%s AND tipo_accion IN ('like','super_chispa')", (target_id, user_id))
                if cursor.fetchone():
                    cursor.execute("SELECT id,estado FROM matches WHERE usuario_1_id=%s AND usuario_2_id=%s", tuple(pair))
                    existing = cursor.fetchone()
                    if existing and existing["estado"] != "activo":
                        # Un swipe no reactiva historial cerrado sin una acción específica.
                        return {"match": None}
                    if existing:
                        match_id = existing["id"]
                    else:
                        cursor.execute("INSERT INTO matches(usuario_1_id,usuario_2_id) VALUES(%s,%s)", tuple(pair))
                        match_id = cursor.lastrowid
                    cursor.execute("INSERT IGNORE INTO conversaciones(usuario_1_id,usuario_2_id,match_id) VALUES(%s,%s,%s)", (*pair, match_id))
                    self._queue_firebase(cursor, match_id)
                    distance = _distance_between(cursor, user_id, target_id)
                    match = {"id": match_id, "estado": "activo", "perfil": self._public_profile(cursor, target_id, distance)}
            return {"match": match}

    def list_matches(self, user_id: int) -> list[dict]:
        with self.transaction() as cursor:
            cursor.execute(
                "SELECT m.id,m.estado,IF(m.usuario_1_id=%s,m.usuario_2_id,m.usuario_1_id) AS otro FROM matches m "
                "JOIN usuarios u ON u.id=IF(m.usuario_1_id=%s,m.usuario_2_id,m.usuario_1_id) "
                "WHERE %s IN(m.usuario_1_id,m.usuario_2_id) AND u.estado='activo' AND u.eliminado_en IS NULL "
                "AND u.cuenta_completada=1 AND EXISTS(SELECT 1 FROM perfiles_actuales p WHERE p.usuario_id=u.id AND p.edad_actual BETWEEN 18 AND 120) AND "
                + BLOCKED + " ORDER BY m.id DESC LIMIT 100", (user_id, user_id, user_id, user_id, user_id),
            )
            rows = list(cursor.fetchall())
            result = []
            for row in rows:
                distance = _distance_between(cursor, user_id, row["otro"])
                result.append({"id": row["id"], "estado": row["estado"],
                               "perfil": self._public_profile(cursor, row["otro"], distance)})
            return result

    def _conversation(self, cursor, actor: int, match_id: int, active: bool = False):
        cursor.execute("SELECT * FROM matches WHERE id=%s AND %s IN(usuario_1_id,usuario_2_id)", (match_id, actor))
        match = cursor.fetchone()
        if not match:
            raise NotFound("Conversación no disponible")
        self._lock_pair(cursor, match["usuario_1_id"], match["usuario_2_id"])
        cursor.execute("SELECT estado FROM matches WHERE id=%s FOR UPDATE", (match_id,))
        status = cursor.fetchone()["estado"]
        if active and status != "activo":
            raise Conflict("El match está cerrado")
        cursor.execute("SELECT id FROM conversaciones WHERE match_id=%s", (match_id,))
        conversation = cursor.fetchone()
        if not conversation:
            raise NotFound("Conversación no disponible")
        return match, conversation["id"]

    def messages(self, user_id: int, match_id: int, after: int, limit: int) -> list[dict]:
        with self.transaction() as cursor:
            _, conversation_id = self._conversation(cursor, user_id, match_id)
            cursor.execute(
                "SELECT id,CASE WHEN eliminado_en IS NULL THEN contenido ELSE '' END AS contenido,"
                "tipo,(remitente_id=%s) AS propio,eliminado_en,enviado_en,"
                "(SELECT reaccion FROM reacciones_mensaje WHERE mensaje_id=mensajes.id AND usuario_id=%s) AS mi_reaccion "
                "FROM mensajes WHERE conversacion_id=%s AND id>%s ORDER BY enviado_en,id LIMIT %s",
                (user_id, user_id, conversation_id, after, limit),
            )
            rows = list(cursor.fetchall())
            if rows:
                ids = [row['id'] for row in rows]
                placeholders = ','.join(['%s'] * len(ids))
                cursor.execute(f"SELECT mensaje_id,reaccion,COUNT(*) AS cantidad FROM reacciones_mensaje "
                               f"WHERE mensaje_id IN ({placeholders}) GROUP BY mensaje_id,reaccion", tuple(ids))
                counts = {}
                for reaction in cursor.fetchall():
                    emoji = {'heart': '❤️', 'happy': '🙂', 'angry': '😠', 'sad': '😢'}.get(reaction['reaccion'])
                    if emoji:
                        counts.setdefault(reaction['mensaje_id'], {})[emoji] = int(reaction['cantidad'])
                for row in rows:
                    row['reacciones'] = counts.get(row['id'], {})
                    row['mi_reaccion'] = {'heart': '❤️', 'happy': '🙂', 'angry': '😠', 'sad': '😢'}.get(row['mi_reaccion'])
            for row in rows:
                row['imagen'] = (f'/matches/{match_id}/mensajes/{row["id"]}/imagen'
                                 if row['tipo'] == 'imagen' and row['eliminado_en'] is None else None)
            return rows

    def react_to_message(self, user_id: int, match_id: int, message_id: int, reaction: str | None) -> dict:
        with self.transaction() as cursor:
            _, conversation_id = self._conversation(cursor, user_id, match_id, active=True)
            cursor.execute("SELECT id FROM mensajes WHERE id=%s AND conversacion_id=%s AND eliminado_en IS NULL FOR UPDATE",
                           (message_id, conversation_id))
            if not cursor.fetchone():
                raise NotFound('Mensaje no disponible')
            if reaction is None:
                cursor.execute("DELETE FROM reacciones_mensaje WHERE mensaje_id=%s AND usuario_id=%s", (message_id, user_id))
            else:
                reaction_code = {'❤️': 'heart', '🙂': 'happy', '😠': 'angry', '😢': 'sad'}[reaction]
                cursor.execute("INSERT INTO reacciones_mensaje(mensaje_id,usuario_id,reaccion) VALUES(%s,%s,%s) "
                               "ON DUPLICATE KEY UPDATE reaccion=VALUES(reaccion)", (message_id, user_id, reaction_code))
            self._queue_firebase(cursor, match_id)
            return {'mensaje_id': message_id, 'reaccion': reaction}

    def send_message(self, user_id: int, match_id: int, content: str) -> dict:
        with self.transaction() as cursor:
            _, conversation_id = self._conversation(cursor, user_id, match_id, active=True)
            cursor.execute("INSERT INTO mensajes(conversacion_id,remitente_id,contenido) VALUES(%s,%s,%s)", (conversation_id, user_id, content))
            message_id = cursor.lastrowid
            self._queue_firebase(cursor, match_id)
            return {"id": message_id, "contenido": content, "propio": True}

    def send_image(self, user_id: int, match_id: int, content: str, key: str) -> dict:
        with self.transaction() as cursor:
            _, conversation_id = self._conversation(cursor, user_id, match_id, active=True)
            cursor.execute(
                "INSERT INTO mensajes(conversacion_id,remitente_id,contenido,tipo,clave_adjunto) "
                "VALUES(%s,%s,%s,'imagen',%s)", (conversation_id, user_id, content, key),
            )
            message_id = cursor.lastrowid
            self._queue_firebase(cursor, match_id)
            return {"id": message_id, "contenido": content, "tipo": "imagen", "propio": True,
                    "imagen": f'/matches/{match_id}/mensajes/{message_id}/imagen'}

    def message_image_key(self, user_id: int, match_id: int, message_id: int) -> str:
        with self.transaction() as cursor:
            _, conversation_id = self._conversation(cursor, user_id, match_id)
            cursor.execute(
                "SELECT clave_adjunto FROM mensajes WHERE id=%s AND conversacion_id=%s "
                "AND tipo='imagen' AND eliminado_en IS NULL", (message_id, conversation_id),
            )
            row = cursor.fetchone()
            if not row or not row['clave_adjunto']:
                raise NotFound('Foto no disponible')
            return row['clave_adjunto']

    def close_match(self, user_id: int, match_id: int, block: bool) -> None:
        with self.transaction() as cursor:
            match, _ = self._conversation(cursor, user_id, match_id)
            if block:
                if self.before_chat_block is not None:
                    self.before_chat_block(match_id)
                target = match["usuario_2_id"] if match["usuario_1_id"] == user_id else match["usuario_1_id"]
                cursor.execute("INSERT IGNORE INTO bloqueos(bloqueador_id,bloqueado_id) VALUES(%s,%s)", (user_id, target))
            else:
                cursor.execute("UPDATE matches SET estado='deshecho' WHERE id=%s AND estado='activo'", (match_id,))
            self._queue_firebase(cursor, match_id)
