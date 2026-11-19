"""
EXCAVADORA-ARMO
Practica 4.3 - Login administrativo

Autenticacion separada del control fisico.
No registra usuarios publicamente.
"""

import logging

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.core.admin_security import AdminSecurity
from app.core.admin_login_limiter import AdminLoginLimiter
from app.services.administracion_service import AdministracionService


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/admin/auth",
    tags=["Autenticacion administrativa"]
)


class AdminLoginRequest(BaseModel):
    correo: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=1, max_length=1024)


class AdminLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900


@router.post(
    "/login",
    response_model=AdminLoginResponse
)
def iniciar_sesion(datos: AdminLoginRequest, request: Request):
    correo = datos.correo.strip().lower()

    # Solo para pruebas locales.
    # No confiar en X-Forwarded-For sin proxy configurado.
    ip = request.client.host if request.client else "desconocida"
    clave_limite = (ip, correo)

    if not AdminLoginLimiter.verificar(clave_limite):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos. Intenta mas tarde."
        )

    try:
        with AdministracionService.conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        id_usuario,
                        password_hash,
                        rol,
                        activo
                    FROM usuarios
                    WHERE correo = %s
                    LIMIT 1
                    """,
                    (correo,)
                )
                usuario = cursor.fetchone()

    except Exception:
        logger.exception(
            "Error de base de datos durante login administrativo"
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio administrativo no disponible"
        )

    # Evitar una respuesta mucho mas rapida cuando
    # el correo no existe.
    hash_verificar = (
        usuario["password_hash"] if usuario
        else HASH_FICTICIO
    )

    password_correcto = AdminSecurity.verificar_password(
        datos.password,
        hash_verificar
    )

    if (
        not usuario
        or not password_correcto
        or usuario["rol"] != "administrador"
        or usuario["activo"] != 1
    ):
        AdminLoginLimiter.fallo(clave_limite)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales invalidas",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        token = AdminSecurity.crear_token(
            usuario["id_usuario"]
        )
    except RuntimeError:
        logger.error("Clave JWT administrativa no configurada")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio administrativo no configurado"
        )

    AdminLoginLimiter.exito(clave_limite)

    return AdminLoginResponse(access_token=token)


# Hash ficticio de trabajo constante para usuario inexistente.
# No corresponde a ninguna contraseña real.
HASH_FICTICIO = AdminSecurity.generar_hash(
    "ValorFicticioDeVerificacion2026!"
)