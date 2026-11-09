from datetime import datetime, timedelta, timezone

import jwt
from jwt.exceptions import InvalidTokenError

from app.core.auth_config import obtener_auth_config


class TokenService:
    """
    Servicio encargado de generar y validar
    tokens JWT para la aplicación de CONTROL.
    """

    def __init__(self):
        self.config = obtener_auth_config()

    def crear_token(self, usuario: str) -> str:
        ahora = datetime.now(timezone.utc)

        expiracion = ahora + timedelta(
            minutes=self.config.token_expiration_minutes
        )

        payload = {
            "sub": usuario,
            "scope": "control",
            "iat": ahora,
            "nbf": ahora,
            "exp": expiracion,
            "iss": self.config.token_issuer,
            "aud": self.config.token_audience
        }

        return jwt.encode(
            payload,
            self.config.jwt_secret,
            algorithm=self.config.jwt_algorithm
        )

    def validar_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(
                token,
                self.config.jwt_secret,
                algorithms=[self.config.jwt_algorithm],
                issuer=self.config.token_issuer,
                audience=self.config.token_audience,
                options={
                    "require": [
                        "sub",
                        "scope",
                        "iat",
                        "nbf",
                        "exp",
                        "iss",
                        "aud"
                    ]
                }
            )

        except InvalidTokenError as error:
            raise ValueError(
                "Token inválido o expirado"
            ) from error

        if (
            not isinstance(payload.get("sub"), str)
            or not payload["sub"]
            or payload.get("scope") != "control"
        ):
            raise ValueError(
                "El token no tiene permisos de CONTROL"
            )

        return payload