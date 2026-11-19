"""
EXCAVADORA-ARMO - Practica 4.3

Limitador local de intentos de login.
Provisional para pruebas en un solo proceso.
"""

import threading
import time
from collections import defaultdict, deque


class AdminLoginLimiter:
    MAX_INTENTOS = 5
    VENTANA = 300
    BLOQUEO = 900

    _lock = threading.Lock()
    _intentos = defaultdict(deque)
    _bloqueados = {}

    @classmethod
    def verificar(cls, clave):
        ahora = time.monotonic()

        with cls._lock:
            hasta = cls._bloqueados.get(clave, 0)

            if hasta > ahora:
                return False

            if hasta:
                cls._bloqueados.pop(clave, None)

            intentos = cls._intentos[clave]

            while intentos and ahora - intentos[0] > cls.VENTANA:
                intentos.popleft()

            return True

    @classmethod
    def fallo(cls, clave):
        ahora = time.monotonic()

        with cls._lock:
            intentos = cls._intentos[clave]

            while intentos and ahora - intentos[0] > cls.VENTANA:
                intentos.popleft()

            intentos.append(ahora)

            if len(intentos) >= cls.MAX_INTENTOS:
                cls._bloqueados[clave] = ahora + cls.BLOQUEO
                intentos.clear()

    @classmethod
    def exito(cls, clave):
        with cls._lock:
            cls._intentos.pop(clave, None)
            cls._bloqueados.pop(clave, None)