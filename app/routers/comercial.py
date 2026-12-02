"""
EXCAVADORA-ARMO - Practica 4.3

Endpoints comerciales protegidos
por JWT y rol administrador.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.admin_dependencies import exigir_administrador
from app.core.guardia_comercial_43 import OperacionComercialProtegida43
from app.models.administracion import AsignacionCrear
from app.services.comercial_service import (
    ComercialService,
    ConflictoComercial,
    NoEncontradoComercial
)


router = APIRouter(
    prefix="/admin",
    tags=["Administracion comercial"],
    dependencies=[Depends(exigir_administrador)]
)


class ClienteCrear(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    correo: str = Field(
        min_length=3,
        max_length=150,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )


def manejar_error(error):
    if isinstance(error, OperacionComercialProtegida43):
        raise HTTPException(status_code=423, detail=str(error))
    if isinstance(error, ConflictoComercial):
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )
    if isinstance(error, NoEncontradoComercial):
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )
    if isinstance(error, ValueError):
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )
    raise error


@router.get("/clientes")
def listar_clientes():
    return ComercialService.listar_clientes()


@router.post("/clientes", status_code=201)
def crear_cliente(
    datos: ClienteCrear,
    administrador: int = Depends(exigir_administrador)
):
    try:
        return ComercialService.crear_cliente(
            datos, administrador
        )
    except (ConflictoComercial, ValueError) as error:
        manejar_error(error)


@router.get("/asignaciones")
def listar_asignaciones():
    return ComercialService.listar_asignaciones()


@router.post("/asignaciones", status_code=201)
def crear_asignacion(
    datos: AsignacionCrear,
    administrador: int = Depends(exigir_administrador)
):
    try:
        return ComercialService.crear_asignacion(
            datos, administrador
        )
    except (
        ConflictoComercial,
        NoEncontradoComercial,
        OperacionComercialProtegida43,
        ValueError
    ) as error:
        manejar_error(error)


@router.post("/asignaciones/{id_asignacion}/finalizar")
def finalizar_asignacion(
    id_asignacion: int,
    administrador: int = Depends(exigir_administrador)
):
    if id_asignacion <= 0:
        raise HTTPException(
            status_code=422,
            detail="ID de asignacion invalido"
        )

    try:
        return ComercialService.finalizar_asignacion(
            id_asignacion, administrador
        )
    except (
        ConflictoComercial,
        NoEncontradoComercial,
        OperacionComercialProtegida43
    ) as error:
        manejar_error(error)


@router.get("/auditoria")
def listar_auditoria(
    limite: int = Query(default=50, ge=1, le=200)
):
    return ComercialService.listar_auditoria(limite)