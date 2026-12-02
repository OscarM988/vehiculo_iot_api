"""Pruebas AUTOMATICAS del canal de STOP lógico: no usan EC2, RDS ni motores."""
import asyncio
import os
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.routers import armodevice_stop_43 as device
from app.routers import puente_fisico_43 as bridge

BRIDGE_SECRET = "b" * 40
DEVICE_SECRET = "d" * 40


class PruebasStop(unittest.TestCase):
    def setUp(self):
        self.environ = patch.dict(os.environ, {
            "ARMO_BRIDGE_ENABLED": "1",
            "ARMO_BRIDGE_SECRET": BRIDGE_SECRET,
            "ARMO_DEVICE_LINK_ENABLED": "1",
            "ARMO_DEVICE_SECRET": DEVICE_SECRET,
        })
        self.environ.start()
        self.addCleanup(self.environ.stop)
        self.canal = device.CanalDispositivo()
        self.original_device_canal = device.canal
        self.original_bridge_canal = bridge.canal
        device.canal = self.canal
        bridge.canal = self.canal
        self.addCleanup(self._restore)
        self.app = FastAPI()
        self.app.include_router(device.router)
        self.app.include_router(bridge.router)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)

    def _restore(self):
        device.canal = self.original_device_canal
        bridge.canal = self.original_bridge_canal

    def test_sin_secreto_no_hay_puente(self):
        result = self.client.post(
            "/internal/exhibicion43/movimiento",
            json={"id_vehiculo": 1, "id_comando": 1, "origen": "COMPRADOR43"},
        )
        self.assertEqual(result.status_code, 404)

    def test_movimiento_siempre_bloqueado_incluso_codigo_13(self):
        for codigo in (1, 9, 13):
            result = self.client.post(
                "/internal/exhibicion43/movimiento",
                headers={"x-armo-bridge-key": BRIDGE_SECRET},
                json={"id_vehiculo": 1, "id_comando": codigo, "origen": "COMPRADOR43"},
            )
            self.assertEqual(result.status_code, 423)

    def test_stop_sin_esp_es_incierto(self):
        result = self.client.post(
            "/internal/exhibicion43/detener-emergencia",
            headers={"x-armo-bridge-key": BRIDGE_SECRET},
            json={"id_vehiculo": 1, "origen": "COMPRADOR43"},
        )
        self.assertEqual(result.status_code, 503)

    def test_dispositivo_sin_secreto_rechazado(self):
        with self.assertRaises(WebSocketDisconnect):
            with self.client.websocket_connect("/ws/armo-dispositivo/1"):
                pass

    def test_stop_y_ack_simulado_no_habilita_rearme(self):
        async def caso():
            class SocketFalso:
                def __init__(self):
                    self.tramas = asyncio.Queue()
                async def send_json(self, mensaje):
                    await self.tramas.put(mensaje)

            esp = SocketFalso()
            self.assertTrue(await self.canal.conectar(1, esp))
            tarea = asyncio.create_task(self.canal.solicitar_detener(1, timeout=1.0))
            trama = await asyncio.wait_for(esp.tramas.get(), timeout=1.0)
            self.assertEqual(trama["movimiento"]["comando"], "DETENER")
            ack = {
                "tipo": "armo_stop_ack_v1",
                "id_vehiculo": 1,
                "id_orden": trama["id_orden"],
                "salidas_ordenadas_apagadas": True,
                "confirmacion_fisica": False,
            }
            self.assertFalse(await self.canal.recibir_acuse(1, object(), ack))
            self.assertFalse(await self.canal.recibir_acuse(1, esp, {**ack, "id_orden": "0"*36}))
            self.assertTrue(await self.canal.recibir_acuse(1, esp, ack))
            res = await tarea
            self.assertTrue(res.acuse_salida_ordenada)
            self.assertFalse(res.confirmacion_fisica)
            self.assertFalse(await self.canal.recibir_acuse(1, esp, ack))
            await self.canal.desconectar(1, esp)
        asyncio.run(caso())


if __name__ == "__main__":
    unittest.main()
