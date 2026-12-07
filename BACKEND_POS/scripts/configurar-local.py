"""Prepara credenciales locales sin imprimir ni versionar la contraseña."""
from pathlib import Path
import secrets
import pymysql

root = Path(__file__).resolve().parents[1]
destination = root / ".env"
if destination.exists():
    raise SystemExit("Ya existe .env; se conserva la configuración")

password = secrets.token_urlsafe(36)
connection = pymysql.connect(host="127.0.0.1", user="root", charset="utf8mb4", autocommit=True)
try:
    with connection.cursor() as cursor:
        cursor.execute("CREATE USER IF NOT EXISTS 'lumbre_app'@'127.0.0.1' IDENTIFIED BY %s", (password,))
        cursor.execute("ALTER USER 'lumbre_app'@'127.0.0.1' IDENTIFIED BY %s", (password,))
        cursor.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON lumbre_db.* TO 'lumbre_app'@'127.0.0.1'")
    destination.write_text(
        "LUMBRE_DB_HOST=127.0.0.1\nLUMBRE_DB_PORT=3306\nLUMBRE_DB_NAME=lumbre_db\n"
        f"LUMBRE_DB_USER=lumbre_app\nLUMBRE_DB_PASSWORD={password}\nLUMBRE_SESSION_HOURS=24\n",
        encoding="utf-8",
    )
finally:
    connection.close()
print("Conexión local configurada con usuario lumbre_app y permisos de datos")
