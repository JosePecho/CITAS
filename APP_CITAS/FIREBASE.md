# Chat con Firebase Realtime Database

Proyecto: `lumbre-b1003`. Paquete Android: `pe.lumbre.citas`.
Base: `https://lumbre-b1003-default-rtdb.firebaseio.com`.
`app/google-services.json` configura Firebase Auth y Database en Android.

## Acceso con Google

Activar Google en Authentication, agregar la huella SHA-1 de la firma Android y
descargar nuevamente `google-services.json` desde Configuración del proyecto →
Tus apps → Android. Reemplazar `app/google-services.json`: debe incluir un cliente
OAuth de tipo 3 (web), además del cliente Android asociado a la firma.
La huella SHA-1 de desarrollo de esta PC es
`4B:9D:89:21:1B:7B:73:45:FE:68:52:A2:33:99:7B:9A:B5:11:8D:0D`.

El botón usa Credential Manager, intercambia la credencial Google con Firebase y
envía el ID token Firebase a `POST /api/v1/auth/google`. El servidor verifica la
firma pública, audiencia `lumbre-b1003`, emisor y proveedor; crea o recupera la
identidad en MariaDB y emite la sesión habitual. No requiere cuenta de servicio
para verificar firmas. Para otro proyecto configurar `LUMBRE_FIREBASE_PROJECT_ID`.
Si ya existe cuenta directa activa con el mismo correo verificado por Google,
la vincula automáticamente sin pedir contraseña ni duplicar perfiles.
Los tokens no se guardan en el
estado de pantalla. Salir revoca la sesión Lumbre y limpia Firebase/Credential Manager.

Prueba del verificador real contra certificados de prueba servidos por Postman:
`postman simulation run postman/simulations/google-auth.sim.yaml --port 4900 --no-history`
desde `BACKEND_POS`. Ejecutar `tests/test_google_auth.py` con
`LUMBRE_TEST_MARIADB=1` y
`LUMBRE_TEST_CERTS_URL=http://127.0.0.1:4900/firebase-certs/certs`.
Usa BD temporal y claves de prueba generadas en memoria. No valida la configuración
OAuth real ni reemplaza la selección de cuenta y consentimiento en el celular.

## Activación del servidor

1. Descargar la cuenta de servicio desde Firebase → Configuración → Cuentas de
   servicio → Generar nueva clave privada. Guardarla únicamente en
   `BACKEND_POS/.secrets/firebase-admin.json`, excluida de Git. No va en el APK.
2. Desde `BACKEND_POS`, instalar `pip install -e '.[test,firebase]'` dentro de `.venv`.
3. Ejecutar `.\.venv\Scripts\python.exe scripts\conectar-firebase.py`.
   Valida el proyecto, publica `firebase/database.rules.json`, aplica la migración
   aditiva 003 y activa Firebase en `.env`. Usa el administrador MariaDB local
   (`LUMBRE_ADMIN_DB_USER` y `LUMBRE_ADMIN_DB_PASSWORD` si difieren de root sin clave).
4. Ejecutar `powershell -NoProfile -ExecutionPolicy Bypass -File reiniciar-local.ps1`.
5. Reabrir el chat en Android. Authentication debe estar inicializado en la consola;
   se usa autenticación con tokens personalizados y no requiere acceso anónimo.

Si el servidor no tiene Firebase activado, el chat conserva la consulta HTTP.
No se deben abrir las reglas para omitir la cuenta de servicio.

## Funcionamiento y permisos

- El backend autentica la sesión y verifica el match antes de emitir un token
  mediante `POST /api/v1/matches/{id}/realtime` (`Cache-Control: no-store`).
- El token autoriza un único match durante dos minutos. Android renueva el acceso
  cada 90 segundos y recibe los cambios con un listener, sin consultas cada tres
  segundos cuando Firebase está activo.
- `rooms/{matchId}/messages/{idCon20Digitos}` contiene los mensajes. Solo los
  participantes pueden leer. Los clientes no escriben mensajes ni miembros.
- El envío conserva la API y su validación. Mensaje y evento pendiente se guardan
  en una transacción SQL. Un trabajador publica en Firebase y reintenta si falla.
  Repetir la publicación conserva los IDs y evita duplicados.
- El bloqueo revoca el acceso en Firebase antes de confirmar la operación SQL.
  Si falla, devuelve 503 y la operación se puede reintentar. La cola no concede
  nuevamente permisos a pares bloqueados.
- MariaDB conserva todo el historial. La vista en tiempo real incluye los últimos
  500 mensajes por conversación; el historial anterior sigue accesible por la API.
- Los perfiles, los matches y la sesión siguen dependiendo del backend actual.

## Pruebas locales

Los emuladores usan exclusivamente el proyecto ficticio `demo-lumbre`:

```powershell
npx --yes --package firebase-tools firebase emulators:start --only database,auth --project demo-lumbre
```

Las pruebas `BACKEND_POS/tests/test_firebase_chat.py` verifican entrega, acceso de
ambos participantes, rechazo de terceros y escrituras de clientes, revocación por
bloqueo y recuperación de mensajes tras una caída. Requieren
`LUMBRE_TEST_MARIADB=1`, `LUMBRE_TEST_FIREBASE=1`, un administrador de MariaDB y las
variables de emulador en `127.0.0.1:9000` y `127.0.0.1:9099`. MariaDB usa una base
temporal que se elimina al terminar. No se prueban contra el proyecto real.
