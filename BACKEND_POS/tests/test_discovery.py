from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
import secrets

from fastapi.testclient import TestClient
from lumbre.application.use_cases import Accounts, Profiles, token_digest
from lumbre.domain.models import Profile
from lumbre.infrastructure.security import ArgonPasswords
from lumbre.presentation.http import create_app
from test_mariadb_http import repository


def account(repository, email, name, gender="mujer", birth=date(2000, 1, 1), completed=True):
    result = repository.create_account(email, "not-a-login-hash")
    repository.save_profile(result.id, Profile(name, "Prueba", birth, gender, "Lima", "Biografía real en la BD", (1, 2), "todos", 18, 120, completed))
    token = secrets.token_urlsafe(32)
    repository.save_session(result.id, token_digest(token), datetime.now(timezone.utc)+timedelta(hours=1))
    return result.id, {"Authorization": f"Bearer {token}"}


def client(repository):
    return TestClient(create_app(Accounts(repository, ArgonPasswords()), Profiles(repository)))


def test_discovery_ignores_preferences_preserves_pagination_and_privacy(repository):
    api = client(repository)
    actor, headers = account(repository, "actor@example.com", "Yo", "hombre")
    first, _ = account(repository, "first@example.com", "Primera")
    second, _ = account(repository, "second@example.com", "Segunda")
    inactive, _ = account(repository, "inactive@example.com", "Inactiva")
    incomplete, _ = account(repository, "incomplete@example.com", "Incompleta", completed=False)
    blocked, _ = account(repository, "blocked@example.com", "Bloqueada")
    male, _ = account(repository, "male@example.com", "Hombre", "hombre")
    nonbinary, _ = account(repository, "nb@example.com", "No binaria", "no_binario")
    old, _ = account(repository, "old@example.com", "Mayor", birth=date(1960, 1, 1))
    with repository.transaction() as cursor:
        cursor.execute("UPDATE usuarios SET estado='inactivo' WHERE id=%s", (inactive,))
        cursor.execute("INSERT INTO bloqueos(bloqueador_id,bloqueado_id) VALUES(%s,%s)", (blocked, actor))
        cursor.execute("UPDATE preferencias_busqueda SET preferencia_genero='mujer',edad_maxima=40 WHERE usuario_id=%s", (actor,))
    assert api.get("/api/v1/descubrir").status_code == 401
    page = api.get("/api/v1/descubrir?limite=1", headers=headers).json()
    assert [item["id"] for item in page["perfiles"]] == [first]
    assert page["siguiente"] == first
    public = page["perfiles"][0]
    assert public["nombre"] == "Primera" and public["ciudad"] == "Lima"
    assert public["distancia_km"] is None
    assert public["intereses"] == ["Café", "Cine"]
    assert not ({"correo_electronico", "fecha_nacimiento", "apellido", "latitud", "longitud", "contrasena_hash"} & public.keys())
    next_page = api.get(f"/api/v1/descubrir?despues={first}&limite=1", headers=headers).json()
    assert [item["id"] for item in next_page["perfiles"]] == [second]
    assert next_page["siguiente"] == second
    assert api.post(f"/api/v1/perfiles/{first}/reaccion", headers=headers, json={"tipo_accion": "dislike"}).status_code == 200
    expected = {second, male, nonbinary, old}
    assert {item["id"] for item in api.get("/api/v1/descubrir", headers=headers).json()["perfiles"]} == expected
    with repository.transaction() as cursor:
        cursor.execute("UPDATE preferencias_busqueda SET preferencia_genero='todos' WHERE usuario_id=%s", (actor,))
    assert {item["id"] for item in api.get("/api/v1/descubrir", headers=headers).json()["perfiles"]} == expected
    with repository.transaction() as cursor:
        cursor.execute("UPDATE preferencias_busqueda SET preferencia_genero='ambos' WHERE usuario_id=%s", (actor,))
    assert {item["id"] for item in api.get("/api/v1/descubrir", headers=headers).json()["perfiles"]} == expected


def test_distance_uses_stored_coordinates(repository):
    api = client(repository)
    actor, headers = account(repository, "actor@example.com", "Yo")
    near, _ = account(repository, "near@example.com", "Cerca")
    far, _ = account(repository, "far@example.com", "Lejos")
    unknown, _ = account(repository, "unknown@example.com", "Sin ubicación")
    with repository.transaction() as cursor:
        for user_id, latitude, longitude in [(actor, -12.0, -77.0), (near, -12.001, -77.0), (far, -12.2, -77.0)]:
            cursor.execute("UPDATE perfiles SET latitud=%s,longitud=%s WHERE usuario_id=%s", (latitude, longitude, user_id))
    page = api.get("/api/v1/descubrir?radio_km=1", headers=headers).json()
    assert page["ubicacion_disponible"]
    assert {item["id"] for item in page["perfiles"]} == {near, far, unknown}
    assert 0 <= page["perfiles"][0]["distancia_km"] < 1
    assert page["perfiles"][1]["distancia_km"] > 1
    assert page["perfiles"][2]["distancia_km"] is None
    assert {item["id"] for item in api.get("/api/v1/descubrir?radio_km=50", headers=headers).json()["perfiles"]} == {near, far, unknown}


def test_reciprocal_likes_chat_and_block_authorization(repository):
    api = client(repository)
    first, a = account(repository, "first@example.com", "Ana")
    second, b = account(repository, "second@example.com", "Bruno", "hombre")
    third, c = account(repository, "third@example.com", "Intruso")
    assert api.post(f"/api/v1/perfiles/{first}/reaccion", headers=a, json={"tipo_accion": "like"}).status_code == 422
    assert api.post(f"/api/v1/perfiles/{second}/reaccion", headers=a, json={"tipo_accion": "like"}).json()["match"] is None
    connection = api.post(f"/api/v1/perfiles/{first}/reaccion", headers=b, json={"tipo_accion": "like"}).json()["match"]
    match_id = connection["id"]
    assert len(api.get("/api/v1/matches", headers=a).json()) == 1
    assert api.get(f"/api/v1/matches/{match_id}/mensajes", headers=c).status_code == 404
    assert api.post(f"/api/v1/matches/{match_id}/mensajes", headers=c, json={"contenido": "Intrusión"}).status_code == 404
    sent = api.post(f"/api/v1/matches/{match_id}/mensajes", headers=a, json={"contenido": "Hola desde el servidor"})
    assert sent.status_code == 201
    assert api.get(f"/api/v1/matches/{match_id}/mensajes", headers=b).json()[0]["propio"] == 0
    assert api.get(f"/api/v1/matches/{match_id}/mensajes?despues={sent.json()['id']}", headers=b).json() == []
    assert api.post(f"/api/v1/matches/{match_id}/bloquear", headers=b).status_code == 204
    assert api.get("/api/v1/matches", headers=a).json() == []
    assert api.get(f"/api/v1/matches/{match_id}/mensajes", headers=a).status_code == 404
    assert api.post(f"/api/v1/perfiles/{second}/reaccion", headers=a, json={"tipo_accion": "like"}).status_code == 404


def test_concurrent_likes_create_one_match(repository):
    first, _ = account(repository, "first@example.com", "Ana")
    second, _ = account(repository, "second@example.com", "Bruno")
    with ThreadPoolExecutor(max_workers=2) as executor:
        actions = [executor.submit(repository.react, first, second, "like"), executor.submit(repository.react, second, first, "like")]
        results = [action.result(timeout=15) for action in actions]
    assert sum(item["match"] is not None for item in results) == 1
    assert len(repository.list_matches(first)) == 1
    repository.close_match(first, repository.list_matches(first)[0]["id"], False)
    assert repository.react(second, first, "like")["match"] is None
