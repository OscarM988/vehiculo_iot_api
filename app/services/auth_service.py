import os
import secrets

from dotenv import load_dotenv
from pwdlib import PasswordHash


load_dotenv()


class AuthService:
    """
    Servicio de autenticación del operador
    de la aplicación EXCAVADORA-ARMO.
    """

    def __init__(self):
        self.password_hash = PasswordHash.recommended()

        self.username = os.getenv(
            "CONTROL_USERNAME", ""
        )

        self.password_guardada = os.getenv(
            "CONTROL_PASSWORD_HASH", ""
        )

    def autenticar_operador(
        self,
        usuario: str,
        contrasena: str
    ) -> bool:

        if not self.username or not self.password_guardada:
            return False

        usuario_valido = secrets.compare_digest(
            usuario.encode("utf-8"),
            self.username.encode("utf-8")
        )

        try:
            contrasena_valida = self.password_hash.verify(
                contrasena,
                self.password_guardada
            )

        except (ValueError, TypeError):
            return False

        return usuario_valido and contrasena_valida