import base64
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from lumbre.application.use_cases import Accounts, Profiles
from lumbre.infrastructure.photos import Photos
from lumbre.infrastructure.security import ArgonPasswords
from lumbre.presentation.http import create_app
from test_discovery import account
from test_mariadb_http import repository


def image():
    output = BytesIO()
    Image.new('RGB', (32, 48), 'red').save(output, 'PNG')
    return base64.b64encode(output.getvalue()).decode()


def api(repository, tmp_path, approve=True):
    return TestClient(create_app(Accounts(repository, ArgonPasswords()), Profiles(repository),
                                photos=Photos(repository, tmp_path, approve)))


def test_photo_visible_across_accounts_matches_and_removed_after_block(repository, tmp_path):
    client = api(repository, tmp_path)
    owner, own = account(repository, 'owner@example.com', 'Ana')
    viewer, other = account(repository, 'viewer@example.com', 'Bruno')
    assert client.put('/api/v1/perfil/fotos', json={'fotos': [image()]}).status_code == 401
    saved = client.put('/api/v1/perfil/fotos', headers=own, json={'fotos': [image()]})
    assert saved.status_code == 200, saved.text
    photo = saved.json()['fotos'][0]
    assert client.get('/api/v1/perfil', headers=own).json()['fotos'] == [photo]
    found = client.get('/api/v1/descubrir', headers=other).json()['perfiles']
    assert found[0]['fotos'] == [photo]
    assert client.get('/api/v1' + photo).status_code == 401
    fetched = client.get('/api/v1' + photo, headers=other)
    assert fetched.status_code == 200
    assert Image.open(BytesIO(fetched.content)).format == 'JPEG'
    assert client.put('/api/v1/perfil/fotos', headers=other, json={'fotos': [photo]}).status_code == 422
    assert client.put('/api/v1/perfil/fotos', headers=own, json={'fotos': ['no-image']}).status_code == 422
    assert client.get('/api/v1' + photo, headers=other).status_code == 200
    assert client.put('/api/v1/perfil/fotos', headers=own, json={'fotos': [photo]}).status_code == 200
    client.post(f'/api/v1/perfiles/{viewer}/reaccion', headers=own, json={'tipo_accion': 'like'})
    matched = client.post(f'/api/v1/perfiles/{owner}/reaccion', headers=other, json={'tipo_accion': 'like'}).json()['match']
    assert matched['perfil']['fotos'] == [photo]
    assert client.get('/api/v1/matches', headers=other).json()[0]['perfil']['fotos'] == [photo]
    client.post(f"/api/v1/matches/{matched['id']}/bloquear", headers=other)
    assert client.get('/api/v1' + photo, headers=other).status_code == 404
    assert client.get('/api/v1' + photo, headers=own).status_code == 200
    assert client.put('/api/v1/perfil/fotos', headers=own, json={'fotos': []}).status_code == 200
    assert client.get('/api/v1' + photo, headers=own).status_code == 404


def test_pending_photos_private_and_swipes_survive_new_clients(repository, tmp_path):
    client = api(repository, tmp_path, approve=False)
    owner, own = account(repository, 'owner@example.com', 'Ana')
    viewer, other = account(repository, 'viewer@example.com', 'Bruno')
    third, _ = account(repository, 'third@example.com', 'Carla')
    photo = client.put('/api/v1/perfil/fotos', headers=own, json={'fotos': [image()]}).json()['fotos'][0]
    assert client.get('/api/v1' + photo, headers=own).status_code == 200
    assert client.get('/api/v1' + photo, headers=other).status_code == 404
    assert client.get('/api/v1/descubrir', headers=other).json()['perfiles'][0]['fotos'] == []
    assert client.put('/api/v1/perfil/fotos', headers=own, json={'fotos': [image()] * 7}).status_code == 422
    for target, action in [(owner, 'dislike'), (third, 'like')]:
        assert client.post(f'/api/v1/perfiles/{target}/reaccion', headers=other, json={'tipo_accion': action}).status_code == 200
    restarted = api(repository, tmp_path)
    assert restarted.get('/api/v1/descubrir', headers=other).json()['perfiles'] == []
