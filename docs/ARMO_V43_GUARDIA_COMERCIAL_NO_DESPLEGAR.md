# Práctica 4.3: protección de rutas comerciales generales — SOLO REVISIÓN

## Hallazgo sobre los contratos originales

La API comercial incluye:
- `POST /admin/asignaciones` y `POST /admin/asignaciones/{id_asignacion}/finalizar`: podrían modificar el historial comercial del vehículo ID 1 sin pasar por el flujo supervisado.
- `POST /admin/unidades` y `PUT /admin/unidades/{id_unidad}`: podrían crear estados declarados como «asignado» sin propietario o declarar «exhibicion» una unidad con comprador vigente.
- La ruta específica de traspaso solo comercial de EXC-ARMO-001 existe **únicamente en staging** de EC2 y está **deshabilitada por defecto (423)**.

## Guardia propuesta

Esta rama crea `app/core/guardia_comercial_43.py` y la invoca desde los **servicios**, no solo desde el frontend.

1. Para **vehículo físico ID 1**, las cuatro rutas generales de alta, cambio de estado, creación y finalización de asignaciones permanecen cerradas (**HTTP 423**) incluso si el archivo `vehiculo_1.lock` desaparece.
2. Para otras unidades, `PUT /admin/unidades/{id_unidad}` bloquea la fila con `FOR UPDATE` y verifica si existe asignación vigente antes de cambiar el estado. Una unidad vendida no puede convertirse en «exhibición», «disponible» ni «inactiva» mientras tenga comprador. Un estado «asignado» también requiere asignación vigente (**HTTP 409** cuando hay inconsistencia).
3. `POST /admin/unidades` no permite iniciar una unidad como «asignado» sin propietario.
4. `POST /admin/asignaciones` sigue utilizando bloqueo transaccional de unidad y ahora exige que el comprador esté activo.

## Limitaciones y acciones pendientes antes de desplegar

- **NO FUSIONAR NI DESPLEGAR AUTOMÁTICAMENTE**. Este repositorio GitHub contiene una versión de referencia; la instalación EC2 en `C:\Proyectos\vehiculo_iot_api_43\app` tiene modificaciones adicionales que deben cotejarse por SHA-256 y diff.
- El bloqueo de rutas genéricas no termina el sistema de turnos físicos ni autoriza automáticamente a compradores/invitados; el endpoint de traspaso solo comercial se mantiene deshabilitado en producción.
- Falta examinar y asegurar **todas** las rutas existentes de EC2 que escriben tablas `asignaciones` y `unidades_comerciales`; la guardia solo afecta los cuatro puntos auditados aquí.
- Falta comprobación real de transacciones RDS bajo concurrencia y de seguridad JWT/WSS por recurso.
- No retira `ADMIN-DEMO43`, no reinicia API, no publica DETENER, no habilita firmware ni motores; mantener fuente física desconectada.

## Pruebas

`tests/test_guardia_comercial_43.py`: casos aislados de bloqueo de rutas, integridad de estado, rollback y no escritura; no utiliza RDS ni hardware. La comprobación de CI **no sustituye** una prueba de integración transaccional en copia aislada de MySQL.
