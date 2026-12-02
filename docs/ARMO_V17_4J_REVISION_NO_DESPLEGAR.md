# EXCAVADORA-ARMO V17.4J: canal de parada lógica (revisión)

> **NO FUSIONAR NI DESPLEGAR.** El objetivo final sigue siendo transferir el turno exclusivo entre Comprador2, Comprador3, Comprador4 e invitados desde Administración. Este cambio solo prepara el canal de parada, no realiza esa transferencia.

## Alcance de este PR

- `app/routers/armodevice_stop_43.py`: WebSocket `/ws/armo-dispositivo/1` exclusivamente para el ESP8266. Requiere secreto de dispositivo y activación explícita. Emite `DETENER` con UUID y correlaciona `armo_stop_ack_v1` únicamente con el socket autenticado.
- `app/routers/puente_fisico_43.py`: `/internal/exhibicion43/detener-emergencia` protegido mediante un secreto distinto. Ante ausencia de ACK devuelve fallo. `/internal/exhibicion43/movimiento` devuelve **423**: no se habilita ninguna orden de movimiento.
- `app/main.py`: registra las dos rutas anteriores **solo en esta rama**, sin tocar producción.

## Restricciones de seguridad

- El ESP declara `salidas_ordenadas_apagadas=true` y `confirmacion_fisica=false`. Eso **no prueba** que los motores se detengan ni autoriza cambiar de operador.
- Este PR no libera `ADMIN-DEMO43`, no borra el lock de vehículo 1, no modifica RDS, no concede permisos de comprador o invitado y no carga código en el ESP.
- Sin `ARMO_DEVICE_LINK_ENABLED=1` y `ARMO_BRIDGE_ENABLED=1` con secretos separados y suficientemente largos, el canal privado y el puente deniegan acceso.
- El estado de conexión y de solicitudes pendientes solo vive en memoria: falta diseño de persistencia, reinicio y multi-worker.
- Probar y revisar el proxy WSS/TLS antes de cualquier integración física, **con alimentación de los motores aislada** y parada independiente.

## Por qué está en borrador

Este repositorio público contiene una versión anterior de `vehiculo_iot_api`. Las API reales de EC2 viven en dos directorios: API original en el puerto 8000 y API 4.3 en su propio servicio. No se deben copiar ni publicar las fuentes privadas ni sustituirlas directamente con este PR.

## Para terminar el producto

La transferencia real requiere integrar la API 4.3 y el gateway con la misma política de exclusividad, resolver con seguridad los incidentes `ADMIN-DEMO43`, comprobar parada independiente de los motores y entonces validar turnos de compradores e invitados. **Un ACK WSS nunca es prueba suficiente para liberar la reserva.**

No se incluyen claves, variables de entorno reales, bases de datos ni copias completas de EC2.


## Enrutamiento Caddy constatado en EC2 (1 dic. 2026)

El operador confirmó (inspección **solo lectura**, no Caddyfile completo):

- Caddy: puertos 80/443, proceso en `C:\\Caddy\\caddy.exe`.
- `handle_path /v43/*` → `127.0.0.1:8005` (API 4.3).
- `handle` general → `127.0.0.1:8000` (API original).
- Una regla `path /v43/internal /v43/internal/*` ya está presente, pero el contexto completo de su tratamiento no está comprobado.

**Conclusión:** para `/ws/armo-dispositivo/1` no se requiere crear una ruta adicional en Caddy; el `handle` general ya lo envía a la API original. **Sin embargo, eso no significa que el endpoint nuevo exista en producción.** Está únicamente en esta rama de revisión.

**Regla pendiente ANTES de cualquier publicación:** el puente nuevo `/internal/exhibicion43/*` también sería alcanzable por el `handle` general desde Internet. Una autenticación por secreto no es suficiente motivo para exponer un endpoint interno. Revisar el Caddyfile completo en EC2 y añadir un rechazo de tráfico público a `/internal/*`, preservando el acceso loopback `127.0.0.1:8000` de la API 4.3. No modificar Caddy ni hacer recargas automáticas antes de verificar ese orden de reglas.

No ejecutar ni activar transferencia de compradores o invitados como efecto de esta nota.
