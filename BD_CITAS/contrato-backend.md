# Contrato de integracion

## Autenticacion

`POST /api/v1/auth/google`: cuerpo `id_token` Firebase, sin contraseña adicional.
Verifica firma, expiración, audiencia,
emisor, correo verificado y proveedor `google.com`; nunca acepta UID/correo del
cliente. Una identidad Google nueva crea cuenta pendiente de onboarding. Una ya
vinculada conserva su perfil. Un correo verificado por Google vincula automáticamente
la cuenta directa activa que ya utiliza ese correo, conservando perfil y contraseña.
Una identidad Google distinta ya vinculada recibe 409; token inválido recibe 401.
Cuentas eliminadas o suspendidas no se reactivan.
La respuesta de éxito tiene el mismo formato de sesión que `/auth/login`.

`usuarios` conserva el contacto y estado de la cuenta. `identidades_auth` es la
fuente de las credenciales: admite varias identidades Google/Apple/directo por
usuario. Los campos antiguos `proveedor_auth`, `id_proveedor_externo` y
`contrasena_hash` se conservan exclusivamente para compatibilidad; no consultarlos
para autenticar ni mantener dos copias de una contrasena nueva. Para cuentas directas,
la identidad migrada se llama `usuario:<id>`; primero buscar el usuario por correo
o telefono y luego consultar su identidad directa. En altas nuevas insertar usuario
e identidad en una misma transaccion. Para OAuth validar el token con el proveedor
y vincular identidades solo tras autenticar al propietario de la cuenta.

Guardar hashes de contrasena Argon2id o bcrypt, nunca texto. Sesiones y tokens
guardan SHA-256 binario (`BINARY(32)`) de un secreto aleatorio de alta entropia.
Los codigos cortos de SMS requieren HMAC con secreto del servidor y limites de intentos.
No guardar el token real ni registrar secretos en logs. Comprobar expiracion,
revocacion, estado activo y `eliminado_en IS NULL` en cada peticion autenticada.
Consumir tokens mediante UPDATE condicional con `usado_en IS NULL` y `expira_en>NOW()`;
exigir una fila afectada. El destino verificado debe coincidir con el contacto actual.
Recuperar contrasena revoca todas las sesiones en la misma transaccion.

## Perfil y descubrimiento

Enviar `fecha_nacimiento` en altas. El trigger calcula `edad`; consultar
`perfiles_actuales.edad_actual`, no la edad almacenada. Perfiles migrados sin fecha
deben completar el dato antes de participar en descubrimiento. No se inventaron fechas.
Actualizar `ultima_conexion` explicitamente al registrar actividad, no al editar perfil.
`ambos` conserva su significado antiguo (mujer/hombre); `todos` incluye todos los
generos declarados. `no_binario` es un filtro especifico. No inferir identidad cuando
el perfil elige `prefiero_no_decir`.

Excluir cuentas inactivas, eliminadas, bloqueadas en cualquiera de las dos direcciones,
y perfiles incompletos. Aplicar edad, distancia y preferencias a la consulta.
Las fotos de otras cuentas solo se muestran cuando `estado_moderacion='aprobada'`.
Guardar el objeto fuera de la BD con `clave_archivo`; servirlo mediante rutas
autenticadas que comprueban cuenta activa y bloqueos en cada lectura.
Las filas de fotos no almacenan archivos. La moderacion requiere un rol autorizado.
El ejecutor de desarrollo `servir-local.py` permite aprobación automática solamente
al escuchar en localhost; el arranque normal deja las fotos pendientes.

`PUT /api/v1/perfil/fotos` requiere sesión y reemplaza la galería (0–6 elementos).
El cuerpo `{"fotos": [...]}` admite imágenes base64 de hasta 2 MB o rutas
`/fotos/<clave>` que ya pertenecen a esa cuenta. Se valida y recodifica la imagen,
eliminando metadatos. La primera es principal. Las referencias ajenas se rechazan.
`GET /api/v1/fotos/<clave>` requiere sesión; el dueño puede leer sus fotos pendientes.
Perfil propio, Descubrir y matches devuelven `fotos` con rutas relativas al API.
La app guarda cada deslizamiento como like (derecha) o dislike (izquierda).
Descubrir excluye permanentemente ambas acciones, también tras reiniciar la app.

## Likes, matches y chat

`chispas` representa la ultima accion dirigida; `matches` es la fuente de verdad
de la pareja. Insertar el match con IDs ordenados, solo tras dos acciones positivas.
Crear conversacion con `match_id`; la BD rechaza parejas incorrectas o bloqueadas.
Para cambios concurrentes, bloquear las dos filas de usuarios con SELECT FOR UPDATE
en orden ascendente dentro de la misma transaccion (likes, match, bloqueo, deshacer).
Esto evita carreras entre comprobar autorizacion y enviar un mensaje.
Los triggers validan integridad; el backend debe autorizar al actor de cada operacion.

Usar `chispas_actuales.match_vigente`; `chispas.es_match` es legado y no se actualiza.
Deshacer cambia `matches.estado` y mantiene historial; quitar un bloqueo no reactiva
el match. Una reactivacion requiere likes mutuos y accion explicita. Conversaciones
antiguas sin match demostrado quedan conservadas, pero no pueden recibir mensajes.

El remitente siempre se toma de la sesion. Solo el destinatario marca entrega/lectura;
solo el autor edita o elimina su mensaje. Guardar `leido_en` para marcar lectura.
`leido` es compatibilidad. Los adjuntos necesitan `clave_adjunto` y un `contenido`
no vacio como descripcion. Para borrar, establecer `eliminado_en`; la API debe ocultar
contenido y adjuntos de esos mensajes. Los triggers actualizan la vista previa del chat
al insertar, editar o eliminar mensajes. Usar paginacion por `(enviado_en,id)`.

Fotos de chat: `POST /api/v1/matches/{match_id}/imagenes` recibe JSON con `imagen`
en base64 y `contenido` opcional. El servidor normaliza la imagen a JPEG y guarda
un mensaje `tipo='imagen'` con `clave_adjunto` generada. El historial incluye una
ruta relativa `imagen`; `GET /api/v1/matches/{match_id}/mensajes/{message_id}/imagen`
requiere sesión, pertenencia al match y que no exista bloqueo entre participantes ni
el mensaje esté eliminado. Nunca devolver ni aceptar claves de almacenamiento elegidas por el cliente.

Reacciones del chat: `PUT /api/v1/matches/{match_id}/mensajes/{message_id}/reaccion`
recibe `{"reaccion":"❤️"}`, `🙂`, `😠`, `😢` o `null` para quitar la reacción.
Solo los participantes del match pueden reaccionar a mensajes no eliminados mientras
el match esté activo. Se guarda una reacción por usuario y mensaje. El historial y
Firebase publican los conteos y la reacción del usuario autenticado.

## Cobros y suscripciones

`usuarios_premium.premium_vigente` es la fuente de verdad; `usuarios.es_premium` es
legado. Se calcula con el tiempo actual, sin tarea necesaria para vencer el acceso.
Cancelar conserva acceso hasta `fecha_expiracion`; un reembolso o revocacion anticipada
debe poner la suscripcion en `expirada`. Mantener las fechas y estado desde eventos
autenticados del proveedor. Nunca conceder premium por una respuesta del cliente.

Verificar firma del webhook. Insertar `eventos_pago` con ID unico del proveedor.
Procesar evento, pago, suscripcion y marca `procesado_en` en una transaccion; bloquear
la fila del evento y no volver a aplicar eventos procesados. Reintentar pendientes o
errores sin duplicar cargos. Usar la misma `clave_idempotencia` al reintentar un cobro
en el proveedor. Ordenar eventos segun version/fecha del proveedor para que un evento
atrasado no revierta el estado nuevo. Moneda es codigo ISO de tres letras; importes
decimales en unidades mayores. La integracion real requiere credenciales y proveedor.

## Bloqueos, reportes y eliminacion

Bloquear cierra el match y prohibe enviar mensajes en las dos direcciones. El backend
tambien oculta ambos perfiles y el chat. Deshacer bloqueo no borra reportes.
Restringir revision de reportes a moderadores; completar resolucion y resuelto_en.
El autor de un reporte debe salir de la sesion; comprobar que tenga acceso al mensaje
reportado. La BD no conoce roles ni al usuario HTTP que ejecuta una consulta.

Borrado logico: poner `eliminado_en`, estado inactivo y cancelar renovaciones con
el proveedor. Se revocan sesiones/tokens y cierran matches automaticamente. Dejar
de mostrar la cuenta inmediatamente. El backend elimina objetos de almacenamiento
y purga/anonimiza datos personales segun la politica de retencion definida por el producto.
Borrado fisico: cascada de perfiles, identidades, sesiones, fotos, likes, matches y
conversaciones/mensajes. Reportes y pagos se conservan con referencias SET NULL.
Si se necesita conservar mensajes del otro participante, utilizar borrado logico y
anonimizacion en lugar del DELETE fisico. No guardar informacion personal innecesaria
en detalles de reportes o eventos. Definir periodos de retencion antes de produccion.

## Operacion

`POST /api/v1/auth/logout` revoca únicamente la sesión actual (204).
`DELETE /api/v1/cuenta` requiere sesión y elimina lógicamente la cuenta del actor
(204): estado inactivo, `eliminado_en`, revocación de todas las sesiones/tokens y
cierre de matches. Revoca acceso a salas Firebase antes de confirmar la operación.
La cuenta deja de aparecer en descubrimiento, matches y fotos; no puede volver
a iniciar sesión. No admite un ID de usuario proporcionado por el cliente.
La app pide confirmación, conserva la sesión si el servidor rechaza la operación
y limpia perfil, chats y guardados locales solo después de recibir éxito.

Modo SQL estricto y zona horaria UTC en cada conexion. Usar un usuario de BD con
permisos limitados para la app, consultas parametrizadas, limites de intentos y
transacciones. Root sin clave queda solo como configuracion local heredada.
Las migraciones DDL no son atomicas: conservar respaldo y detener el arranque ante
fallos. No ejecutar varios migradores simultaneamente. Probar restauracion del
respaldo antes de desplegar. Cada cambio futuro necesita una nueva version de migracion.
