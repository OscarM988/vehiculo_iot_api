"""Revisión V43: modo seguro de la API original para el vehículo físico 1.

NO DESPLEGAR sin contrastar primero el código instalado de EC2.

La autenticación antigua (JWT de operador o X-API-Key) NO prueba la propiedad
comercial ni la reserva de control 4.3. Hasta que exista un árbitro de permisos
compartido entre :8000 y :8005, bloquear todos los comandos distintos de DETENER
y el inicio de demos del vehículo 1.

Esta clase NO concede movimiento, no toca locks ni publica WSS. Permite
solicitar DETENER sin interpretarlo como parada física confirmada.
"""
from fastapi import HTTPException


VEHICULO_FISICO = 1
CODIGO_DETENER = 13


def exigir_movimiento_seguro_v43(id_vehiculo: int, codigo: int, nombre: str) -> None:
    """Falló cerrado para la unidad 1 salvo comando DETENER real de catálogo."""
    if int(id_vehiculo) != VEHICULO_FISICO:
        return

    es_detener = (
        int(codigo) == CODIGO_DETENER
        and isinstance(nombre, str)
        and nombre.strip().upper() == "DETENER"
    )
    if es_detener:
        return

    raise HTTPException(
        status_code=423,
        detail=(
            "Vehiculo fisico 1 bloqueado: no existe autorizacion exclusiva "
            "verificada entre API original y 4.3. DETENER sigue permitido."
        ),
    )


def exigir_demo_segura_v43(id_vehiculo: int) -> None:
    """No ejecutar una demo completa en vehículo 1 sin árbitro de turnos."""
    if int(id_vehiculo) == VEHICULO_FISICO:
        raise HTTPException(
            status_code=423,
            detail=(
                "DEMO fisica bloqueada: exclusividad de control entre APIs "
                "aun no verificada. Cancelar DEMO y DETENER siguen permitidos."
            ),
        )
