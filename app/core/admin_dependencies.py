"""
EXCAVADORA-ARMO
Practica 4.3 - Autorizacion administrativa

Valida:
1. Presencia de JWT.
2. Firma, vigencia, emisor y audiencia.
3. Scope administrativo.
4. Rol de administrador activo en MySQL.

Los JWT de CONTROL no otorgan acceso.
"""

import jwt

from fastapi import (
    Depends,
    HTTPException,
    status
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from app.core.admin_security import AdminSecurity


bearer_admin = HTTPBearer(
    auto_error=False,
    scheme_name="AdminBearer",
    description="JWT exclusivo de Administracion IoT"
)


def exigir_administrador(
    credenciales: HTTPAuthorizationCredentials = Depends(
        bearer_admin
    )
) -> int:

    error_401 = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Autenticacion administrativa requerida",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credenciales is None:
        raise error_401

    if credenciales.scheme.lower() != "bearer":
        raise error_401

    try:
        id_usuario = AdminSecurity.validar_token(
            credenciales.credentials
        )

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError
    ):
        raise error_401

    autorizado = AdminSecurity.verificar_administrador_activo(
        id_usuario
    )

    if not autorizado:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere un administrador activo"
        )

    return id_usuario