
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import (
    vehiculos,
    comandos,
    estado,
    historial,
    demos,
    websocket,
    armodevice_stop_43,
    puente_fisico_43,
    auth,
    admin_auth,
    administracion,
    comercial,
)

app = FastAPI(
    title="API Vehículo IoT",
    description="Prácticas 2.5, 4.1, 4.2 y 4.3 - EXCAVADORA-ARMO",
    version="1.0.0",
)

# ---------------------------------------------
# CONFIGURACIÓN CORS - GITHUB PAGES
# ---------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://oscarm988.github.io"
    ],
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "DELETE"
    ],
    allow_headers=[
        "Content-Type",
        "X-API-Key",
        "Authorization"
    ]
)

# ---------------------------------------------
# ROUTERS ORIGINALES - SIN CAMBIOS
# ---------------------------------------------

app.include_router(vehiculos.router)
app.include_router(comandos.router)
app.include_router(estado.router)
app.include_router(historial.router)
app.include_router(demos.router)
app.include_router(websocket.router)
# Rutas de parada lógica V17.4J; acceso denegado sin configuración explícita.
# NO habilitan movimiento ni rearme físico.
app.include_router(armodevice_stop_43.router)
app.include_router(puente_fisico_43.router)
app.include_router(auth.router)

# ---------------------------------------------
# PRÁCTICA 4.3 - ADMINISTRACIÓN
# ---------------------------------------------

app.include_router(admin_auth.router)
app.include_router(administracion.router)
app.include_router(comercial.router)

# ---------------------------------------------
# ENDPOINT PRINCIPAL
# ---------------------------------------------

@app.get("/", tags=["General"])
def inicio():
    return {
        "mensaje": "API Vehículo IoT funcionando correctamente",
        "estado": "activo"
    }
