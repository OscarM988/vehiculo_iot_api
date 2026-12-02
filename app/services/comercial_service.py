"""
EXCAVADORA-ARMO - Practica 4.3

Clientes, asignaciones y auditoria.
Base exclusiva: vehiculo_iot_prueba_43.
"""

import secrets

import pymysql

from app.core.admin_security import AdminSecurity
from app.core.guardia_comercial_43 import exigir_ruta_general_habilitada
from app.services.administracion_service import AdministracionService


class ConflictoComercial(Exception):
    pass


class NoEncontradoComercial(Exception):
    pass


class ComercialService:

    @staticmethod
    def auditar(cursor, administrador, accion, recurso, id_recurso, detalle):
        cursor.execute(
            """
            INSERT INTO auditoria
            (id_usuario, actor, accion, recurso,
             id_recurso, resultado, detalle)
            VALUES (%s, %s, %s, %s, %s, 'exito', %s)
            """,
            (
                administrador,
                f"administrador:{administrador}",
                accion,
                recurso,
                str(id_recurso),
                detalle
            )
        )

    @classmethod
    def listar_clientes(cls):
        with AdministracionService.conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id_usuario, nombre, correo,
                           rol, activo, fecha_registro
                    FROM usuarios
                    WHERE rol = 'usuario'
                    ORDER BY id_usuario DESC
                    """
                )
                return cursor.fetchall()

    @classmethod
    def crear_cliente(cls, datos, administrador):
        nombre = datos.nombre.strip()
        correo = datos.correo.strip().lower()

        if not nombre or not correo:
            raise ValueError("Nombre y correo requeridos")

        # Cuenta sin acceso hasta implementar
        # una activacion segura del comprador.
        secreto_aleatorio = secrets.token_urlsafe(48)
        password_hash = AdminSecurity.generar_hash(
            secreto_aleatorio
        )

        with AdministracionService.conexion() as conexion:
            try:
                with conexion.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO usuarios
                        (nombre, correo, password_hash, rol, activo)
                        VALUES (%s, %s, %s, 'usuario', 0)
                        """,
                        (nombre, correo, password_hash)
                    )
                    id_cliente = cursor.lastrowid

                    cls.auditar(
                        cursor, administrador,
                        "CREAR", "cliente", id_cliente,
                        "Cliente pendiente de activacion"
                    )

                conexion.commit()
                return {
                    "id_cliente": id_cliente,
                    "mensaje": "Cliente registrado",
                    "acceso": "pendiente_de_activacion"
                }

            except pymysql.err.IntegrityError:
                conexion.rollback()
                raise ConflictoComercial(
                    "El correo ya esta registrado"
                )
            except Exception:
                conexion.rollback()
                raise

    @classmethod
    def listar_asignaciones(cls):
        with AdministracionService.conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        a.id_asignacion,
                        a.id_vehiculo,
                        u.identificador,
                        a.id_usuario AS id_cliente,
                        c.nombre AS cliente,
                        c.correo,
                        a.fecha_inicio,
                        a.fecha_fin,
                        a.observaciones,
                        CASE
                            WHEN a.fecha_fin IS NULL
                            THEN 'vigente'
                            ELSE 'finalizada'
                        END AS estado
                    FROM asignaciones a
                    INNER JOIN usuarios c
                        ON c.id_usuario = a.id_usuario
                    LEFT JOIN unidades_comerciales u
                        ON u.id_vehiculo = a.id_vehiculo
                    ORDER BY a.id_asignacion DESC
                    """
                )
                return cursor.fetchall()

    @classmethod
    def crear_asignacion(cls, datos, administrador):
        # La ruta generica no puede gestionar la unidad física 1,
        # ni siquiera si el archivo ADMIN-DEMO43 desapareciera.
        exigir_ruta_general_habilitada(datos.id_vehiculo)
        with AdministracionService.conexion() as conexion:
            try:
                with conexion.cursor() as cursor:
                    # Bloquear unidad para evitar dos
                    # asignaciones simultaneas.
                    cursor.execute(
                        """
                        SELECT id_unidad, estado_comercial
                        FROM unidades_comerciales
                        WHERE id_vehiculo = %s
                        FOR UPDATE
                        """,
                        (datos.id_vehiculo,)
                    )
                    unidad = cursor.fetchone()

                    if not unidad:
                        raise NoEncontradoComercial(
                            "La unidad comercial no existe"
                        )

                    if unidad["estado_comercial"] != "disponible":
                        raise ConflictoComercial(
                            "La unidad no esta disponible"
                        )

                    cursor.execute(
                        """
                        SELECT id_usuario
                        FROM usuarios
                        WHERE id_usuario = %s
                          AND rol = 'usuario'
                          AND activo = 1
                        LIMIT 1
                        """,
                        (datos.id_usuario,)
                    )

                    if not cursor.fetchone():
                        raise NoEncontradoComercial(
                            "El comprador no existe"
                        )

                    cursor.execute(
                        """
                        SELECT id_asignacion
                        FROM asignaciones
                        WHERE id_vehiculo = %s
                          AND fecha_fin IS NULL
                        LIMIT 1
                        """,
                        (datos.id_vehiculo,)
                    )

                    if cursor.fetchone():
                        raise ConflictoComercial(
                            "El vehiculo ya tiene propietario vigente"
                        )

                    cursor.execute(
                        """
                        INSERT INTO asignaciones
                        (id_vehiculo, id_usuario, observaciones)
                        VALUES (%s, %s, %s)
                        """,
                        (
                            datos.id_vehiculo,
                            datos.id_usuario,
                            datos.observaciones
                        )
                    )
                    id_asignacion = cursor.lastrowid

                    cursor.execute(
                        """
                        UPDATE unidades_comerciales
                        SET estado_comercial = 'asignado'
                        WHERE id_vehiculo = %s
                        """,
                        (datos.id_vehiculo,)
                    )

                    cls.auditar(
                        cursor, administrador,
                        "ASIGNAR", "vehiculo",
                        datos.id_vehiculo,
                        f"Asignacion {id_asignacion}"
                    )

                conexion.commit()
                return {
                    "id_asignacion": id_asignacion,
                    "mensaje": "Vehiculo asignado"
                }

            except pymysql.err.IntegrityError:
                conexion.rollback()
                raise ConflictoComercial(
                    "Asignacion duplicada o referencia invalida"
                )
            except Exception:
                conexion.rollback()
                raise

    @classmethod
    def finalizar_asignacion(cls, id_asignacion, administrador):
        with AdministracionService.conexion() as conexion:
            try:
                with conexion.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT id_vehiculo
                        FROM asignaciones
                        WHERE id_asignacion = %s
                        """,
                        (id_asignacion,)
                    )
                    asignacion = cursor.fetchone()

                    if not asignacion:
                        raise NoEncontradoComercial(
                            "Asignacion inexistente"
                        )

                    id_vehiculo = asignacion["id_vehiculo"]
                    # Antes de cualquier escritura: no finalizar titularidad
                    # del vehículo 1 por una ruta genérica (sin rearme físico).
                    exigir_ruta_general_habilitada(id_vehiculo)

                    cursor.execute(
                        """
                        SELECT id_unidad
                        FROM unidades_comerciales
                        WHERE id_vehiculo = %s
                        FOR UPDATE
                        """,
                        (id_vehiculo,)
                    )

                    if not cursor.fetchone():
                        raise NoEncontradoComercial(
                            "Unidad comercial inexistente"
                        )

                    cursor.execute(
                        """
                        SELECT fecha_fin
                        FROM asignaciones
                        WHERE id_asignacion = %s
                        FOR UPDATE
                        """,
                        (id_asignacion,)
                    )
                    registro = cursor.fetchone()

                    if registro["fecha_fin"] is not None:
                        raise ConflictoComercial(
                            "La asignacion ya fue finalizada"
                        )

                    cursor.execute(
                        """
                        UPDATE asignaciones
                        SET fecha_fin = UTC_TIMESTAMP()
                        WHERE id_asignacion = %s
                          AND fecha_fin IS NULL
                        """,
                        (id_asignacion,)
                    )

                    cursor.execute(
                        """
                        UPDATE unidades_comerciales
                        SET estado_comercial = 'disponible'
                        WHERE id_vehiculo = %s
                        """,
                        (id_vehiculo,)
                    )

                    cls.auditar(
                        cursor, administrador,
                        "FINALIZAR", "asignacion",
                        id_asignacion,
                        "Asignacion finalizada"
                    )

                conexion.commit()
                return {
                    "mensaje": "Asignacion finalizada",
                    "id_asignacion": id_asignacion
                }

            except Exception:
                conexion.rollback()
                raise

    @classmethod
    def listar_auditoria(cls, limite=50):
        with AdministracionService.conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id_auditoria, id_usuario, actor,
                           accion, recurso, id_recurso,
                           resultado, detalle, fecha_hora
                    FROM auditoria
                    ORDER BY id_auditoria DESC
                    LIMIT %s
                    """,
                    (limite,)
                )
                return cursor.fetchall()