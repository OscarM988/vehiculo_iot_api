"""Guardias comerciales de la práctica 4.3 — SOLO REVISIÓN, NO DESPLEGAR.

Ninguna operación general de inventario/propiedad modifica el vehículo físico
ID 1. Su titularidad debe transferirse por el endpoint comercial específico,
que aún está deshabilitado en producción y nunca rearmará los motores.

Esta función no elimina ni consulta archivos de reserva, no envía DETENER,
no concede turnos y no cambia las protecciones de CONTROL 4.1.
"""


VEHICULO_FISICO_SUPERVISADO = 1


class OperacionComercialProtegida43(Exception):
    """Operacion de inventario incompatible con la protección del vehículo 1."""


class EstadoComercialInconsistente43(Exception):
    """El estado comercial no corresponde a la asignación vigente."""


def exigir_ruta_general_habilitada(id_vehiculo: int) -> None:
    """Fail-closed para vehículo 1, aun si falta el archivo .lock."""
    if int(id_vehiculo) == VEHICULO_FISICO_SUPERVISADO:
        raise OperacionComercialProtegida43(
            "Vehiculo 1 protegido: usa el traspaso SOLO COMERCIAL "
            "autorizado por el backend; ninguna ruta general puede cambiar "
            "titularidad, alta ni estado de exhibicion."
        )


def validar_estado_y_asignacion(estado: str, asignacion_vigente: bool) -> None:
    """Las unidades vendidas nunca pueden aparecer como exhibición/disponibles."""
    if asignacion_vigente and estado != "asignado":
        raise EstadoComercialInconsistente43(
            "Existe comprador vigente: no se puede marcar la unidad "
            "como disponible, exhibicion ni inactiva por esta ruta."
        )
    if not asignacion_vigente and estado == "asignado":
        raise EstadoComercialInconsistente43(
            "No existe comprador vigente: crea una asignacion valida "
            "antes de marcar la unidad como asignada."
        )
