"""Firebase real en Emulator Suite; solo utiliza una BD MariaDB temporal propia."""
import os
import time
import uuid

import pytest
firebase_admin = pytest.importorskip('firebase_admin')
from firebase_admin import auth, credentials, db
from google.auth.credentials import AnonymousCredentials
import requests

from lumbre.infrastructure.firebase_chat import FirebaseChat
from lumbre.domain.models import NotFound
from test_discovery import account
from test_mariadb_http import repository


class EmulatorCredentials(credentials.Base):
    def get_credential(self):
        return AnonymousCredentials()


@pytest.fixture
def bridge(repository):
    if os.getenv('LUMBRE_TEST_FIREBASE') != '1':
        pytest.skip('Activar LUMBRE_TEST_FIREBASE=1 y los emuladores locales')
    assert os.environ['FIREBASE_DATABASE_EMULATOR_HOST'] == '127.0.0.1:9000'
    assert os.environ['FIREBASE_AUTH_EMULATOR_HOST'] == '127.0.0.1:9099'
    app = firebase_admin.initialize_app(EmulatorCredentials(), {
        'projectId': 'demo-lumbre', 'databaseURL': 'https://demo-lumbre-default-rtdb.firebaseio.com', 'httpTimeout': 2,
    }, name='test-' + uuid.uuid4().hex)
    repository.firebase_enabled = True
    service = FirebaseChat(repository, app, 'https://demo-lumbre-default-rtdb.firebaseio.com')
    db.reference('rooms', app=app).delete()
    try:
        yield service
    finally:
        db.reference('rooms', app=app).delete()
        firebase_admin.delete_app(app)


def token(bridge, uid, match_id):
    custom = auth.create_custom_token(str(uid), {'lumbre_match': str(match_id), 'lumbre_until': int(time.time()*1000)+120_000}, app=bridge.app).decode()
    response = requests.post('http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:signInWithCustomToken?key=emulator',
                             json={'token': custom, 'returnSecureToken': True}, timeout=5)
    response.raise_for_status()
    return response.json()['idToken']


def read(match_id, id_token=None):
    params = {'ns': 'demo-lumbre-default-rtdb'}
    if id_token:
        params['auth'] = id_token
    return requests.get(f'http://127.0.0.1:9000/rooms/{match_id}/messages.json', params=params, timeout=5)


def test_firebase_delivery_permissions_and_block(bridge, repository):
    first, _ = account(repository, 'first@example.com', 'Ana')
    second, _ = account(repository, 'second@example.com', 'Bruno', 'hombre')
    outsider, _ = account(repository, 'outsider@example.com', 'Otra persona')
    repository.react(first, second, 'like')
    match_id = repository.react(second, first, 'like')['match']['id']
    with pytest.raises(NotFound):
        bridge.connect(outsider, match_id)
    sent = repository.send_message(first, match_id, 'Mensaje de integración Firebase')
    bridge.sync_pending()
    access = bridge.connect(second, match_id)
    assert access['mode'] == 'firebase' and access['uid'] == str(second)
    a, b, other = token(bridge, first, match_id), token(bridge, second, match_id), token(bridge, outsider, match_id)
    for session in (a, b):
        response = read(match_id, session)
        assert response.status_code == 200, response.text
        assert list(response.json().values())[0]['id'] == sent['id']
        assert list(response.json().values())[0]['contenido'] == 'Mensaje de integración Firebase'
    assert read(match_id).status_code in (401, 403)
    assert read(match_id, other).status_code in (401, 403)
    assert read(match_id+1, a).status_code in (401, 403)
    write = requests.put(f'http://127.0.0.1:9000/rooms/{match_id}/messages/forged.json',
                         params={'ns': 'demo-lumbre-default-rtdb', 'auth': a}, json={'contenido': 'Falsificado'}, timeout=5)
    assert write.status_code in (401, 403)
    repository.close_match(second, match_id, block=True)
    assert read(match_id, a).status_code in (401, 403)
    assert read(match_id, b).status_code in (401, 403)
    bridge.sync_pending()
    assert read(match_id, a).status_code in (401, 403)
    with repository.transaction() as cursor:
        cursor.execute('SELECT COUNT(*) AS pending FROM firebase_chat_outbox')
        assert cursor.fetchone()['pending'] == 0


def test_outbox_retains_messages_when_firebase_is_unreachable(bridge, repository, monkeypatch):
    first, _ = account(repository, 'first@example.com', 'Ana')
    second, _ = account(repository, 'second@example.com', 'Bruno', 'hombre')
    repository.react(first, second, 'like')
    match_id = repository.react(second, first, 'like')['match']['id']
    sent = repository.send_message(first, match_id, 'Conservar durante una caída')
    monkeypatch.setenv('FIREBASE_DATABASE_EMULATOR_HOST', '127.0.0.1:9002')
    offline_app = firebase_admin.initialize_app(EmulatorCredentials(), {
        'projectId': 'demo-lumbre', 'databaseURL': 'https://demo-lumbre-default-rtdb.firebaseio.com', 'httpTimeout': 1,
    }, name='offline-' + uuid.uuid4().hex)
    offline = FirebaseChat(repository, offline_app, bridge.database_url)
    try:
        with pytest.raises(Exception):
            offline.sync_pending()
        with repository.transaction() as cursor:
            cursor.execute('SELECT COUNT(*) AS pending FROM firebase_chat_outbox WHERE match_id=%s', (match_id,))
            assert cursor.fetchone()['pending'] == 1
        assert repository.messages(second, match_id, 0, 100)[0]['id'] == sent['id']
    finally:
        firebase_admin.delete_app(offline_app)
        monkeypatch.setenv('FIREBASE_DATABASE_EMULATOR_HOST', '127.0.0.1:9000')
        repository.before_chat_block = bridge.revoke
    bridge.sync_pending()
    bridge.sync_pending()
    response = read(match_id, token(bridge, second, match_id))
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert list(response.json().values())[0]['id'] == sent['id']
