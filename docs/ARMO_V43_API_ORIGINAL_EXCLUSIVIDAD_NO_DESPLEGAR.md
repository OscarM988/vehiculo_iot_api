# API original :8000 — revisión de exclusividad 4.3 (NO DESPLEGAR)

El diagnóstico de EC2 mostró que `routers/estado.py` y `routers/demos.py` emplean `validar_control`, y este último solo distingue API key/JWT de operador. Esa autenticación no vincula al solicitante con la **asignación comercial actual**, ni con la reserva exclusiva administrada por API 4.3 (:8005).

## Salvaguarda TEMPORAL incluida en esta rama

- Se deniega con **HTTP 423** todo nuevo movimiento del vehículo físico 1 que no corresponda a la combinación **código 13 + nombre DETENER** obtenida del catálogo real.
- `POST /demos/ejecutar` para el vehículo 1 también se deniega antes de crear una tarea.
- La cancelación de DEMO queda accesible, con la autenticación original. DETENER sigue siendo una **solicitud**, jamás confirmación física.
- No borra `vehiculo_1.lock`, no consulta ni cambia RDS 4.3, no concede turnos y no inventa un actor autorizado.

**ADVERTENCIA:** al desplegar este cambio, el Control 4.1 del vehículo 1 no podría enviar movimientos mientras falte el árbitro exclusivo. **No publicar este código como solución final** ni como reemplazo de `WIFI.ino` original. Actualmente el ESP8266 tiene firmware de prueba STOP_ONLY; los motores deben seguir sin alimentación.

## Imprescindible antes de habilitar movimientos

1. Comparar el código de esta rama con **las versiones instaladas** en EC2. Este repositorio puede diferir del servidor.
2. Implementar un único árbitro de turnos autorizado por la **API 4.3**, con identidad verificada, propiedad de la unidad (RDS), revocación inmediata, reserva compartida por las dos API y exclusión frente a invitado.
3. Eliminar el bypass de **X-API-Key general** para acciones sobre la unidad física; una credencial de puente entre servicios no representa el permiso de un comprador.
4. Proteger las suscripciones `/ws/vehiculo/{id}` conforme a roles y propiedad; actualmente la referencia de GitHub no incluye autorización por recurso en la ruta WSS.
5. Verificar el comportamiento real del firmware **WIFI.ino** y de la parada independiente con los motores desacoplados primero y en condiciones físicas supervisadas después. Un acuse de WSS o commit RDS no prueba que el movimiento se detuvo.
6. No liberar **ADMIN-DEMO43** ni rearmar el sistema a partir de la publicación de `DETENER`.

## Alcance de las pruebas

`tests/test_guardia_v43_no_desplegar.py` prueba el modo cerrado y el orden estático de las llamadas. No hay pruebas contra producción, RDS, WSS o hardware. Es una medida defensiva de ensayo, no el contrato final 4.3.
