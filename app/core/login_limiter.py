
import time
import threading

from collections import deque, OrderedDict


class LoginLimiter:
    """
    Control de intentos fallidos de autenticacion.

    - Maximo 5 fallos por identificador.
    - Ventana de 5 minutos.
    - Bloqueo de 15 minutos.
    - Limpieza de registros vencidos.
    - Memoria limitada.
    - Prioriza conservar los bloqueos activos.
    """

    def __init__(
        self,
        max_intentos: int = 5,
        ventana_segundos: int = 300,
        bloqueo_segundos: int = 900,
        max_registros: int = 5000
    ):
        if min(
            max_intentos,
            ventana_segundos,
            bloqueo_segundos,
            max_registros
        ) <= 0:
            raise ValueError(
                "Los parametros deben ser mayores que cero"
            )

        self.max_intentos = max_intentos
        self.ventana_segundos = ventana_segundos
        self.bloqueo_segundos = bloqueo_segundos
        self.max_registros = max_registros

        self.intentos = OrderedDict()
        self.bloqueados = {}

        self.lock = threading.Lock()
        self.ultima_limpieza = 0.0

    def _limpiar_antiguos(
        self,
        ahora: float,
        forzar: bool = False
    ) -> None:

        if (
            not forzar
            and ahora - self.ultima_limpieza < 60
        ):
            return

        for identificador in list(self.intentos):
            registros = self.intentos[identificador]

            while (
                registros
                and ahora - registros[0]
                >= self.ventana_segundos
            ):
                registros.popleft()

            if not registros:
                del self.intentos[identificador]

        for identificador, fin in list(
            self.bloqueados.items()
        ):
            if fin <= ahora:
                del self.bloqueados[identificador]

        self.ultima_limpieza = ahora

    def _sin_capacidad(self, identificador: str) -> bool:
        """
        Libera espacio para nuevos identificadores.

        Primero elimina registros vencidos y despues
        el registro de intentos mas antiguo.

        Nunca elimina bloqueos activos para liberar
        espacio. Si todos los espacios corresponden
        a bloqueos activos, rechaza identificadores
        nuevos temporalmente.
        """

        if (
            identificador in self.intentos
            or identificador in self.bloqueados
        ):
            return False

        total = (
            len(self.intentos)
            + len(self.bloqueados)
        )

        if total < self.max_registros:
            return False

        ahora = time.monotonic()

        self._limpiar_antiguos(
            ahora,
            forzar=True
        )

        total = (
            len(self.intentos)
            + len(self.bloqueados)
        )

        if total < self.max_registros:
            return False

        if self.intentos:
            self.intentos.popitem(last=False)
            return False

        return True

    def esta_bloqueado(self, identificador: str) -> bool:
        ahora = time.monotonic()

        with self.lock:
            self._limpiar_antiguos(ahora)

            fin = self.bloqueados.get(
                identificador,
                0
            )

            if fin > ahora:
                return True

            if identificador in self.bloqueados:
                del self.bloqueados[identificador]

            if self._sin_capacidad(identificador):
                return True

            return False

    def registrar_fallo(self, identificador: str) -> None:
        ahora = time.monotonic()

        with self.lock:
            self._limpiar_antiguos(ahora)

            if self.bloqueados.get(
                identificador,
                0
            ) > ahora:
                return

            if self._sin_capacidad(identificador):
                return

            if identificador not in self.intentos:
                self.intentos[identificador] = deque()

            registros = self.intentos[identificador]

            while (
                registros
                and ahora - registros[0]
                >= self.ventana_segundos
            ):
                registros.popleft()

            registros.append(ahora)

            self.intentos.move_to_end(
                identificador
            )

            if len(registros) >= self.max_intentos:
                self.bloqueados[identificador] = (
                    ahora + self.bloqueo_segundos
                )

                del self.intentos[identificador]

    def limpiar_intentos(self, identificador: str) -> None:
        with self.lock:
            self.intentos.pop(
                identificador,
                None
            )

            self.bloqueados.pop(
                identificador,
                None
            )


login_limiter = LoginLimiter()
