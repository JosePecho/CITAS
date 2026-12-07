"""Integración optativa: usa únicamente una base temporal propia."""
import os
from pathlib import Path
import subprocess
import uuid

from fastapi.testclient import TestClient
import pytest

from lumbre.application.use_cases import Accounts, Profiles, token_digest
from lumbre.infrastructure.mariadb import DatabaseConfig, MariaRepository
from lumbre.infrastructure.security import ArgonPasswords
from lumbre.presentation.http import create_app


@pytest.fixture
def repository():
    if os.getenv("LUMBRE_TEST_MARIADB") != "1":
        pytest.skip("Activar LUMBRE_TEST_MARIADB=1 para probar MariaDB local")
    name = "lumbre_backend_test_" + uuid.uuid4().hex
    client = os.getenv("LUMBRE_TEST_MYSQL_CLIENT", r"C:\xampp2\mysql\bin\mysql.exe")
    config = DatabaseConfig.from_environment()
    command = [client, "--no-defaults", "--default-character-set=utf8mb4", "-h", config.host,
               "-P", str(config.port), "-u", config.user]
    environment = os.environ.copy()
    environment["MYSQL_PWD"] = config.password

    def execute(sql):
        result = subprocess.run(command, input=sql.encode("utf-8"), capture_output=True, env=environment)
        assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")

    schema = Path(__file__).parents[2] / "BD_CITAS"
    try:
        for file in ["tablas.sql", "integridad.sql", "migraciones/002_funcionalidad.sql", "migraciones/003_firebase_chat.sql", "reglas.sql"]:
            execute((schema / file).read_text(encoding="utf-8").replace("lumbre_db", name))
        yield MariaRepository(DatabaseConfig(config.host, config.port, name, config.user, config.password))
    finally:
        assert name.startswith("lumbre_backend_test_") and len(name) == 52
        execute(f"DROP DATABASE IF EXISTS `{name}`;")


def test_authentication_profile_and_revocation(repository):
    client = TestClient(create_app(Accounts(repository, ArgonPasswords()), Profiles(repository)))
    credentials = {"correo": "ana@example.com", "contrasena": "contraseña-segura-123"}
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/perfil").status_code == 401
    assert client.post("/api/v1/auth/registro", json={**credentials, "contrasena": "corta"}).status_code == 422
    response = client.post("/api/v1/auth/registro", json=credentials)
    assert response.status_code == 201
    user_id = response.json()["usuario_id"]
    assert client.post("/api/v1/auth/registro", json=credentials).status_code == 409
    assert client.post("/api/v1/auth/login", json={**credentials, "contrasena": "incorrecta"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={**credentials, "correo": "nadie@example.com"}).status_code == 401
    login = client.post("/api/v1/auth/login", json=credentials)
    assert login.status_code == 200
    assert login.headers["cache-control"] == "no-store"
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/perfil", headers=headers).status_code == 404
    profile = {"nombre": "Ana", "apellido": "Pérez", "fecha_nacimiento": "2000-01-01", "identidad_genero": "mujer"}
    assert client.put("/api/v1/perfil", headers=headers, json={**profile, "fecha_nacimiento": "2020-01-01"}).status_code == 422
    saved = client.put("/api/v1/perfil", headers=headers, json=profile)
    assert saved.status_code == 200
    assert saved.json()["usuario_id"] == user_id
    assert client.put("/api/v1/perfil", headers=headers, json={**profile, "nombre": "Ana María"}).status_code == 200
    assert client.get("/api/v1/perfil", headers=headers).json()["nombre"] == "Ana María"
    assert len(client.get("/api/v1/intereses").json()) == 9
    with repository.transaction() as cursor:
        cursor.execute("SELECT token_hash FROM sesiones WHERE usuario_id=%s", (user_id,))
        assert cursor.fetchone()["token_hash"] == token_digest(token)
        cursor.execute("SELECT contrasena_hash FROM usuarios WHERE id=%s", (user_id,))
        assert cursor.fetchone()["contrasena_hash"] is None
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/perfil", headers=headers).status_code == 401
    token = client.post("/api/v1/auth/login", json=credentials).json()["access_token"]
    with repository.transaction() as cursor:
        cursor.execute("UPDATE usuarios SET estado='suspendido' WHERE id=%s", (user_id,))
    assert client.get("/api/v1/perfil", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_onboarding_is_atomic(repository):
    client = TestClient(create_app(Accounts(repository, ArgonPasswords()), Profiles(repository)))
    credentials = {"correo": "perfil@example.com", "contrasena": "contraseña-segura-123"}
    client.post("/api/v1/auth/registro", json=credentials)
    token = client.post("/api/v1/auth/login", json=credentials).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    profile = {"nombre": "Ana", "apellido": "Prueba", "fecha_nacimiento": "2000-01-01", "identidad_genero": "mujer",
               "intereses": [1, 2], "preferencia_genero": "todos", "edad_minima": 24, "edad_maxima": 38, "cuenta_completada": True}
    assert client.put("/api/v1/perfil", headers=headers, json={**profile, "intereses": [1]}).status_code == 422
    saved = client.put("/api/v1/perfil", headers=headers, json=profile)
    assert saved.status_code == 200
    assert saved.json()["cuenta_completada"] == 1
    assert len(saved.json()["intereses"]) == 2
    assert saved.json()["edad_minima"] == 24
    assert client.put("/api/v1/perfil", headers=headers, json={**profile, "nombre": "Cambio", "intereses": [1, 99999]}).status_code == 422
    assert client.get("/api/v1/perfil", headers=headers).json()["nombre"] == "Ana"
