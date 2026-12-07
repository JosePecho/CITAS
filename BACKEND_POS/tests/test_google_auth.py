from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import time

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient
import jwt
import pytest

from lumbre.application.use_cases import Accounts, Profiles
from lumbre.infrastructure.firebase_identity import FirebaseGoogleIdentity
from lumbre.infrastructure.security import ArgonPasswords
from lumbre.presentation.http import create_app
from test_mariadb_http import repository


@pytest.fixture(scope='module')
def signing_key():
    if not os.getenv('LUMBRE_TEST_CERTS_URL'):
        pytest.skip('Start Postman google-auth simulation and set LUMBRE_TEST_CERTS_URL')
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Firebase test signing key')])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(days=1))
            .not_valid_after(now+timedelta(days=1)).sign(key, hashes.SHA256()))
    fixture = Path(__file__).parents[1] / '.pytest_cache/google-certs.json'
    fixture.parent.mkdir(exist_ok=True)
    fixture.write_text(json.dumps({'test-key': cert.public_bytes(serialization.Encoding.PEM).decode()}))
    return key


def token(key, **overrides):
    now = int(time.time())
    claims = {'sub': 'google-user-123', 'aud': 'test-project', 'iss': 'https://securetoken.google.com/test-project',
              'iat': now, 'exp': now+3600, 'email': 'google@example.com', 'email_verified': True,
              'firebase': {'sign_in_provider': 'google.com'}}
    claims.update(overrides)
    return jwt.encode(claims, key, algorithm='RS256', headers={'kid': 'test-key'})


def api(repository):
    identity = FirebaseGoogleIdentity('test-project', os.environ['LUMBRE_TEST_CERTS_URL'])
    return TestClient(create_app(Accounts(repository, ArgonPasswords(), google_identity=identity), Profiles(repository)))


def test_google_creates_single_account_returns_session_and_does_not_revive_deleted(repository, signing_key):
    client = api(repository)
    signed = token(signing_key)
    first = client.post('/api/v1/auth/google', json={'id_token': signed})
    assert first.status_code == 200, first.text
    assert first.headers['cache-control'] == 'no-store'
    auth = {'Authorization': 'Bearer ' + first.json()['access_token']}
    assert client.get('/api/v1/perfil', headers=auth).status_code == 404
    again = client.post('/api/v1/auth/google', json={'id_token': signed})
    assert again.status_code == 200
    with repository.transaction() as cursor:
        cursor.execute("SELECT COUNT(*) AS count FROM usuarios WHERE correo_electronico='google@example.com'")
        assert cursor.fetchone()['count'] == 1
    assert client.delete('/api/v1/cuenta', headers=auth).status_code == 204
    assert client.post('/api/v1/auth/google', json={'id_token': signed}).status_code == 401


def test_existing_email_enters_without_password_and_keeps_profile(repository, signing_key):
    client = api(repository)
    password = 'existing-password-123'
    registered = client.post('/api/v1/auth/registro', json={'correo': 'google@example.com', 'contrasena': password}).json()['usuario_id']
    login = client.post('/api/v1/auth/login', json={'correo': 'google@example.com', 'contrasena': password}).json()
    auth = {'Authorization': 'Bearer ' + login['access_token']}
    profile = {'nombre': 'Perfil original', 'apellido': 'Prueba', 'fecha_nacimiento': '2000-01-01', 'identidad_genero': 'mujer',
               'intereses': [1, 2], 'cuenta_completada': True}
    assert client.put('/api/v1/perfil', headers=auth, json=profile).status_code == 200
    signed = token(signing_key)
    linked = client.post('/api/v1/auth/google', json={'id_token': signed})
    assert linked.status_code == 200
    linked_auth = {'Authorization': 'Bearer ' + linked.json()['access_token']}
    saved = client.get('/api/v1/perfil', headers=linked_auth).json()
    assert saved['usuario_id'] == registered and saved['nombre'] == 'Perfil original'
    assert saved['cuenta_completada'] == 1
    assert client.post('/api/v1/auth/google', json={'id_token': signed}).status_code == 200
    assert client.post('/api/v1/auth/login', json={'correo': 'google@example.com', 'contrasena': password}).status_code == 200
    with repository.transaction() as cursor:
        cursor.execute("SELECT usuario_id FROM identidades_auth WHERE proveedor='google'")
        assert cursor.fetchone()['usuario_id'] == registered


def test_unverified_google_cannot_link_existing_account_and_other_uid_is_rejected(repository, signing_key):
    client = api(repository)
    password = 'existing-password-123'
    client.post('/api/v1/auth/registro', json={'correo': 'google@example.com', 'contrasena': password})
    assert client.post('/api/v1/auth/google', json={'id_token': token(signing_key, email_verified=False)}).status_code == 401
    with repository.transaction() as cursor:
        cursor.execute("SELECT COUNT(*) AS count FROM identidades_auth WHERE proveedor='google'")
        assert cursor.fetchone()['count'] == 0
    assert client.post('/api/v1/auth/google', json={'id_token': token(signing_key)}).status_code == 200
    assert client.post('/api/v1/auth/google', json={'id_token': token(signing_key, sub='different-uid')}).status_code == 409


@pytest.mark.parametrize('deleted', [False, True])
def test_unavailable_direct_account_cannot_be_reactivated_by_google(repository, signing_key, deleted):
    client = api(repository)
    client.post('/api/v1/auth/registro', json={'correo': 'google@example.com', 'contrasena': 'existing-password-123'})
    with repository.transaction() as cursor:
        cursor.execute("UPDATE usuarios SET estado='inactivo',eliminado_en=%s WHERE correo_electronico='google@example.com'", (datetime.now(timezone.utc) if deleted else None,))
    assert client.post('/api/v1/auth/google', json={'id_token': token(signing_key)}).status_code == 401


def test_wrong_project_provider_signature_expiry_or_unverified_email_cannot_create_accounts(repository, signing_key):
    client = api(repository)
    invalid = ['not-a-token', token(signing_key, aud='other-project'), token(signing_key, iss='https://attacker.invalid'),
               token(signing_key, email_verified=False), token(signing_key, exp=int(time.time())-60),
               token(signing_key, firebase={'sign_in_provider': 'custom'}),
               token(rsa.generate_private_key(public_exponent=65537, key_size=2048))]
    for signed in invalid:
        assert client.post('/api/v1/auth/google', json={'id_token': signed}).status_code == 401
    with repository.transaction() as cursor:
        cursor.execute('SELECT COUNT(*) AS count FROM usuarios')
        assert cursor.fetchone()['count'] == 0
