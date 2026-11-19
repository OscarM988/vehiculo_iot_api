"""
EXCAVADORA-ARMO - Practica 4.3

Router administrativo.

Esta version mantiene todas las operaciones
bloqueadas hasta integrar autenticacion y
autorizacion administrativa independiente.

No registrar en main.py todavia.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.models.administracion import (
    ModeloCrear,
    ModeloActualizar,
    UnidadCrear,
    UnidadActualizar
)

from app.services.administracion_service import (
    AdministracionService
)


router = APIRouter(
    prefix="/admin",
    tags=["Administracion"],
)


from app.core.admin_dependencies import exigir_administrador


@router.get(
    "/modelos",
    dependencies=[Depends(exigir_administrador)]
)
def listar_modelos():
    return AdministracionService.listar_modelos()


@router.post(
    "/modelos",
    dependencies=[Depends(exigir_administrador)],
    status_code=201
)
def crear_modelo(modelo: ModeloCrear):
    return AdministracionService.crear_modelo(modelo)


@router.put(
    "/modelos/{id_modelo}",
    dependencies=[Depends(exigir_administrador)]
)
def actualizar_modelo(
    id_modelo: int,
    modelo: ModeloActualizar
):
    return AdministracionService.actualizar_modelo(
        id_modelo,
        modelo
    )


@router.get(
    "/unidades",
    dependencies=[Depends(exigir_administrador)]
)
def listar_unidades():
    return AdministracionService.listar_unidades()


@router.post(
    "/unidades",
    dependencies=[Depends(exigir_administrador)],
    status_code=201
)
def crear_unidad(unidad: UnidadCrear):
    return AdministracionService.crear_unidad(unidad)


@router.put(
    "/unidades/{id_unidad}",
    dependencies=[Depends(exigir_administrador)]
)
def actualizar_unidad(
    id_unidad: int,
    unidad: UnidadActualizar
):
    return AdministracionService.actualizar_unidad(
        id_unidad,
        unidad
    )