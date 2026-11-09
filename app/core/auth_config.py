import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class AuthConfig:
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    token_expiration_minutes: int = 15
    token_issuer: str = "vehiculo-iot-api"
    token_audience: str = "vehiculo-iot-control"


def obtener_auth_config() -> AuthConfig:
    secreto = os.getenv("JWT_SECRET", "")

    if len(secreto) < 32:
        raise RuntimeError(
            "JWT_SECRET no está configurado correctamente"
        )

    return AuthConfig(
        jwt_secret=secreto
    )