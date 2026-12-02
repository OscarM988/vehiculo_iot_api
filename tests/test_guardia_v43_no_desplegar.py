"""Pruebas AISLADAS. No requieren RDS, ESP8266 ni rutas de producción."""
from pathlib import Path
import pytest
from fastapi import HTTPException

from app.core.guardia_v43_no_desplegar import (
    exigir_demo_segura_v43,
    exigir_movimiento_seguro_v43,
)


@pytest.mark.parametrize("codigo,nombre", [
    (1, "AVANZAR"), (2, "RETROCEDER"), (13, "AVANZAR"), (12, "DETENER"),
])
def test_vehiculo_uno_movimientos_no_stop_bloqueados(codigo, nombre):
    with pytest.raises(HTTPException) as e:
        exigir_movimiento_seguro_v43(1, codigo, nombre)
    assert e.value.status_code == 423


def test_detener_real_sigue_permitido():
    exigir_movimiento_seguro_v43(1, 13, " DETENER ")


def test_otro_vehiculo_no_intervenido():
    exigir_movimiento_seguro_v43(2, 1, "AVANZAR")
    exigir_demo_segura_v43(2)


def test_demo_fisica_nueva_bloqueada():
    with pytest.raises(HTTPException) as e:
        exigir_demo_segura_v43(1)
    assert e.value.status_code == 423


def test_rutas_llaman_guardia_antes_de_operacion():
    base = Path(__file__).resolve().parents[1] / "app" / "routers"
    estado = (base / "estado.py").read_text(encoding="utf-8")
    demo = (base / "demos.py").read_text(encoding="utf-8")

    assert estado.index("exigir_movimiento_seguro_v43(") < estado.index(
        "service.ejecutar_movimiento,"
    )
    assert demo.index("exigir_demo_segura_v43(datos.id_vehiculo)") < demo.index(
        "return await service.iniciar_demo("
    )
    # No insertar bloqueo en la ruta de cancelación.
    cancelar = demo.split("async def cancelar_demo(", 1)[1]
    assert "exigir_demo_segura_v43" not in cancelar.split(
        "# CONSULTAR ESTADO", 1
    )[0]
