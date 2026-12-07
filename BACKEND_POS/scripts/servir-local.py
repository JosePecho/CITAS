from pathlib import Path
import argparse
import os

import uvicorn

parser = argparse.ArgumentParser()
parser.add_argument("--host", default="0.0.0.0")
parser.add_argument("--port", default=8000, type=int)
args = parser.parse_args()
# Approval is confined to this local development runner, never enabled by the API.
if args.host in ('127.0.0.1', 'localhost'):
    os.environ.setdefault('LUMBRE_LOCAL_PHOTO_APPROVAL', '1')
config = Path(__file__).resolve().parents[1] / ".env"
if config.exists():
    for line in config.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key, value)

from lumbre.infrastructure.mariadb import DatabaseConfig, MariaRepository
repository = MariaRepository(DatabaseConfig.from_environment())
with repository.transaction() as cursor:
    cursor.execute("SELECT version FROM esquema_migraciones WHERE version='002_funcionalidad'")
    if cursor.fetchone() is None:
        raise SystemExit("Instalar la migración 002 antes de iniciar")
print("MariaDB conectada; iniciando API")
uvicorn.run("lumbre.main:build_app", factory=True, host=args.host, port=args.port)
