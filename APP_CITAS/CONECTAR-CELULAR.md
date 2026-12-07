# Celular → API → MariaDB

## Conexión USB actual

Ejecutar `powershell -NoProfile -ExecutionPolicy Bypass -File .\conectar-usb.ps1`
desde `APP_CITAS`. Inicia el backend cuando está apagado, instala y abre la app
y deja un vigilante oculto para restaurar el túnel al reconectar el cable.
El vigilante se ejecuta durante esta sesión de Windows; después de reiniciar
la PC, ejecutar otra vez el comando.

El backend usa el puerto **8001 de la PC** para evitar conflictos con otros
proyectos. El celular usa **http://127.0.0.1:8000**, redirigido por USB a 8001.
El APK debug utiliza esta dirección automáticamente y migra la antigua IP
`192.168.11.21`; conserva direcciones personalizadas. No cambia contraseñas ni
datos del usuario. El servidor, la PC y el cable USB deben seguir disponibles.

`reconectar-usb.ps1` verifica la API y el túnel sin requerir `curl` en el celular.
Los scripts admiten `-PuertoBackend` si se necesita usar otro puerto de la PC.
`BACKEND_POS\reiniciar-local.ps1` admite `-Puerto` y usa 8001 por defecto.
Las instrucciones antiguas de Wi-Fi que siguen requieren configurar el servidor
para escuchar en la red; el inicio USB actual escucha solamente en localhost.

El APK debug conecta registro, login y perfil (incluyendo fecha de nacimiento,
intereses y preferencias), Descubrir, matches y chat al backend Python.
`ApiDatingRepository` lee y guarda los datos en MariaDB. Descubrir se recorre
con deslizamiento lateral: derecha guarda like e izquierda dislike. Un perfil
reaccionado no vuelve a Descubrir, aunque se actualice o reinicie la app.
Las fotos se suben al guardar el perfil; la primera aparece también en Descubrir,
Personas, Chispas y Chat. Fotos guardadas antes de esta versión deben seleccionarse
otra vez. El servidor local conserva archivos en `BACKEND_POS/.media`, fuera de Git.

## Iniciar la PC

Desde `CITAS`, con MariaDB instalado en `C:\xampp2`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\BD_CITAS\levantar-local.ps1
cd BACKEND_POS
# Solo la primera vez; crea un usuario de datos y .env local excluido de Git.
.\.venv\Scripts\python.exe .\scripts\configurar-local.py
.\.venv\Scripts\python.exe .\scripts\servir-local.py
```

El servidor comprueba MariaDB y la migración antes de escuchar en puerto 8000.
Se mantiene abierto mientras se use la app. La BD queda en localhost y el
celular accede exclusivamente a la API. Credenciales de BD nunca van en el APK.

## Instalar y conectar

APK: `app/build/outputs/apk/debug/app-debug.apk`.
Al crear cuenta o iniciar sesión, el APK debug permite editar **Dirección del backend**.

| Conexión | Dirección en la app |
|---|---|
| Celular en la misma red | `http://192.168.11.21:8000` (IP actual de esta PC) |
| Emulador Android | `http://10.0.2.2:8000` |
| USB con adb reverse | `http://127.0.0.1:8000` |

Para Wi-Fi, abrir `http://192.168.11.21:8000/health` en el navegador del celular:
debe devolver `{"status":"ok"}`. Si cambia la IP de la PC, cambiarla en la app.
La red debe permitir comunicación entre dispositivos. Si Windows bloquea el
puerto, ejecutar como administrador una regla limitada a la red local:

```powershell
New-NetFirewallRule -DisplayName 'Lumbre API local 8000' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8000 -RemoteAddress LocalSubnet -Profile Any
```

Para USB, habilitar depuración USB, conectar y aceptar la autorización en el celular:

La conexión completa, incluyendo instalación y dirección de la app, puede repetirse
con `powershell -NoProfile -ExecutionPolicy Bypass -File .\conectar-usb.ps1`.
Repetirla después de desconectar el USB o reiniciar el celular.

Si la app ya está instalada, restaurar el túnel sin reinstalar ni cerrar la sesión:
`powershell -NoProfile -ExecutionPolicy Bypass -File .\reconectar-usb.ps1`.
El túnel también se pierde cuando se reinicia el servidor adb.

```powershell
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
& $adb devices -l
& $adb -d install -r .\app\build\outputs\apk\debug\app-debug.apk
& $adb -d reverse tcp:8000 tcp:8000
```

## Usar la app

Crear cuenta con correo y contraseña de 12–128 caracteres. Completar el perfil
con nacimiento `AAAA-MM-DD` y al menos dos intereses del catálogo. Finalizar envía
los datos en una sola transacción. Al cerrar y volver a abrir la app, iniciar
sesión con el mismo correo permite recuperar el perfil del servidor.
El token se conserva solo en memoria; la contraseña no se persiste.

HTTP local está habilitado exclusivamente en debug. Para una versión distribuible
se requiere una URL HTTPS y configurar la dirección del servidor publicado.

## Verificación de extremo a extremo

Con backend activo y emulador iniciado, desde `CITAS`:

```powershell
.\BACKEND_POS\.venv\Scripts\python.exe .\APP_CITAS\scripts\probar-api.py
```

Instala el APK, crea una cuenta UUID desde Android, guarda perfil/intereses,
verifica las filas en MariaDB, reinicia la app y prueba login/recuperación.
Elimina únicamente su cuenta temporal al terminar. No borra los datos de la app.
Admite `--serial` y `--url` para elegir un dispositivo y una dirección.
