"""Pruebas aisladas: no AWS, no RDS, no WSS, no motores, no archivos .lock."""
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.guardia_comercial_43 import (
    EstadoComercialInconsistente43,
    OperacionComercialProtegida43,
    exigir_ruta_general_habilitada,
    validar_estado_y_asignacion,
)
from app.services.administracion_service import AdministracionService
from app.services.comercial_service import ComercialService


class CursorFalso:
    rowcount = 1

    def __init__(self, respuestas):
        self.respuestas = iter(respuestas)
        self.sentencias = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, args=None):
        self.sentencias.append((sql, args))

    def fetchone(self):
        return next(self.respuestas)


class ConexionFalsa:
    def __init__(self, respuestas):
        self.cursor_falso = CursorFalso(respuestas)
        self.commits = 0
        self.rollbacks = 0

    def cursor(self):
        return self.cursor_falso

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def simular_conexion(monkeypatch, respuestas):
    db = ConexionFalsa(respuestas)

    @contextmanager
    def fake_conexion():
        yield db

    monkeypatch.setattr(AdministracionService, "conexion", staticmethod(fake_conexion))
    return db


def unidad(id_vehiculo, estado="disponible"):
    return SimpleNamespace(model_dump=lambda: {
        "id_vehiculo": id_vehiculo, "id_modelo": 2,
        "identificador": f"EXC-{id_vehiculo}", "estado_comercial": SimpleNamespace(value=estado),
    })


@pytest.mark.parametrize("vehiculo", [1, "1"])
def test_guardia_no_permite_vehiculo_uno(vehiculo):
    with pytest.raises(OperacionComercialProtegida43):
        exigir_ruta_general_habilitada(vehiculo)


def test_otros_vehiculos_no_se_bloquean_solo_por_id():
    exigir_ruta_general_habilitada(3)
    exigir_ruta_general_habilitada(20)


@pytest.mark.parametrize("estado", ["disponible", "exhibicion", "inactivo"])
def test_comprador_vigente_impide_exhibicion_y_baja(estado):
    with pytest.raises(EstadoComercialInconsistente43):
        validar_estado_y_asignacion(estado, True)


def test_asignado_requiere_comprador_vigente():
    with pytest.raises(EstadoComercialInconsistente43):
        validar_estado_y_asignacion("asignado", False)


@pytest.mark.parametrize("estado,con_dueno", [("asignado", True), ("exhibicion", False), ("disponible", False)])
def test_estados_coherentes(estado, con_dueno):
    validar_estado_y_asignacion(estado, con_dueno)


def test_crear_asignacion_uno_se_rechaza_antes_de_abrir_db(monkeypatch):
    monkeypatch.setattr(AdministracionService, "conexion",
                        staticmethod(lambda: pytest.fail("No debió abrir RDS")))
    with pytest.raises(OperacionComercialProtegida43):
        ComercialService.crear_asignacion(SimpleNamespace(id_vehiculo=1), 5)


def test_crear_unidad_uno_se_rechaza_antes_de_abrir_db(monkeypatch):
    monkeypatch.setattr(AdministracionService, "conexion",
                        staticmethod(lambda: pytest.fail("No debió abrir RDS")))
    with pytest.raises(OperacionComercialProtegida43):
        AdministracionService.crear_unidad(unidad(1))


def test_alta_de_unidad_no_puede_fingir_comprador(monkeypatch):
    monkeypatch.setattr(AdministracionService, "conexion",
                        staticmethod(lambda: pytest.fail("No debió abrir RDS")))
    with pytest.raises(EstadoComercialInconsistente43):
        AdministracionService.crear_unidad(unidad(3, "asignado"))


def test_finalizar_asignacion_uno_no_escribe_y_hace_rollback(monkeypatch):
    db = simular_conexion(monkeypatch, [{"id_vehiculo": 1}])
    with pytest.raises(OperacionComercialProtegida43):
        ComercialService.finalizar_asignacion(4, 3)
    assert db.commits == 0 and db.rollbacks == 1
    assert all("UPDATE " not in sql for sql, _ in db.cursor_falso.sentencias)


def test_cambiar_estado_uno_no_escribe_y_hace_rollback(monkeypatch):
    db = simular_conexion(monkeypatch, [{"id_vehiculo": 1, "estado_comercial": "asignado"}])
    cambio = SimpleNamespace(estado_comercial=SimpleNamespace(value="exhibicion"))
    with pytest.raises(OperacionComercialProtegida43):
        AdministracionService.actualizar_unidad(5, cambio)
    assert db.commits == 0 and db.rollbacks == 1
    assert all("UPDATE " not in sql for sql, _ in db.cursor_falso.sentencias)


def test_otra_unidad_con_propietario_no_pasa_a_exhibicion(monkeypatch):
    db = simular_conexion(monkeypatch, [
        {"id_vehiculo": 3, "estado_comercial": "asignado"},
        {"id_asignacion": 8},
    ])
    cambio = SimpleNamespace(estado_comercial=SimpleNamespace(value="exhibicion"))
    with pytest.raises(EstadoComercialInconsistente43):
        AdministracionService.actualizar_unidad(6, cambio)
    assert db.commits == 0 and db.rollbacks == 1
    assert all("UPDATE " not in sql for sql, _ in db.cursor_falso.sentencias)


def test_otra_unidad_sin_propietario_puede_ser_exhibicion(monkeypatch):
    db = simular_conexion(monkeypatch, [
        {"id_vehiculo": 3, "estado_comercial": "disponible"},
        None,
    ])
    cambio = SimpleNamespace(estado_comercial=SimpleNamespace(value="exhibicion"))
    respuesta = AdministracionService.actualizar_unidad(6, cambio)
    assert respuesta == {"actualizados": 1}
    assert db.commits == 1 and db.rollbacks == 0


def test_otra_unidad_con_propietario_mantiene_asignado(monkeypatch):
    db = simular_conexion(monkeypatch, [
        {"id_vehiculo": 3, "estado_comercial": "asignado"},
        {"id_asignacion": 8},
    ])
    cambio = SimpleNamespace(estado_comercial=SimpleNamespace(value="asignado"))
    respuesta = AdministracionService.actualizar_unidad(6, cambio)
    assert respuesta == {"actualizados": 1} and db.commits == 1


def test_errores_mapeados_en_routers():
    base = Path(__file__).resolve().parents[1] / "app" / "routers"
    comercial = (base / "comercial.py").read_text(encoding="utf-8")
    administracion = (base / "administracion.py").read_text(encoding="utf-8")
    assert "OperacionComercialProtegida43" in comercial
    assert "status_code=423" in comercial
    assert "status_code=423" in administracion
    assert "EstadoComercialInconsistente43" in administracion
    assert "status_code=409" in administracion
