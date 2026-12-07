# Planes Lumbre

La pantalla **Perfil → Explorar planes** presenta una propuesta de tres planes:

| Plan | Precio mensual de referencia | Ventajas propuestas |
|---|---|---|
| Gratis | S/ 0 | Descubrir, 15 likes diarios y hasta 3 chats activos |
| Plus | S/ 19.90 | Likes y chats ilimitados con matches mutuos |
| Pro | S/ 34.90 | Plus, ver likes recibidos, filtros avanzados y un impulso mensual |

Los precios son provisionales. El resumen permite simular una compra sin pedir
datos bancarios, cobrar ni activar derechos. La cuenta sigue siendo gratuita.
La API actual no aplica cuotas por plan; los límites de Gratis y las ventajas
de Pro son una propuesta visual, no funciones activas.

Para habilitar compras reales se necesita configurar los productos en el
proveedor de facturación y verificar las compras en el servidor. El servidor
deberá mantener la suscripción, su vigencia y los derechos, y aplicar las cuotas
de likes y chats. El cliente no debe otorgar derechos por una selección local.

## Perfiles locales de prueba

El generador permite agregar cuentas ficticias compatibles con las preferencias
de una cuenta existente, sin alterar sus likes, bloqueos o mensajes:

```powershell
cd BACKEND_POS
.\.venv\Scripts\python.exe scripts\crear-perfiles-prueba.py --usuario ID --cantidad 20 --inicio 5
```

`--inicio` identifica el primer índice del lote. Repetir el mismo lote reutiliza
sus cuentas sin duplicarlas. Las biografías indican “Perfil de prueba” y sus
correos usan `example.invalid`. Se conservan las exclusiones normales al descubrir.
