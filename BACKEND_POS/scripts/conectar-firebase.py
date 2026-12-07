"""Valida el proyecto, publica reglas privadas y prepara la cola antes de activar RTDB."""
import json
import os
from pathlib import Path

import firebase_admin
from firebase_admin import credentials
from google.auth.transport.requests import AuthorizedSession
import pymysql

root = Path(__file__).resolve().parents[1]
credential_file = root / '.secrets/firebase-admin.json'
if not credential_file.is_file():
    raise SystemExit('Falta BACKEND_POS/.secrets/firebase-admin.json (clave de cuenta de servicio).')
credential_info = json.loads(credential_file.read_text(encoding='utf-8-sig'))
if credential_info.get('type') != 'service_account' or credential_info.get('project_id') != 'lumbre-b1003':
    raise SystemExit('La credencial debe ser una cuenta de servicio del proyecto lumbre-b1003.')
config_path = root / '.env'
config_text = config_path.read_text(encoding='utf-8')
config = dict(line.split('=', 1) for line in config_text.splitlines() if line and not line.startswith('#'))
database_url = 'https://lumbre-b1003-default-rtdb.firebaseio.com'
credential = credentials.Certificate(str(credential_file))
session = AuthorizedSession(credential.get_credential().with_scopes([
    'https://www.googleapis.com/auth/firebase.database', 'https://www.googleapis.com/auth/userinfo.email',
]))
rules = json.loads((root.parent / 'APP_CITAS/firebase/database.rules.json').read_text())
response = session.put(database_url + '/.settings/rules.json', json=rules, timeout=15)
if response.status_code != 200:
    raise SystemExit(f'No se pudieron publicar las reglas privadas (HTTP {response.status_code}). No se activó Firebase.')
connection = pymysql.connect(host=config.get('LUMBRE_DB_HOST', '127.0.0.1'), port=int(config.get('LUMBRE_DB_PORT', '3306')),
    database=config['LUMBRE_DB_NAME'], user=os.getenv('LUMBRE_ADMIN_DB_USER', 'root'),
    password=os.getenv('LUMBRE_ADMIN_DB_PASSWORD', ''), autocommit=True)
try:
    migration = (root.parent / 'BD_CITAS/migraciones/003_firebase_chat.sql').read_text()
    with connection.cursor() as cursor:
        for statement in migration.split(';'):
            if statement.strip():
                cursor.execute(statement)
        cursor.execute('INSERT INTO firebase_chat_outbox(match_id) SELECT id FROM matches ON DUPLICATE KEY UPDATE revision=revision+1')
finally:
    connection.close()
lines = [line for line in config_text.splitlines() if not line.startswith(('LUMBRE_FIREBASE_ENABLED=', 'LUMBRE_FIREBASE_DATABASE_URL='))]
lines += ['LUMBRE_FIREBASE_ENABLED=1', 'LUMBRE_FIREBASE_DATABASE_URL=' + database_url]
config_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('Reglas privadas publicadas y cola preparada. Reiniciar el backend para activar Firebase.')
