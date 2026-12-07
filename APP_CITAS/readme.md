# Lumbre · Android con Kotlin

Registro, login, perfil, descubrimiento, chispas y chat se conectan a Python/MariaDB. Instrucciones de conexión
por Wi-Fi, USB o emulador en [CONECTAR-CELULAR.md](CONECTAR-CELULAR.md).
Descubrir permite deslizar tarjetas a ambos lados. Los datos proceden del servidor;
la app ya no instancia el repositorio demo. El contrato y las pruebas actuales
están en [DESCUBRIMIENTO.md](../BACKEND_POS/DESCUBRIMIENTO.md).

Proyecto nativo Android con Jetpack Compose, Material 3, MVVM y Clean Architecture.
Android 8.0+ (API 26), compile/target SDK 36, JDK 17, Kotlin 2.2.21,
AGP 8.13.2 y Gradle 8.13. Las versiones están fijadas en `gradle/libs.versions.toml`.

## Abrir y compilar

Abrir esta carpeta en Android Studio. Configurar Gradle JDK a Java 17; en este
equipo se preparó un JDK local en `.tools/jdk-*/`. El SDK local está registrado en
`local.properties`, excluido de Git. No se modificó el Java del sistema.

Para preparar las herramientas en otro equipo Windows con Python 3.10+:

```powershell
python .\scripts\preparar.py
```

Descarga JDK 17 de Eclipse Temurin, SDK Android 36 de Google y los archivos oficiales
del Gradle Wrapper. Verifica los checksums publicados del JDK y SDK. Necesita conexión
a Internet; el SDK debe tener Build Tools 36.0.0 y las licencias de Android aceptadas
mediante Android Studio. No confirmar archivos `.tools/` ni `local.properties` en Git.

Compilar APK, ejecutar pruebas y Android Lint:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\compilar.ps1
```

Con Java 17 ya configurado también se puede usar el wrapper directamente:

```powershell
.\gradlew.bat :app:assembleDebug :domain:test :data:test :app:lintDebug
```

APK: `app/build/outputs/apk/debug/app-debug.apk`. Ejecutar desde Android Studio en
un emulador o dispositivo Android 8.0 o posterior. No hace falta MariaDB para la demo.

## Arquitectura

```mermaid
flowchart LR
    APP[app: Compose y ViewModel] --> DOMAIN[domain: modelos, contratos y casos de uso]
    DATA[data: implementaciones de repositorios] --> DOMAIN
    DI[app: AppContainer] --> DATA
    DI --> DOMAIN
```

- `domain`: Kotlin/JVM puro; no depende de Android ni del módulo data. Define
  modelos, interfaz `DatingRepository` y casos de uso. Valida mensajes antes de enviarlos.
- `data`: Kotlin/JVM; implementa el contrato del dominio. La implementación demo
  usa StateFlow y Mutex para mantener perfiles, matches y conversaciones consistentes.
- `app`: presentación Compose, ViewModel, estados inmutables, errores, carga,
  navegación y tema claro/oscuro. Recoge flujos con el ciclo de vida de Android.
- `AppContainer`: inyección de dependencias por constructor, centralizada sin
  procesadores de anotaciones. MainActivity compone las dependencias; las pantallas
  no acceden directamente al repositorio. Se puede sustituir por Hilt cuando crezca la app.

## Diseño basado en el prototipo

Versión 0.2.0: interfaz reconstruida a partir de las doce capturas de la carpeta
CITAS. Fondo azul oscuro, coral #FF365F, tipografía Poppins y componentes propios
con iconos vectoriales. La licencia de Poppins está en `licenses/Poppins-OFL.txt`.
No se reproduce el marco de iPhone: la app utiliza los márgenes nativos de Android.

Incluye bienvenida, acceso a demo y registro en seis pasos: contacto, nombre,
fecha de nacimiento/género, biografía/intereses, preferencias y fotos. Los campos se validan desde
el dominio. Las fotos se seleccionan con Photo Picker o una aplicación de cámara
mediante FileProvider. No se solicitan permisos amplios de galería ni cámara.
El registro por correo crea una cuenta real en el backend. El perfil, los intereses
y las preferencias se guardan en MariaDB y se recuperan al iniciar sesión.

Cinco secciones: Descubrir, Mapa, Chispas, Chat y Perfil. Descubrir muestra tarjetas
del servidor con desplazamiento horizontal. La sección Mapa muestra personas y
distancias registradas, sin posiciones ficticias. Chispas muestra matches mutuos de MariaDB;
los paneles de Lumbre+ son vistas previas sin cobros ni desbloqueos reales. Google,
Apple todavía no están integrados. El inicio de sesión por correo utiliza la API.

Los likes, matches, conversaciones y mensajes se guardan en MariaDB. Abrir un chat,
enviar mensajes, cerrar un match o bloquear un perfil utiliza endpoints autenticados.
Los chats conservan su historial separado. Bloquear/cerrar impide enviar mensajes.
El perfil propio sobrevive al reinicio en MariaDB; se recupera con login.
Las fotos aún no se suben y su selección se mantiene durante la sesión actual.
No hay respuestas automáticas que simulen personas reales.

## Conectar el backend real

La app accede a MariaDB a través del backend Python en `../BACKEND_POS`.
`ApiProfileRepository` implementa `ProfileRepository` y `AccountRepository` con
HTTP; `AppContainer` conecta el adaptador con los casos de uso.
El contrato HTTP generado está en `/openapi.json` y la documentación en `/docs`.

`ApiDatingRepository` implementa `DatingRepository` con HTTP y mapeadores a modelos
del dominio. `AppContainer` inyecta un `ApiClient` compartido. La autoridad
para likes mutuos, bloqueos y premium debe permanecer en el servidor. La app ya
tiene INTERNET y permite HTTP de red local exclusivamente en el APK debug.

`ProfileRepository`, `ObserveOwnProfile`, `SaveOwnProfile` y `ValidateOnboardingStep`
separan la edición del perfil de Compose. El token se conserva solo en memoria;
la contraseña no se persiste. El módulo data utiliza JSON de Android mediante
dependencia compileOnly, manteniendo el dominio independiente de Android.
Quedan pendientes verificación, fotos, reportes, notificaciones y pago según
`../BD_CITAS/contrato-backend.md`. Esta entrega es la base Android ejecutable;
no incluye una aplicación de citas de producción ni cobros reales.

## Pruebas

`domain`: rechazo de mensajes vacíos/largos, normalización y longitud límite;
validación de los seis pasos, mayoría de edad, intereses, preferencias y fotos.
`data`: likes mutuos/unilaterales, pasar perfiles, evitar matches duplicados,
aislamiento del chat, bloqueo y cierre conservando historial; persistencia del perfil.
Reportes HTML en `domain/build/reports/tests/test/`, `data/build/reports/tests/test/`
y `app/build/reports/lint-results-debug.html`.

Con un emulador iniciado y el APK compilado, la prueba de Descubrir instala el APK,
usa una BD temporal, comprueba deslizamientos en ambos sentidos y guarda un like:

```powershell
cd ..\BACKEND_POS
$env:LUMBRE_TEST_MARIADB = '1'
$env:LUMBRE_TEST_ANDROID = '1'
$env:LUMBRE_DB_USER = 'root'
.\.venv\Scripts\python.exe -m pytest -q tests/test_android_discovery.py
```

Para registro y perfil reales usar `scripts/probar-api.py`, como se indica en
`CONECTAR-CELULAR.md`; crea una cuenta temporal y verifica MariaDB tras reiniciar.
`scripts/probar-emulador.py` corresponde al prototipo demo antiguo.

Referencias: [arquitectura Android](https://developer.android.com/topic/architecture),
[configuración de Compose](https://developer.android.com/develop/ui/compose/setup-compose-dependencies-and-compiler),
[compatibilidad de Gradle/Kotlin](https://kotlinlang.org/docs/gradle-configure-project.html).
