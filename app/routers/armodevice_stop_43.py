"""V17.4I ESTUDIO OFFLINE - canal WSS exclusivo para el ESP8266.

NO INSTALAR EN PRODUCCION. No existe punto de rearme. ACK indica solo
"se ordeno apagar la salida logica"; NO prueba parada fisica del motor.
Un servidor de produccion requeriria persistencia, proxy WSS, TLS y auditoria.
"""
import asyncio
import hmac
import json
import logging
import os
import uuid
from dataclasses import dataclass

from fastapi import APIRouter, WebSocket
from starlette.websockets import WebSocketDisconnect

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Canal interno ESP8266 en revisión"])


@dataclass(frozen=True)
class ResultadoStop:
    id_orden: str
    acuse_salida_ordenada: bool
    confirmacion_fisica: bool = False  # Siempre FALSE; no hay sensor.


class CanalDispositivo:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._dispositivos = {}
        self._esperas = {}
        self._send_lock = asyncio.Lock()

    async def conectar(self, id_vehiculo, socket):
        async with self._lock:
            if id_vehiculo in self._dispositivos:
                return False
            self._dispositivos[id_vehiculo] = socket
            return True

    async def desconectar(self, id_vehiculo, socket):
        async with self._lock:
            if self._dispositivos.get(id_vehiculo) is socket:
                del self._dispositivos[id_vehiculo]
                for clave, fut in list(self._esperas.items()):
                    if clave[0] == id_vehiculo:
                        if not fut.done():
                            fut.set_result(False)
                        del self._esperas[clave]

    async def solicitar_detener(self, id_vehiculo, timeout=2.0):
        if id_vehiculo != 1 or not (0.05 <= timeout <= 10.0):
            raise ValueError("Vehiculo o tiempo no permitido")
        id_orden = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        propietario = False
        async with self._lock:
            socket = self._dispositivos.get(id_vehiculo)
            if socket is None:
                return ResultadoStop(id_orden, False)
            # DETENER sigue teniendo prioridad: si ya espera ACK,
            # repetir la misma orden en lugar de descartarla.
            previa = next(((clave, espera) for clave, espera in self._esperas.items()
                          if clave[0] == id_vehiculo), None)
            if previa is not None:
                id_orden, fut = previa[0][1], previa[1]
            else:
                propietario = True
                self._esperas[id_vehiculo, id_orden] = fut
        try:
            async with self._send_lock:
                await socket.send_json({
                    "tipo": "movimiento_individual",
                    "id_vehiculo": id_vehiculo,
                    "id_orden": id_orden,
                    "movimiento": {"codigo": 13, "comando": "DETENER"},
                })
            aceptado = await asyncio.wait_for(asyncio.shield(fut), timeout)
            return ResultadoStop(id_orden, bool(aceptado))
        except (Exception, asyncio.CancelledError):
            # Ausencia, error o cancelacion = resultado incierto.
            return ResultadoStop(id_orden, False)
        finally:
            if propietario:
                async with self._lock:
                    self._esperas.pop((id_vehiculo, id_orden), None)

    async def recibir_acuse(self, id_vehiculo, socket, mensaje):
        if not isinstance(mensaje, dict):
            return False
        if mensaje.get("tipo") != "armo_stop_ack_v1":
            return False
        if mensaje.get("id_vehiculo") != id_vehiculo:
            return False
        if mensaje.get("salidas_ordenadas_apagadas") is not True:
            return False
        if mensaje.get("confirmacion_fisica") is not False:
            return False
        id_orden = mensaje.get("id_orden")
        if not isinstance(id_orden, str):
            return False
        try:
            if str(uuid.UUID(id_orden)) != id_orden:
                return False
        except ValueError:
            return False
        async with self._lock:
            if self._dispositivos.get(id_vehiculo) is not socket:
                return False
            fut = self._esperas.get((id_vehiculo, id_orden))
            if fut is None or fut.done():
                return False
            fut.set_result(True)
            return True


canal = CanalDispositivo()


@router.websocket("/ws/armo-dispositivo/{id_vehiculo}")
async def websocket_esp8266(websocket: WebSocket, id_vehiculo: int):
    # Proteger el canal contra navegadores que escuchan /ws/vehiculo/1.
    secreto = os.getenv("ARMO_DEVICE_SECRET", "")
    recibido = websocket.headers.get("x-armo-device-key", "")
    permitido = (os.getenv("ARMO_DEVICE_LINK_ENABLED") == "1"
                 and id_vehiculo == 1 and len(secreto.encode("utf-8")) >= 32
                 and len(recibido.encode("utf-8")) <= 512
                 and hmac.compare_digest(secreto, recibido))
    if not permitido:
        await websocket.close(code=1008)
        return
    if not await canal.conectar(id_vehiculo, websocket):
        await websocket.close(code=1008)
        return
    try:
        await websocket.accept()
        while True:
            texto = await websocket.receive_text()
            if len(texto) > 512:
                await websocket.close(code=1009)
                break
            try:
                paquete = json.loads(texto)
            except ValueError:
                continue
            await canal.recibir_acuse(id_vehiculo, websocket, paquete)
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("Canal privado ESP8266 interrumpido")
    finally:
        await canal.desconectar(id_vehiculo, websocket)
