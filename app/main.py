"""
RH-Engine API - DataLake con Predicate Pushdown via DuckDB
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Union
import time

from app.core.config import get_settings
from app.core.rate_limiter import RateLimitMiddleware
from app.routers import tickets, logistica, operacion, auditoria, transportistas, resumen, admin
from app.routers import v2_tickets, v2_comercial, v2_proveedores, v2_materiales, v2_ordenes_compra, v2_fletes

# Obtener configuración
settings = get_settings()

# Crear aplicación FastAPI
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="""
## RH-Engine API - DataLake con Predicate Pushdown

API REST para consulta optimizada de datos de pesaje de camiones desde Azure DataLake.

### Características Clave

- **Predicate Pushdown**: Filtros se resuelven en DuckDB antes de transferir datos
- **Column Pruning**: Solo se descargan columnas solicitadas
- **Filtro Global**: `TRY_CAST(Id_Ticket AS BIGINT) > 0` (elimina ~56% de ruido)
- **Paginación**: limit/offset en el motor de datos
- **Query Time Tracking**: Todas las respuestas incluyen tiempo de ejecución

### Endpoints v1 (View_Pesaje_camion - 56 columnas)

- **Tickets**: Detalle completo de tickets y listado (con caché)
- **Logística**: Flota y categorías de vehículos (con caché)
- **Operación**: Estados y tipos de operación (con caché)
- **Auditoría**: Pesos y análisis financiero (con caché)
- **Transportistas**: Gestión de terceros y choferes (con caché)
- **Resumen**: KPIs y agregaciones para dashboards (con caché)

### Endpoints v2 (View_Ticket_chatarra - 102 columnas) 🆕

- **Tickets**: Ficha completa (102 cols), listado con filtros extendidos
- **Comercial**: Resumen ejecutivo, tiempos de ciclo, proyecciones
- **Proveedores**: Análisis de rendimiento, ranking, segmentación

### Administración

- **Health**: `/health`, `/health/detailed`
- **Métricas**: `/metrics`
- **Caché**: `/cache/status`, `/cache/clear`
    """,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configurar CORS (permitir todas las origenes en desarrollo)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configurar específicamente en producción
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Agregar rate limiting para endpoints v2
app.add_middleware(RateLimitMiddleware, enabled=settings.debug is False)


# Middleware para logging de requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
    return response


# Manejador de errores global
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": str(exc),
                "status": 500
            }
        }
    )


# Incluir routers
app.include_router(tickets.router)
app.include_router(logistica.router)
app.include_router(operacion.router)
app.include_router(auditoria.router)
app.include_router(transportistas.router)
app.include_router(resumen.router)
app.include_router(admin.router)

# Incluir routers v2 (View_Ticket_chatarra - 102 columnas)
app.include_router(v2_tickets.router)
app.include_router(v2_comercial.router)
app.include_router(v2_proveedores.router)
app.include_router(v2_materiales.router)
app.include_router(v2_ordenes_compra.router)
app.include_router(v2_fletes.router)


# Healthcheck endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Endpoint de healthcheck para monitoring.
    """
    return {
        "status": "healthy",
        "version": settings.api_version,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Endpoint raíz con información de la API.
    """
    return {
        "name": settings.api_title,
        "version": settings.api_version,
        "docs": "/docs",
        "health": "/health"
    }
