"""ARMO V17.4J: puente de parada lógica en staging, BLOQUEADO para movimiento.

Este módulo sustituye al puente real SOLO en una copia de revisión.
NUNCA implica parada mecánica, ni retira ADMIN-DEMO43. El puente interno
no autoriza movimiento mientras no se complete verificación de hardware.
"""
import logging
import os
import secrets

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.routers.armodevice_stop_43 import canal

router = APIRouter(prefix='/internal/exhibicion43', tags=['ARMO puente seguro en revisión'])
_logger = logging.getLogger(__name__)


class OrdenInterna(BaseModel):
    id_vehiculo: int = Field(gt=0)
    id_comando: int = Field(gt=0)
    origen: str = Field(pattern=r'^(INVITADO43|COMPRADOR43)$')


class ParadaInterna(BaseModel):
    id_vehiculo: int = Field(gt=0)
    origen: str = Field(pattern=r'^(INVITADO43|COMPRADOR43)$')


def _exigir_puente(request: Request):
    secreto = os.getenv('ARMO_BRIDGE_SECRET', '')
    recibido = request.headers.get('x-armo-bridge-key', '')
    if (os.getenv('ARMO_BRIDGE_ENABLED') != '1'
            or len(secreto.encode('utf-8')) < 32
            or not recibido
            or len(recibido) > 512
            or not secrets.compare_digest(recibido, secreto)):
        raise HTTPException(404, 'No encontrado')


@router.post('/movimiento', include_in_schema=False)
async def movimiento_interno(orden: OrdenInterna, request: Request):
    """En revisión: deniega TODOS los movimientos, incluso intentos de STOP.

    No confiamos en `id_comando` como identidad del STOP, porque el valor
    de ese ID solo se conoce mediante consulta RDS. El camino seguro y
    disponible para STOP es /detener-emergencia, sin RDS.

    Responder 423 impide a API 4.3 interpretar éxito HTTP como STOP
    confirmado y liberar accidentalmente la reserva de un comprador.
    """
    _exigir_puente(request)
    if orden.id_vehiculo != 1:
        raise HTTPException(404, 'Vehiculo no habilitado')
    raise HTTPException(423, 'CONTROL FISICO BLOQUEADO: usar detener-emergencia para solicitar STOP lógico')


@router.post('/detener-emergencia', include_in_schema=False)
async def detener_emergencia_interno(orden: ParadaInterna, request: Request):
    """Enviar DETENER al ESP autenticado y correlacionar el ACK de software.

    Un HTTP 200 informa únicamente que el ESP reportó apagado lógico.
    Nunca da permiso de movimiento ni rearme del turno.
    """
    _exigir_puente(request)
    if orden.id_vehiculo != 1:
        raise HTTPException(404, 'Vehiculo no habilitado')
    res = await canal.solicitar_detener(orden.id_vehiculo, timeout=2.0)
    if not res.acuse_salida_ordenada:
        _logger.warning('STOP sin ACK del ESP vehiculo=%s orden=%s', orden.id_vehiculo, res.id_orden)
        raise HTTPException(503, 'STOP lógico sin acuse; mantener bloqueo e inspeccionar fisicamente')
    return {
        'id_vehiculo': orden.id_vehiculo,
        'id_orden': res.id_orden,
        'detener_intentado': True,
        'acuse_esp8266': True,
        'salidas_ordenadas_apagadas': True,
        'confirmacion_fisica': False,
        'control_bloqueado': True,
        'rearme_permitido': False,
        'publicado': False,
    }
