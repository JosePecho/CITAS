"""Recorrido Android -> HTTP -> MariaDB. Solo crea y borra su cuenta UUID."""
from pathlib import Path
import argparse
import re
import subprocess
import time
import uuid
import xml.etree.ElementTree as ET
import pymysql
from argon2 import PasswordHasher

parser = argparse.ArgumentParser()
parser.add_argument("--serial", default="emulator-5554")
parser.add_argument("--url", default="http://10.0.2.2:8000")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
adb = Path.home() / "AppData/Local/Android/Sdk/platform-tools/adb.exe"
email = "android-" + uuid.uuid4().hex + "@example.com"
password = uuid.uuid4().hex

def execute(*command):
    return subprocess.check_output([str(adb), "-s", args.serial, *command], timeout=45)

def nodes():
    execute("shell", "uiautomator", "dump", "--compressed", "/sdcard/lumbre-api.xml")
    return list(ET.fromstring(execute("shell", "cat", "/sdcard/lumbre-api.xml")).iter("node"))

def find(label, field=False):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        for node in nodes():
            if field:
                if node.get("class") == "android.widget.EditText" and any(
                    child.get("text") == label or child.get("content-desc") == label for child in node.iter("node")
                ):
                    return node
            elif node.get("text") == label or node.get("content-desc") == label:
                return node
        time.sleep(0.4)
    raise AssertionError("No se encontró: " + label)

def tap(label, field=False):
    node = find(label, field)
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.get("bounds")))
    execute("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))

def write(label, text, clear=False):
    tap(label, True)
    if clear:
        execute("shell", "input", "keyevent", "123", *(["67"] * 80))
    execute("shell", "input", "text", text)
    execute("shell", "input", "keyevent", "KEYCODE_BACK")

config = dict(line.split("=", 1) for line in (root.parent / "BACKEND_POS/.env").read_text().splitlines() if line and not line.startswith("#"))
connection = pymysql.connect(host=config["LUMBRE_DB_HOST"], port=int(config["LUMBRE_DB_PORT"]),
    user=config["LUMBRE_DB_USER"], password=config["LUMBRE_DB_PASSWORD"], database=config["LUMBRE_DB_NAME"],
    charset="utf8mb4", autocommit=True)
try:
    execute("install", "-r", str(root / "app/build/outputs/apk/debug/app-debug.apk"))
    execute("shell", "am", "force-stop", "pe.lumbre.citas")
    execute("shell", "am", "start", "-W", "-n", "pe.lumbre.citas/.MainActivity")
    tap("Crear cuenta")
    write("Correo", email)
    write("Contraseña", password)
    write("Dirección del backend", args.url, clear=True)
    tap("Registrarme")
    find("Paso 1 de 6")
    with connection.cursor() as cursor:
        cursor.execute("SELECT a.contrasena_hash FROM identidades_auth a JOIN usuarios u ON u.id=a.usuario_id WHERE u.correo_electronico=%s", (email,))
        assert PasswordHasher().verify(cursor.fetchone()[0], password)
    print("OK: registro desde Android y contraseña verificada", flush=True)
    tap("Siguiente")
    write("Nombre", "Ana")
    write("Apellido", "Integracion")
    tap("Siguiente")
    write("Fecha de nacimiento", "2000-01-01")
    tap("Mujer")
    tap("Siguiente")
    tap("Café")
    tap("Cine")
    tap("Siguiente")
    tap("Siguiente")
    tap("Finalizar")
    find("Descubrir")
    with connection.cursor() as cursor:
        cursor.execute("SELECT u.id,u.cuenta_completada,p.nombre,p.fecha_nacimiento FROM usuarios u JOIN perfiles p ON p.usuario_id=u.id WHERE u.correo_electronico=%s", (email,))
        row = cursor.fetchone()
        assert row and row[1] == 1 and row[2] == "Ana" and str(row[3]) == "2000-01-01", row
        cursor.execute("SELECT COUNT(*) FROM usuario_intereses WHERE usuario_id=%s", (row[0],))
        assert cursor.fetchone()[0] == 2
    print("OK: perfil e intereses persistidos", flush=True)
    execute("shell", "am", "force-stop", "pe.lumbre.citas")
    execute("shell", "am", "start", "-W", "-n", "pe.lumbre.citas/.MainActivity")
    tap("Iniciar sesión")
    write("Correo", email)
    write("Contraseña", password)
    tap("Entrar")
    find("Descubrir")
    tap("Perfil")
    expected_age = __import__("datetime").date.today().year - 2000
    find(f"Ana, {expected_age}")
    print("OK: registro Android, perfil/intereses persistidos en MariaDB y login tras reinicio")
finally:
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM usuarios WHERE correo_electronico=%s", (email,))
    connection.close()
