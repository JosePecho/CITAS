"""Prueba optativa de gestos y datos HTTP en un emulador con BD aislada."""
from datetime import date
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

import pytest
from lumbre.domain.models import Profile
from lumbre.infrastructure.security import ArgonPasswords
from test_mariadb_http import repository


def test_android_swipes_database_profiles(repository):
    if os.getenv("LUMBRE_TEST_ANDROID") != "1":
        pytest.skip("Activar LUMBRE_TEST_ANDROID=1 y un emulador")
    root = Path(__file__).parents[2]
    adb = Path.home() / "AppData/Local/Android/Sdk/platform-tools/adb.exe"
    serial = "emulator-5554"
    password = "discovery-test-12345"
    own = repository.create_account("android@example.com", ArgonPasswords().hash(password))
    people = [own]
    for index in range(2):
        people.append(repository.create_account(f"candidate{index}@example.com", "not-a-login-hash"))
    for index, person in enumerate(people):
        repository.save_profile(person.id, Profile(["Yo", "Perfil Uno BD", "Perfil Dos BD"][index], "Prueba", date(2000, 1, 1), "mujer", "Ciudad BD", "Biografía desde MariaDB", (1, 2), "todos", 18, 120, True))
    environment = os.environ.copy()
    environment.update({"LUMBRE_DB_NAME": repository.config.database, "LUMBRE_DB_USER": repository.config.user,
                        "LUMBRE_DB_PASSWORD": repository.config.password, "LUMBRE_DB_HOST": repository.config.host})
    log_path = root / "APP_CITAS/.tools/discovery-test.log"
    log_file = log_path.open("w", encoding="utf-8")
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "lumbre.main:build_app", "--factory", "--host", "127.0.0.1", "--port", "8001"],
                               env=environment, stdout=log_file, stderr=log_file)

    def execute(*command):
        return subprocess.check_output([str(adb), "-s", serial, *command], timeout=30)

    def nodes():
        execute("shell", "uiautomator", "dump", "--compressed", "/sdcard/lumbre-swipe.xml")
        return list(ET.fromstring(execute("shell", "cat", "/sdcard/lumbre-swipe.xml")).iter("node"))

    def find(label, field=False):
        deadline = time.monotonic()+25
        while time.monotonic() < deadline:
            try:
                for node in nodes():
                    if field:
                        if node.get("class") == "android.widget.EditText" and any(child.get("text") == label or child.get("content-desc") == label for child in node.iter("node")):
                            return node
                    elif node.get("text") == label:
                        return node
            except ET.ParseError:
                pass
            time.sleep(.3)
        raise AssertionError("No se encontró " + label)

    def tap(label, field=False):
        node = find(label, field)
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.get("bounds")))
        execute("shell", "input", "tap", str((x1+x2)//2), str((y1+y2)//2))

    try:
        for _ in range(50):
            try:
                urllib.request.urlopen("http://127.0.0.1:8001/health", timeout=1).close()
                break
            except OSError:
                time.sleep(.2)
        else:
            raise AssertionError("No arrancó la API temporal")
        execute("install", "-r", str(root / "APP_CITAS/app/build/outputs/apk/debug/app-debug.apk"))
        execute("shell", "am", "force-stop", "pe.lumbre.citas")
        execute("shell", "am", "start", "-W", "-n", "pe.lumbre.citas/.MainActivity", "--es", "backend_url", "http://10.0.2.2:8001")
        tap("Iniciar sesión")
        for label, text in [("Correo", "android@example.com"), ("Contraseña", password)]:
            tap(label, True)
            time.sleep(.5)
            execute("shell", "input", "text", text)
            time.sleep(.3)
            execute("shell", "input", "keyevent", "KEYCODE_BACK")
            field = find(label, True)
            assert len(field.get("text", "")) == len(text), f"No se completó el campo {label}"
        tap("Entrar")
        age = date.today().year - 2000
        find(f"Perfil Uno BD, {age}")
        find("Ciudad BD · Con intención")
        execute("shell", "input", "swipe", "930", "1000", "150", "1000", "400")
        find(f"Perfil Dos BD, {age}")
        execute("shell", "input", "swipe", "150", "1000", "930", "1000", "400")
        find("No hay perfiles nuevos disponibles")
        tap("Actualizar")
        find("No hay perfiles nuevos disponibles")
        with repository.transaction() as cursor:
            cursor.execute("SELECT tipo_accion FROM chispas WHERE usuario_emisor_id=%s AND usuario_receptor_id=%s", (own.id, people[1].id))
            assert cursor.fetchone()["tipo_accion"] == "dislike"
            cursor.execute("SELECT tipo_accion FROM chispas WHERE usuario_emisor_id=%s AND usuario_receptor_id=%s", (own.id, people[2].id))
            assert cursor.fetchone()["tipo_accion"] == "like"
    except Exception:
        print(log_path.read_text(encoding="utf-8"))
        raise
    finally:
        execute("shell", "am", "force-stop", "pe.lumbre.citas")
        process.terminate()
        process.wait(timeout=10)
        log_file.close()
