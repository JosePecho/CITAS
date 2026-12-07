# Descubrimiento y conversaciones reales

Todos estos endpoints requieren `Authorization: Bearer <token>`. El actor siempre
sale de la sesión. Android usa `ApiDatingRepository`; `DemoDatingRepository` ya
no se instancia en `AppContainer`.

| Método | Ruta | Datos |
|---|---|---|
| GET | `/api/v1/descubrir` | `limite` (1–100), `despues` (ID de cursor); `radio_km` se acepta por compatibilidad pero no filtra |
| POST | `/api/v1/perfiles/{id}/reaccion` | `tipo_accion`: `like` o `dislike` |
| GET | `/api/v1/matches` | Parejas propias visibles |
| GET | `/api/v1/matches/{id}/mensajes` | `despues`, `limite` |
| POST | `/api/v1/matches/{id}/mensajes` | `contenido`, 1–2000 caracteres |
| POST | `/api/v1/matches/{id}/cerrar` | Cierra sin borrar el historial |
| POST | `/api/v1/matches/{id}/bloquear` | Bloquea al otro participante y cierra el match |

Descubrir devuelve `perfiles`, `siguiente`, `ubicacion_disponible` y
`perfil_pendiente`. Cada tarjeta contiene nombre, edad actual, ciudad, biografía,
intereses y distancia opcional. Excluye al actor, cuentas inactivas/eliminadas,
perfiles incompletos, bloqueos en ambas direcciones y perfiles ya reaccionados.
Se muestran todas las personas adultas, independientemente de las preferencias
guardadas de edad y género. Se conserva la validación de mayoría de edad.

Con ubicación del actor, calcula la distancia cuando el candidato también tiene
coordenadas, sin limitar el radio. Se incluyen perfiles sin ubicación con distancia
nula. Sin ubicación del actor devuelve distancia nula, sin simular kilómetros.
No expone correo, apellido, fecha de nacimiento ni coordenadas de otra persona.

Dos likes positivos crean un único match y conversación. Likes, mensajes,
cierre y bloqueo bloquean las dos filas de usuarios en orden ascendente antes
de autorizar y escribir. No se reactiva un match cerrado mediante un like común.
Solo participantes consultan o envían mensajes; bloqueos ocultan el chat en
ambas direcciones. Mensajes eliminados no exponen su contenido.

Android muestra tarjetas en `HorizontalPager`, con desplazamiento lateral para
recorrer perfiles y botones para reaccionar. Actualiza al abrir Inicio, cada 30
segundos y mediante **Actualizar**. El chat consulta el historial cada tres segundos.
No se insertan perfiles demo en `lumbre_db` cuando no hay resultados.

Las fotos externas y sus URLs temporales siguen pendientes. Sin foto, la tarjeta
usa un marcador con el nombre. El mapa ficticio se sustituyó por una lista de
personas y distancias del servidor. Los guardados son marcadores de la sesión
local, no perfiles ficticios. Pagos y OAuth siguen pendientes.

## Pruebas

```powershell
$env:LUMBRE_TEST_MARIADB = '1'
$env:LUMBRE_DB_USER = 'root'
.\.venv\Scripts\python.exe -m pytest -q
# Prueba de deslizamiento lateral en emulator-5554, con BD temporal y puerto 8001:
$env:LUMBRE_TEST_ANDROID = '1'
.\.venv\Scripts\python.exe -m pytest -q tests/test_android_discovery.py
```

La prueba Android usa exclusivamente un emulador y una BD UUID que se elimina al
finalizar. Comprueba perfiles/ciudad del servidor, ambos gestos laterales y la
persistencia del like. No cambia la cuenta del celular físico.
