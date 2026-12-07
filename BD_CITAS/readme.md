# Base de datos de citas — MariaDB

Conexión verificada: localhost (127.0.0.1), puerto 3306, base lumbre_db,
usuario root, contraseña vacía. Instalación: C:\xampp2; MariaDB 10.4.32.

## Iniciar e importar

Desde BD_CITAS:
powershell -NoProfile -ExecutionPolicy Bypass -File .\levantar-local.ps1

El script inicia el servidor si el puerto está libre, crea un respaldo si la base
existe e importa tablas.sql, integridad.sql, migraciones pendientes y reglas.sql.
Admite -XamppPath, -Puerto, -Usuario y -SolicitarClave.
El proceso no se inicia automáticamente con Windows.
La importación conserva las tablas y no duplica los intereses.
Las versiones aplicadas se registran en esquema_migraciones. Los respaldos se guardan
en respaldos/ y están excluidos de Git. No importar solo tablas.sql: es el esquema
base antiguo, y requiere la migración 002 y las reglas para completar la instalación.
DDL no es transaccional: ante fallo, detener la aplicación y conservar el respaldo.

## Correcciones

19 tablas InnoDB (incluyendo control de migraciones) y tres vistas. Se mantienen
las restricciones originales y se añaden identidades vinculadas, sesiones y tokens
de cuenta, matches, bloqueos, reportes, pagos y eventos de pago idempotentes.
Edades adultas, filtros ordenados, radio positivo, coordenadas válidas y
porcentaje de perfil entre 0 y 100.
Seis posiciones únicas de fotos y como máximo una principal por usuario.
Sin interacciones consigo mismo; conversación única aunque se invierta la pareja.
Participantes inmutables y remitentes validados al insertar o modificar mensajes.
Mensajes no vacíos, vencimiento posterior al inicio e índices de consulta.

## Mejoras funcionales

Fecha de nacimiento validada, edad calculada en perfiles_actuales y última actividad
actualizada explícitamente. Preferencias normalizadas a hombre, mujer, no_binario,
ambos (mujer/hombre) y todos. Fotos con clave de almacenamiento y moderación.
Matches independientes y chats vinculados a likes mutuos. Bloquear o deshacer el
match impide nuevos mensajes. Edición, eliminación lógica, adjuntos y fechas de
entrega/lectura. Vista previa del último mensaje mantenida mediante triggers.
Premium calculado en usuarios_premium según vigencia; pagos y eventos únicos.
Verificación de contactos, sesiones, recuperación y eliminación lógica de cuentas.
Reportes y pagos conservados con referencias nulas tras eliminación física.

Los campos antiguos edad, es_match, es_premium y autenticación de usuarios quedan
por compatibilidad: el backend debe usar las fuentes nuevas indicadas en
[contrato-backend.md](contrato-backend.md). No se inventan fechas de nacimiento;
perfiles antiguos deben completarlas. Chats antiguos sin likes mutuos demostrables
se conservan, pero no admiten nuevos mensajes. Fotos existentes quedan pendientes
de moderación. Ciudad y coordenadas continúan representando la ubicación.

La base prepara los flujos; el backend aún debe implementar autorización por actor,
envío de correo/SMS, validación OAuth, almacenamiento, moderación, proveedor de pagos,
webhooks, descubrimiento y política de retención. El contrato documenta cada flujo
y el bloqueo transaccional necesario para operaciones concurrentes.

## Verificación

Ejecutar desde BD_CITAS:

```powershell
python .\verificar.py
```

Usa Python estándar y el cliente MariaDB; crea dos bases temporales con nombres UUID
y las elimina al terminar. Prueba instalación nueva y migración de datos antiguos,
reinstalación de reglas, edades, matches, chat, bloqueos, mensajes, fotos, identidades,
sesiones, premium, pagos/eventos duplicados, eliminación y conservación de registros.
No introduce usuarios de prueba en lumbre_db. Validado en MariaDB 10.4.32.
La reejecución del arranque también se verificó. La base local mantiene cero usuarios
y nueve intereses iniciales.

Referencia: https://mariadb.com/docs/server/reference/sql-statements/data-definition/constraint
Migraciones: https://mariadb.com/docs/server/reference/sql-statements/data-definition/alter/alter-table
