# Backend Lumbre — Python y Clean Architecture

Backend inicial con FastAPI y MariaDB, compatible con el esquema y reglas de
`../BD_CITAS/contrato-backend.md`. El frontend Android todavía usa sus repositorios
con la API para registro, login, perfil, descubrimiento, chispas y chat.
Ver `../APP_CITAS/CONECTAR-CELULAR.md` para instalación en un celular.

## Capas y dependencias

```text
src/lumbre/
  domain/          Entidades y validaciones; solo biblioteca estándar.
  application/     Casos de uso y puertos Repository/Passwords.
  infrastructure/  Adaptadores MariaDB y Argon2id.
  presentation/    Rutas HTTP, DTO y traducción de errores.
  main.py          Composición e inyección de dependencias.
```

Dominio no depende de otras capas. Aplicación depende del dominio y define los
contratos que implementa infraestructura. HTTP llama a casos de uso; no ejecuta
SQL. `main.py` conecta los adaptadores, que pueden sustituirse sin cambiar las
reglas de negocio. Una prueba verifica la dirección de las dependencias.

## Instalación y ejecución (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
# Primero instalar la BD siguiendo ../BD_CITAS/readme.md.
$env:LUMBRE_DB_HOST = '127.0.0.1'
$env:LUMBRE_DB_NAME = 'lumbre_db'
$env:LUMBRE_DB_USER = 'lumbre_app'
$env:LUMBRE_DB_PASSWORD = 'clave-del-usuario-de-la-bd'
.\.venv\Scripts\python.exe -m uvicorn lumbre.main:build_app --factory --reload
```

Para usar la instalación local heredada puede configurarse explícitamente
`LUMBRE_DB_USER=root` y contraseña vacía. La aplicación no crea usuarios de BD ni
ejecuta migraciones. `.env.example` documenta variables; se configuran en el
proceso, no se carga `.env` automáticamente. `/health` verifica el proceso,
no la conectividad con la base de datos.

Documentación interactiva: http://127.0.0.1:8000/docs.
Contrato OpenAPI generado: http://127.0.0.1:8000/openapi.json.
Emulador Android: http://10.0.2.2:8000.

## API implementada

| Método | Ruta | Función |
|---|---|---|
| POST | `/api/v1/auth/registro` | Alta por correo; cuerpo `correo`, `contrasena` (12–128 caracteres) |
| POST | `/api/v1/auth/login` | Devuelve `access_token`, `token_type`, `expira_en` |
| POST | `/api/v1/auth/logout` | Revoca la sesión actual |
| GET | `/api/v1/perfil` | Perfil propio; 404 cuando todavía no existe |
| PUT | `/api/v1/perfil` | Guarda nombre, apellido, fecha_nacimiento, identidad_genero y ciudad/biografía opcionales |
| GET | `/api/v1/intereses` | Catálogo existente en MariaDB |

Perfil y logout requieren `Authorization: Bearer <access_token>`. El actor sale
siempre de la sesión. Las sesiones vencen a las 24 horas (configurable mediante
`LUMBRE_SESSION_HOURS`, 1–720). Contraseñas Argon2id solo en `identidades_auth`;
sesiones almacenadas como SHA-256 binario. Alta de usuario, identidad y preferencias
en una transacción. Consultas parametrizadas, conexiones en UTC y SQL estricto.
Perfil consulta `edad_actual` y `premium_vigente`; no concede premium. PUT también
acepta `intereses` (IDs), `preferencia_genero`, `edad_minima`, `edad_maxima` y
`cuenta_completada` (requiere al menos dos intereses válidos). Todos los cambios
del onboarding se guardan en una transacción. Errores: 401 sesión/credenciales,
404 perfil ausente, 409 correo duplicado y 422 entrada inválida.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest
# Integración real en MariaDB local: crea y elimina una BD temporal UUID.
$env:LUMBRE_TEST_MARIADB = '1'
$env:LUMBRE_DB_USER = 'root'
$env:LUMBRE_DB_PASSWORD = ''
.\.venv\Scripts\python.exe -m pytest
```

La integración usa el cliente `C:\xampp2\mysql\bin\mysql.exe`; puede cambiarse con
`LUMBRE_TEST_MYSQL_CLIENT`. No inserta datos en `lumbre_db`.

## Alcance pendiente

Descubrimiento, likes/matches, chat y bloqueos están implementados y documentados
en [DESCUBRIMIENTO.md](DESCUBRIMIENTO.md). Quedan pendientes reportes, fotos,
teléfono/SMS, OAuth, recuperación,
pagos y moderación todavía no tienen endpoints. Deben implementarse como casos
de uso y adaptadores respetando el contrato existente. Antes de exponer login
públicamente debe incorporarse limitación de intentos compartida entre instancias.
