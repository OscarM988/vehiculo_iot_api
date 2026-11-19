"""
EXCAVADORA-ARMO
Practica 4.3 - Administracion IoT

Esquemas Pydantic para el modulo comercial.
No establece conexiones ni ejecuta consultas SQL.
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class EstadoUnidad(str, Enum):
    DISPONIBLE = "disponible"
    EXHIBICION = "exhibicion"
    ASIGNADO = "asignado"
    INACTIVO = "inactivo"


class RolUsuario(str, Enum):
    ADMINISTRADOR = "administrador"
    USUARIO = "usuario"


# ----------------------------------------
# MODELOS COMERCIALES
# ----------------------------------------

class ModeloCrear(BaseModel):
    codigo: str = Field(
        min_length=1,
        max_length=40,
        pattern=r"^[A-Za-z0-9_-]+$"
    )
    nombre: str = Field(min_length=1, max_length=100)
    descripcion: Optional[str] = Field(
        default=None,
        max_length=500
    )
    activo: bool = True


class ModeloActualizar(BaseModel):
    nombre: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100
    )
    descripcion: Optional[str] = Field(
        default=None,
        max_length=500
    )
    activo: Optional[bool] = None


# ----------------------------------------
# UNIDADES COMERCIALES
# ----------------------------------------

class UnidadCrear(BaseModel):
    id_vehiculo: int = Field(gt=0)
    id_modelo: int = Field(gt=0)
    identificador: str = Field(
        min_length=1,
        max_length=60,
        pattern=r"^[A-Za-z0-9_-]+$"
    )
    estado_comercial: EstadoUnidad = EstadoUnidad.DISPONIBLE


class UnidadActualizar(BaseModel):
    estado_comercial: EstadoUnidad


# ----------------------------------------
# USUARIOS
# ----------------------------------------

class UsuarioCrear(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    correo: str = Field(min_length=3, max_length=150)
    rol: RolUsuario = RolUsuario.USUARIO


class UsuarioActualizar(BaseModel):
    nombre: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=120
    )
    activo: Optional[bool] = None


# ----------------------------------------
# ASIGNACIONES
# ----------------------------------------

class AsignacionCrear(BaseModel):
    id_vehiculo: int = Field(gt=0)
    id_usuario: int = Field(gt=0)
    observaciones: Optional[str] = Field(
        default=None,
        max_length=255
    )


class AsignacionFinalizar(BaseModel):
    observaciones: Optional[str] = Field(
        default=None,
        max_length=255
    )