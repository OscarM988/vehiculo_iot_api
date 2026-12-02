"""
EXCAVADORA-ARMO
Practica 4.3 - Servicio de Administracion

Conexion a MySQL local o RDS mediante seleccion explicita.
Por defecto conserva el modo de pruebas local.
Este servicio no debe exponerse sin
autorizacion administrativa en FastAPI.
"""

import os
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor
from app.core.guardia_comercial_43 import (
    exigir_ruta_general_habilitada,
    validar_estado_y_asignacion,
)


class AdministracionService:

    BASE_PRUEBA = "vehiculo_iot_prueba_43"

    @staticmethod
    @contextmanager
    def conexion():
        """
        Conexion MySQL local o Amazon RDS.

        ADMIN43_DB_TARGET:
            local (predeterminado)
            rds
            rds_existente (reutiliza DB_*; requiere activacion explicita)

        Credenciales:
            ADMIN43_DB_USER
            ADMIN43_DB_PASSWORD

        Para RDS:
            ADMIN43_DB_HOST
            ADMIN43_DB_NAME
            ADMIN43_DB_CA
        """
        import ssl

        destino = os.getenv(
            "ADMIN43_DB_TARGET", "local"
        ).strip().lower()

        # Modo explicito de integracion con la conexion RDS ya existente.
        # No se activa por defecto ni cambia la configuracion original.
        if destino == "rds_existente":
            from app.database.connection import DatabaseConnection

            conexion = DatabaseConnection().conectar()
            try:
                # Evita utilizar accidentalmente otra base de datos.
                with conexion.cursor() as cursor:
                    cursor.execute("SELECT DATABASE() AS nombre")
                    actual = cursor.fetchone()["nombre"]
                if actual != "vehiculo_iot":
                    raise RuntimeError(
                        "La base configurada no es vehiculo_iot"
                    )
                yield conexion
            finally:
                conexion.close()
            return

        usuario = os.getenv("ADMIN43_DB_USER")
        password = os.getenv("ADMIN43_DB_PASSWORD")

        if not usuario or password is None:
            raise RuntimeError(
                "Configura ADMIN43_DB_USER y "
                "ADMIN43_DB_PASSWORD."
            )

        if destino not in ("local", "rds"):
            raise RuntimeError(
                "ADMIN43_DB_TARGET debe ser local o rds."
            )

        parametros = {
            "user": usuario,
            "password": password,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "connect_timeout": 10,
            "read_timeout": 20,
            "autocommit": False,
        }

        if destino == "local":
            parametros.update({
                "host": "127.0.0.1",
                "port": 3306,
                "database": AdministracionService.BASE_PRUEBA,
            })
        else:
            host = os.getenv("ADMIN43_DB_HOST", "").strip()
            base = os.getenv(
                "ADMIN43_DB_NAME", "vehiculo_iot"
            ).strip()
            certificado = os.getenv(
                "ADMIN43_DB_CA", ""
            ).strip()

            if not host or not certificado:
                raise RuntimeError(
                    "Para RDS configura ADMIN43_DB_HOST "
                    "y ADMIN43_DB_CA."
                )

            if not os.path.isfile(certificado):
                raise RuntimeError(
                    "No existe el certificado CA de RDS."
                )

            contexto_ssl = ssl.create_default_context(
                cafile=certificado
            )

            contexto_ssl.check_hostname = True
            contexto_ssl.verify_mode = ssl.CERT_REQUIRED

            parametros.update({
                "host": host,
                "port": 3306,
                "database": base,
                "ssl": contexto_ssl,
            })

        conexion = pymysql.connect(**parametros)

        try:
            yield conexion
        finally:
            conexion.close()

    # ==================================
    # MODELOS COMERCIALES
    # ==================================

    @classmethod
    def listar_modelos(cls):
        with cls.conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        id_modelo,
                        codigo,
                        nombre,
                        descripcion,
                        activo,
                        fecha_registro
                    FROM modelos_comerciales
                    ORDER BY id_modelo DESC
                """)

                return cursor.fetchall()

    @classmethod
    def crear_modelo(cls, modelo):
        datos = modelo.model_dump()

        with cls.conexion() as conexion:
            try:
                with conexion.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO modelos_comerciales
                        (
                            codigo,
                            nombre,
                            descripcion,
                            activo
                        )
                        VALUES (%s, %s, %s, %s)
                    """, (
                        datos["codigo"].strip().upper(),
                        datos["nombre"].strip(),
                        datos["descripcion"],
                        int(datos["activo"])
                    ))

                    id_modelo = cursor.lastrowid

                conexion.commit()

                return {
                    "id_modelo": id_modelo,
                    "mensaje": "Modelo registrado"
                }

            except Exception:
                conexion.rollback()
                raise

    @classmethod
    def actualizar_modelo(cls, id_modelo, modelo):
        cambios = modelo.model_dump(exclude_unset=True)

        permitidos = {
            "nombre",
            "descripcion",
            "activo"
        }

        cambios = {
            campo: valor
            for campo, valor in cambios.items()
            if campo in permitidos
        }

        if not cambios:
            raise ValueError("No hay campos para actualizar")

        if "activo" in cambios and cambios["activo"] is not None:
            cambios["activo"] = int(cambios["activo"])

        campos = ", ".join(
            f"`{campo}` = %s"
            for campo in cambios
        )

        parametros = list(cambios.values()) + [id_modelo]

        with cls.conexion() as conexion:
            try:
                with conexion.cursor() as cursor:
                    cursor.execute(
                        f"""
                        UPDATE modelos_comerciales
                        SET {campos}
                        WHERE id_modelo = %s
                        """,
                        parametros
                    )

                    afectados = cursor.rowcount

                conexion.commit()

                return {
                    "actualizados": afectados
                }

            except Exception:
                conexion.rollback()
                raise

    # ==================================
    # UNIDADES COMERCIALES
    # ==================================

    @classmethod
    def listar_unidades(cls):
        with cls.conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        u.id_unidad,
                        u.id_vehiculo,
                        v.nombre AS vehiculo,
                        u.identificador,
                        u.id_modelo,
                        m.nombre AS modelo,
                        u.estado_comercial,
                        u.fecha_registro
                    FROM unidades_comerciales u
                    INNER JOIN vehiculos v
                        ON v.id_vehiculo = u.id_vehiculo
                    INNER JOIN modelos_comerciales m
                        ON m.id_modelo = u.id_modelo
                    ORDER BY u.id_unidad DESC
                """)

                return cursor.fetchall()

    @classmethod
    def crear_unidad(cls, unidad):
        datos = unidad.model_dump()
        # Vehículo 1 ya está bajo un circuito de inventario supervisado.
        # No registrar una segunda unidad que luego se marque como exhibición.
        exigir_ruta_general_habilitada(datos['id_vehiculo'])
        # No permitir marcar como vendida una unidad sin asignacion real.
        validar_estado_y_asignacion(datos['estado_comercial'].value, False)

        with cls.conexion() as conexion:
            try:
                with conexion.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO unidades_comerciales
                        (
                            id_vehiculo,
                            id_modelo,
                            identificador,
                            estado_comercial
                        )
                        VALUES (%s, %s, %s, %s)
                    """, (
                        datos["id_vehiculo"],
                        datos["id_modelo"],
                        datos["identificador"].strip().upper(),
                        datos["estado_comercial"].value
                    ))

                    id_unidad = cursor.lastrowid

                conexion.commit()

                return {
                    "id_unidad": id_unidad,
                    "mensaje": "Unidad registrada"
                }

            except Exception:
                conexion.rollback()
                raise

    @classmethod
    def actualizar_unidad(cls, id_unidad, unidad):
        """Validar dueño y estado sobre la misma fila bloqueada antes de editar."""
        with cls.conexion() as conexion:
            try:
                with conexion.cursor() as cursor:
                    # Tomar el mismo candado transaccional que crear_asignacion.
                    cursor.execute(
                        """
                        SELECT id_vehiculo, estado_comercial
                        FROM unidades_comerciales
                        WHERE id_unidad = %s
                        FOR UPDATE
                        """,
                        (id_unidad,)
                    )
                    actual = cursor.fetchone()
                    if actual is None:
                        return {"actualizados": 0}

                    id_vehiculo = int(actual["id_vehiculo"])
                    exigir_ruta_general_habilitada(id_vehiculo)

                    cursor.execute(
                        """
                        SELECT id_asignacion
                        FROM asignaciones
                        WHERE id_vehiculo = %s
                          AND fecha_fin IS NULL
                        LIMIT 1
                        """,
                        (id_vehiculo,)
                    )
                    asignacion_vigente = bool(cursor.fetchone())
                    nuevo_estado = unidad.estado_comercial.value
                    validar_estado_y_asignacion(
                        nuevo_estado, asignacion_vigente
                    )

                    cursor.execute(
                        """
                        UPDATE unidades_comerciales
                        SET estado_comercial = %s
                        WHERE id_unidad = %s
                        """,
                        (nuevo_estado, id_unidad)
                    )
                    afectados = cursor.rowcount

                conexion.commit()
                return {"actualizados": afectados}

            except Exception:
                conexion.rollback()
                raise

    # ==================================
    # DIAGNOSTICO LOCAL
    # ==================================

    @classmethod
    def diagnostico(cls):
        with cls.conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        DATABASE() AS base_datos,
                        VERSION() AS version_mysql
                """)

                return cursor.fetchone()