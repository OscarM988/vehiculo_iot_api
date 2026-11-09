
import logging

from fastapi import (
    APIRouter,
    HTTPException,
    Request,
    status
)

from pydantic import BaseModel, Field

from app.services.auth_service import AuthService
from app.core.security import TokenService
from app.core.login_limiter import login_limiter


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/auth",
    tags=["Autenticación"]
)


# ---------------------------------------------
# MODELOS DE AUTENTICACIÓN
# ---------------------------------------------

class LoginRequest(BaseModel):
    usuario: str = Field(min_length=1, max_length=80)
    contrasena: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ---------------------------------------------
# INICIO DE SESIÓN DEL OPERADOR
# ---------------------------------------------

@router.post(
    "/login",
    response_model=LoginResponse
)
def iniciar_sesion(
    datos: LoginRequest,
    request: Request
):

    # Identificar al cliente
    cliente = (
        request.client.host
        if request.client
        else "desconocido"
    )

    # Límite de intentos por dirección IP
    identificador_ip = f"ip:{cliente}"

    # -----------------------------------------
    # 1. COMPROBAR BLOQUEO TEMPORAL
    # -----------------------------------------

    if login_limiter.esta_bloqueado(identificador_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos. Intenta más tarde.",
            headers={"Retry-After": "900"}
        )

    # -----------------------------------------
    # 2. VERIFICAR CREDENCIALES
    # -----------------------------------------

    auth_service = AuthService()

    if not auth_service.autenticar_operador(
        datos.usuario,
        datos.contrasena
    ):

        login_limiter.registrar_fallo(
            identificador_ip
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # No limpiar el contador por IP al autenticar:
    # evita reiniciar el contador con un login válido.

    # -----------------------------------------
    # 3. GENERAR TOKEN JWT
    # -----------------------------------------

    token_service = TokenService()

    token = token_service.crear_token(
        datos.usuario
    )

    logger.info(
        "Inicio de sesión de operador autorizado"
    )

    # -----------------------------------------
    # 4. DEVOLVER TOKEN TEMPORAL
    # -----------------------------------------

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=(
            token_service.config.token_expiration_minutes * 60
        )
    )
