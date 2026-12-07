"""Publica el chat autorizado en RTDB; MariaDB conserva el historial y los permisos."""
from datetime import timezone
import logging
import threading
import time

from firebase_admin import auth, db
from lumbre.domain.models import ServiceUnavailable

logger = logging.getLogger(__name__)


class FirebaseChat:
    def __init__(self, repository, app, database_url: str):
        self.repository = repository
        self.app = app
        self.database_url = database_url
        self.stop_event = threading.Event()
        self.thread = None
        repository.before_chat_block = self.revoke

    def _room(self, match_id):
        return db.reference(f'rooms/{match_id}', app=self.app)

    def revoke(self, match_id):
        # Se ejecuta dentro del bloqueo SQL del par y antes de confirmar el bloqueo.
        # Si Firebase no responde se cancela el bloqueo; no se informa un éxito falso.
        try:
            self._room(match_id).child('members').delete()
        except Exception as error:
            raise ServiceUnavailable('No se pudo confirmar el bloqueo. Inténtalo nuevamente.') from error

    def _publish(self, cursor, match):
        first, second = match['usuario_1_id'], match['usuario_2_id']
        cursor.execute('SELECT id FROM usuarios WHERE id IN (%s,%s) AND estado=\'activo\' AND eliminado_en IS NULL AND cuenta_completada=1 ORDER BY id', (first, second))
        valid = len(cursor.fetchall()) == 2
        cursor.execute('SELECT 1 FROM bloqueos WHERE (bloqueador_id=%s AND bloqueado_id=%s) OR (bloqueador_id=%s AND bloqueado_id=%s)', (first, second, second, first))
        if not valid or cursor.fetchone() or match['estado'] == 'bloqueado':
            self._room(match['id']).child('members').delete()
            return
        cursor.execute('SELECT m.id,m.remitente_id,m.contenido,m.tipo,m.eliminado_en,m.enviado_en '
                       'FROM mensajes m JOIN conversaciones c ON c.id=m.conversacion_id WHERE c.match_id=%s ORDER BY m.id DESC LIMIT 500', (match['id'],))
        messages = {}
        for row in cursor.fetchall():
            messages[f"{row['id']:020}"] = {
                'id': row['id'], 'remitente_id': row['remitente_id'],
                'contenido': row['contenido'] if row['eliminado_en'] is None else 'Mensaje eliminado',
                'tipo': row['tipo'] if row['eliminado_en'] is None else 'texto',
                'reacciones': {},
                'enviado_en': int(row['enviado_en'].replace(tzinfo=timezone.utc).timestamp() * 1000),
            }
        cursor.execute('SELECT r.mensaje_id,r.usuario_id,r.reaccion FROM reacciones_mensaje r '
                       'JOIN mensajes m ON m.id=r.mensaje_id JOIN conversaciones c ON c.id=m.conversacion_id '
                       'WHERE c.match_id=%s', (match['id'],))
        for reaction in cursor.fetchall():
            entry = messages.get(f"{reaction['mensaje_id']:020}")
            if entry is not None:
                emoji = {'heart': '❤️', 'happy': '🙂', 'angry': '😠', 'sad': '😢'}.get(reaction['reaccion'])
                if emoji:
                    entry.setdefault('reacciones_por_usuario', {})[str(reaction['usuario_id'])] = emoji
                    entry['reacciones'][emoji] = entry['reacciones'].get(emoji, 0) + 1
        self._room(match['id']).set({
            'members': {str(first): True, str(second): True},
            'estado': match['estado'], 'messages': messages,
        })

    def connect(self, user_id, match_id):
        # No emitir tokens ni publicar historial antes de verificar al participante.
        with self.repository.transaction() as cursor:
            match, _ = self.repository._conversation(cursor, user_id, match_id)
            try:
                self._publish(cursor, match)
                token = auth.create_custom_token(str(user_id), {'lumbre_match': str(match_id), 'lumbre_until': int(time.time() * 1000) + 120_000}, app=self.app).decode('utf-8')
            except Exception as error:
                raise ServiceUnavailable('El chat en tiempo real no está disponible. Inténtalo nuevamente.') from error
        return {'mode': 'firebase', 'token': token, 'uid': str(user_id),
                'database_url': self.database_url, 'path': f'rooms/{match_id}/messages', 'limite': 500}

    def sync_pending(self):
        with self.repository.transaction() as cursor:
            cursor.execute('SELECT match_id,revision FROM firebase_chat_outbox ORDER BY actualizado_en,match_id LIMIT 20')
            pending = list(cursor.fetchall())
        for event in pending:
            with self.repository.transaction() as cursor:
                cursor.execute('SELECT * FROM matches WHERE id=%s', (event['match_id'],))
                match = cursor.fetchone()
                if not match:
                    continue
                # Mismo orden de bloqueo que enviar, conectar y bloquear.
                for user_id in sorted((match['usuario_1_id'], match['usuario_2_id'])):
                    cursor.execute('SELECT id FROM usuarios WHERE id=%s FOR UPDATE', (user_id,))
                cursor.execute('SELECT * FROM matches WHERE id=%s FOR UPDATE', (event['match_id'],))
                match = cursor.fetchone()
                self._publish(cursor, match)
                cursor.execute('DELETE FROM firebase_chat_outbox WHERE match_id=%s AND revision=%s', (event['match_id'], event['revision']))

    def _run(self):
        while not self.stop_event.is_set():
            try:
                self.sync_pending()
            except Exception:
                # El registro sigue pendiente; no se incluyen mensajes ni tokens en logs.
                logger.warning('Sincronización de Firebase pendiente; se reintentará.')
                self.stop_event.wait(3)
            self.stop_event.wait(.5)

    def start(self):
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run, name='firebase-chat-outbox', daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=6)
