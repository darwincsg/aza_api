"""
Router para endpoints de tickets y procesos

Cache:
- Detalle de ticket: 5 min (datos estables)
- Listado: 2 min (datos más dinámicos)
- Query param ?cache=false para forzar datos nuevos
"""
from fastapi import APIRouter, HTTPException, Query, Response
from typing import Optional
import time

from app.core.datalake import fetch_by_id_ticket, fetch_by_codigo_proceso, fetch_datalake_data
from app.core.cache_utils import cached_endpoint
from app.models.schemas import TicketDetailResponse, TicketMetaResponse, ListResponse, MetaResponse

router = APIRouter(prefix="/v1", tags=["Tickets y Procesos"])


@router.get("/tickets/{id_ticket}", response_model=TicketDetailResponse)
async def get_ticket_por_id(
    id_ticket: str,
    cache: bool = Query(default=True, description="Usar caché (default: True)"),
    response: Response = None,
):
    """
    Obtiene un ticket por su Id_Ticket.
    
    - **id_ticket**: ID del ticket (ej: "000000443476")
    - **cache**: Si False, omite el caché y trae datos frescos
    
    Cache: 5 minutos
    """
    start_time = time.time()
    
    # Función fetch asíncrona wrapper
    async def fetch():
        return fetch_by_id_ticket(id_ticket)
    
    result = await cached_endpoint(
        endpoint="tickets_detail",
        params={"id_ticket": id_ticket},
        fetch_fn=fetch,
        force_refresh=not cache,
        response=response,
    )
    
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Ticket con Id_Ticket={id_ticket} no encontrado"
        )
    
    elapsed = (time.time() - start_time) * 1000
    
    return TicketDetailResponse(
        data=result,
        meta=TicketMetaResponse(
            query_time_ms=elapsed,
            columns_returned=len(result)
        )
    )


@router.get("/procesos/{codigo_proceso}", response_model=TicketDetailResponse)
async def get_proceso_por_codigo(
    codigo_proceso: str,
    cache: bool = Query(default=True, description="Usar caché (default: True)"),
    response: Response = None,
):
    """
    Obtiene un proceso de pesaje por su N_Codigo_Proceso.
    
    - **codigo_proceso**: Código de proceso (ej: "000000000000892863")
    - **cache**: Si False, omite el caché y trae datos frescos
    
    Cache: 5 minutos
    """
    start_time = time.time()
    
    # Función fetch asíncrona wrapper
    async def fetch():
        return fetch_by_codigo_proceso(codigo_proceso)
    
    result = await cached_endpoint(
        endpoint="tickets_detail",
        params={"codigo_proceso": codigo_proceso},
        fetch_fn=fetch,
        force_refresh=not cache,
        response=response,
    )
    
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Proceso con N_Codigo_Proceso={codigo_proceso} no encontrado"
        )
    
    elapsed = (time.time() - start_time) * 1000
    
    return TicketDetailResponse(
        data=result,
        meta=TicketMetaResponse(
            query_time_ms=elapsed,
            columns_returned=len(result)
        )
    )


@router.get("", response_model=ListResponse)
async def list_tickets(
    fecha_desde: Optional[str] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[str] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    estado: Optional[str] = Query(default=None, description="Filtrar por estado"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
    ordenar_por: Optional[str] = Query(default="Fecha_Proceso DESC", description="Columna de ordenamiento"),
    cache: bool = Query(default=True, description="Usar caché (default: True)"),
    response: Response = None,
):
    """
    Lista tickets con filtros y paginación.
    
    Filtros disponibles:
    - **fecha_desde**: Fecha de inicio (formato YYYY-MM-DD)
    - **fecha_hasta**: Fecha de fin (formato YYYY-MM-DD)
    - **estado**: Estado del proceso (Finalizado, En Proceso, etc.)
    - **cache**: Si False, omite el caché y trae datos frescos
    
    Cache: 2 minutos
    """
    start_time = time.time()
    
    # Construir filtros para predicate pushdown
    filtros = {}
    if fecha_desde:
        filtros["Fecha_Proceso"] = (">=", fecha_desde)
    if fecha_hasta:
        filtros["Fecha_Proceso"] = ("<=", fecha_hasta)
    if estado:
        filtros["De_Estado_Proceso"] = estado
    
    # Columnas básicas para listado
    columnas = [
        "N_Codigo_Proceso",
        "Fecha_Proceso",
        "Hora_Proceso",
        "De_Estado_Proceso",
        "De_Patente",
        "Q_Peso_Bruto",
        "Q_Peso_Tara",
        "Q_Peso_Neto",
    ]
    
    # Función fetch asíncrona wrapper
    async def fetch():
        df = fetch_datalake_data(
            columnas=columnas,
            filtros=filtros if filtros else None,
            ordenar_por=ordenar_por,
            limite=limit,
            offset=offset
        )
        return df.to_dict(orient="records")
    
    data = await cached_endpoint(
        endpoint="tickets_list",
        params={
            "fecha_desde": fecha_desde,
            "fecha_hasta": fecha_hasta,
            "estado": estado,
            "limit": limit,
            "offset": offset,
            "ordenar_por": ordenar_por,
        },
        fetch_fn=fetch,
        force_refresh=not cache,
        response=response,
    )
    
    elapsed = (time.time() - start_time) * 1000
    
    # Nota: total real requeriría una query COUNT separada
    total = len(data)
    
    return ListResponse(
        data=data,
        meta=MetaResponse(
            total=total,
            limit=limit,
            offset=offset,
            has_more=len(data) == limit,
            query_time_ms=elapsed,
            filters_applied=[k for k in filtros.keys()]
        )
    )
