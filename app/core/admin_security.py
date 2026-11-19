"""
EXCAVADORA-ARMO
Practica 4.3 - Seguridad administrativa.

Tokens independientes de CONTROL.
Contraseñas mediante PBKDF2-SHA256.

No modifica los mecanismos anteriores.
"""

import os
import hmac
import hashlib
import secrets

from datetime import datetime, timedelta, timezone

import jwt


class AdminSecurity:

    ITERACIONES = 600000
    ALGORITMO = "HS256"
    AUDIENCIA = "excavadora-armo-administracion"
    EMISOR = "excavadora-armo-api"
    DURACION_MINUTOS = 15

    @classmethod
    def generar_hash(cls, password: str) -> str:
        if not isinstance(password, str) or len(password) < 12:
            raise ValueError(
                "La contraseña debe tener al menos 12 caracteres."
            )

        salt = secrets.token_bytes(16)

        resultado = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            cls.ITERACIONES
        )

        return (
            f"pbkdf2_sha256${cls.ITERACIONES}$"
            f"{salt.hex()}${resultado.hex()}"
        )

    @classmethod
    def verificar_password(
        cls,
        password: str,
        hash_almacenado: str
    ) -> bool:

        try:
            algoritmo, iteraciones, salt, hash_original = (
                hash_almacenado.split("$")
            )

            if algoritmo != "pbkdf2_sha256":
                return False

            cantidad = int(iteraciones)

            if cantidad < 100000 or cantidad > 2000000:
                return False

            salt_bytes = bytes.fromhex(salt)
            original = bytes.fromhex(hash_original)

            if len(salt_bytes) != 16 or len(original) != 32:
                return False

            calculado = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt_bytes,
                cantidad
            )

            return hmac.compare_digest(
                calculado,
                original
            )

        except (ValueError, TypeError, AttributeError):
            return False

    @staticmethod
    def obtener_clave() -> str:
        clave = os.getenv("ADMIN43_JWT_SECRET")

        if not clave or len(clave.encode("utf-8")) < 32:
            raise RuntimeError(
                "ADMIN43_JWT_SECRET debe contener "
                "una clave aleatoria de al menos 32 bytes."
            )

        return clave

    @classmethod
    def crear_token(cls, id_usuario: int) -> str:

        if id_usuario <= 0:
            raise ValueError("Identificador inválido.")

        ahora = datetime.now(timezone.utc)

        payload = {
            "sub": str(id_usuario),
            "scope": "administracion",
            "iss": cls.EMISOR,
            "aud": cls.AUDIENCIA,
            "iat": ahora,
            "nbf": ahora,
            "exp": ahora + timedelta(
                minutes=cls.DURACION_MINUTOS
            ),
            "jti": secrets.token_hex(16)
        }

        return jwt.encode(
            payload,
            cls.obtener_clave(),
            algorithm=cls.ALGORITMO
        )

    @classmethod
    def validar_token(cls, token: str) -> int:

        payload = jwt.decode(
            token,
            cls.obtener_clave(),
            algorithms=[cls.ALGORITMO],
            audience=cls.AUDIENCIA,
            issuer=cls.EMISOR,
            options={
                "require": [
                    "sub",
                    "scope",
                    "iss",
                    "aud",
                    "iat",
                    "nbf",
                    "exp",
                    "jti"
                ]
            }
        )

        if payload.get("scope") != "administracion":
            raise ValueError(
                "El token no tiene alcance administrativo."
            )

        identificador = payload["sub"]

        if (
            not isinstance(identificador, str)
            or not identificador.isdecimal()
            or int(identificador) <= 0
        ):
            raise ValueError("Identificador de usuario inválido.")

        return int(identificador)

    @classmethod
    def verificar_administrador_activo(
        cls,
        id_usuario: int
    ) -> bool:
        from app.services.administracion_service import (
            AdministracionService
        )

        with AdministracionService.conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id_usuario
                    FROM usuarios
                    WHERE id_usuario = %s
                      AND rol = 'administrador'
                      AND activo = 1
                    LIMIT 1
                    """,
                    (id_usuario,)
                )

                return cursor.fetchone() is not None