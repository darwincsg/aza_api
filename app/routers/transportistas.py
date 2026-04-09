"""
Router para endpoints de transportistas
"""
from fastapi import APIRouter, Query
from typing import Optional
import time

from app.core.datalake import fetch_datalake_data
from app.models.schemas import ListResponse, MetaResponse

router = APIRouter(prefix="/v1/transportistas", tags=["Transportistas"])


@router.get("", response_model=ListResponse)
async def get_transportistas(
    fecha_desde: Optional[str] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[str] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    estado: Optional[str] = Query(default=None, description="Filtrar por estado del proceso"),
    transportista: Optional[str] = Query(default=None, description="Filtrar por código de transportista"),
    chofer: Optional[str] = Query(default=None, description="Filtrar por código de chofer"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
    ordenar_por: Optional[str] = Query(default="Fecha_Proceso DESC", description="Columna de ordenamiento"),
):
    """
    Información de transportistas y choferes.
    
    Gestión de terceros involucrados en la operación.
    
    Columnas retornadas:
    - **De_Codigo_Transportista**: ID transportista
    - **De_Nombre_Transportista**: Nombre empresa
    - **De_Ciudad_Transportista**: Ciudad
    - **De_Clasificacion_Transportista**: Clasificación
    - **De_Codigo_Chofer**: ID chofer
    - **De_Nombre_Chofer**: Nombre chofer
    - **De_Rut_Chofer**: RUT chofer
    - **De_Patente**: Patente asociada
    - **N_Codigo_Proceso**: ID del pesaje
    - **Fecha_Proceso**: Fecha
    
    Filtros disponibles:
    - **fecha_desde**: Fecha de inicio (formato YYYY-MM-DD)
    - **fecha_hasta**: Fecha de fin (formato YYYY-MM-DD)
    - **estado**: Estado del proceso
    - **transportista**: Código del transportista
    - **chofer**: Código del chofer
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
    if transportista:
        filtros["De_Codigo_Transportista"] = transportista
        filters_applied.append("transportista")
    if chofer:
        filtros["De_Codigo_Chofer"] = chofer
        filters_applied.append("chofer")
    
    # Columnas específicas para transportistas
    columnas = [
        "De_Codigo_Transportista",
        "De_Nombre_Transportista",
        "De_Ciudad_Transportista",
        "De_Clasificacion_Transportista",
        "De_Codigo_Chofer",
        "De_Nombre_Chofer",
        "De_Rut_Chofer",
        "De_Patente",
        "N_Codigo_Proceso",
        "Fecha_Proceso",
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
