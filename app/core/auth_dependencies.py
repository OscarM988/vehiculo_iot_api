
import os
import secrets

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import TokenService


api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)

bearer_scheme = HTTPBearer(
    auto_error=False
)


def validar_control(
    api_key: str | None = Security(api_key_header),
    credenciales: HTTPAuthorizationCredentials | None = Security(bearer_scheme)
):
    """
    Autoriza operaciones de CONTROL mediante:
    - API Key original válida.
    - JWT Bearer válido con permiso control.

    No debe utilizarse para operaciones administrativas.
    """

    clave_correcta = os.getenv("API_KEY")

    # Mantener compatibilidad con la API Key original
    if api_key is not None:
        if not clave_correcta:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="La clave de API no está configurada"
            )

        if secrets.compare_digest(api_key, clave_correcta):
            return {"metodo": "api_key"}

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key inválida"
        )

    # Validar el token temporal del operador
    if credenciales is not None:
        try:
            payload = TokenService().validar_token(
                credenciales.credentials
            )
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido, expirado o sin permisos",
                headers={"WWW-Authenticate": "Bearer"}
            )

        return {
            "metodo": "jwt",
            "usuario": payload["sub"]
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Se requiere autenticación",
        headers={"WWW-Authenticate": "Bearer"}
    )
