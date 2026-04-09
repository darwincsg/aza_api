"""
Router para endpoints de logística de flota
"""
from fastapi import APIRouter, Query
from typing import Optional
import time

from app.core.datalake import fetch_datalake_data
from app.models.schemas import ListResponse, MetaResponse

router = APIRouter(prefix="/v1/logistica", tags=["Logística"])


@router.get("/flota", response_model=ListResponse)
async def get_logistica_flota(
    fecha_desde: Optional[str] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[str] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    estado: Optional[str] = Query(default=None, description="Filtrar por estado del proceso"),
    categoria: Optional[str] = Query(default=None, description="Filtrar por categoría de camión"),
    patente: Optional[str] = Query(default=None, description="Filtrar por patente (soporta wildcards con *)"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
    ordenar_por: Optional[str] = Query(default="Fecha_Proceso DESC", description="Columna de ordenamiento"),
):
    """
    Categorías de vehículos y trazabilidad de llegada.
    
    Útil para análisis de capacidad y tipos de camiones en planta.
    
    Filtros disponibles:
    - **fecha_desde**: Fecha de inicio (formato YYYY-MM-DD)
    - **fecha_hasta**: Fecha de fin (formato YYYY-MM-DD)
    - **estado**: Estado del proceso (Finalizado, En Proceso, etc.)
    - **categoria**: Código de categoría de camión
    - **patente**: Patente del vehículo (soporta wildcards: *ABC* contiene ABC, ABC* empieza con ABC)
    """
    start_time = time.time()
    
    # Construir filtros para predicate pushdown
    filtros = {}
    filters_applied = []
    
    if fecha_desde:
        filtros["Fecha_Proceso"] = (">=", fecha_desde)
        filters_applied.append("fecha_desde")
    if fecha_hasta:
        filtros["Fecha_Proceso"] = ("<=", fecha_hasta)
        filters_applied.append("fecha_hasta")
    if estado:
        filtros["De_Estado_Proceso"] = estado
        filters_applied.append("estado")
    if categoria:
        filtros["De_Codigo_Categoria_Camion"] = categoria
        filters_applied.append("categoria")
    if patente:
        filtros["De_Patente"] = patente
        filters_applied.append("patente")
    
    # Columnas específicas para logística de flota
    columnas = [
        "N_Codigo_Proceso",
        "Fecha_Proceso",
        "Hora_Proceso",
        "De_Estado_Proceso",
        "De_Codigo_Categoria_Camion",
        "De_Categoria_Camion",
        "De_Patente",
    ]
    
    df = fetch_datalake_data(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por=ordenar_por,
        limite=limit,
        offset=offset
    )
    
    elapsed = (time.time() - start_time) * 1000
    
    # Convertir DataFrame a lista de diccionarios
    data = df.to_dict(orient="records")
    
    # Nota: total real requeriría una query COUNT separada
    total = len(data)
    
    return ListResponse(
        data=data,
        meta=MetaResponse(
            total=total,
            limit=limit,
            offset=offset,
            has_more=len(df) == limit,
            query_time_ms=elapsed,
            filters_applied=filters_applied
        )
    )
