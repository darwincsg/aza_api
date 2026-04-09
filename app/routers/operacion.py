"""
Router para endpoints de estado operativo
"""
from fastapi import APIRouter, Query
from typing import Optional
import time

from app.core.datalake import fetch_datalake_data
from app.models.schemas import ListResponse, MetaResponse

router = APIRouter(prefix="/v1/operacion", tags=["Operación"])


@router.get("/estados", response_model=ListResponse)
async def get_operacion_estados(
    fecha_desde: Optional[str] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[str] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    estado: Optional[str] = Query(default=None, description="Filtrar por estado"),
    tipo_operacion: Optional[str] = Query(default=None, description="Filtrar por tipo de operación"),
    centro: Optional[str] = Query(default=None, description="Filtrar por código de centro"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
    ordenar_por: Optional[str] = Query(default="Fecha_Proceso DESC", description="Columna de ordenamiento"),
):
    """
    Monitoreo del flujo de trabajo y tipos de operación realizados.
    
    Tracking de operaciones (Entrada/Salida de material).
    
    Filtros disponibles:
    - **fecha_desde**: Fecha de inicio (formato YYYY-MM-DD)
    - **fecha_hasta**: Fecha de fin (formato YYYY-MM-DD)
    - **estado**: Estado del proceso
    - **tipo_operacion**: Tipo de operación (Compra, Traslado, Venta)
    - **centro**: Código del centro de operación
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
    if tipo_operacion:
        filtros["De_Tipo_Operacion"] = tipo_operacion
        filters_applied.append("tipo_operacion")
    if centro:
        filtros["De_Codigo_Centro"] = centro
        filters_applied.append("centro")
    
    # Columnas específicas para estado operativo
    columnas = [
        "N_Codigo_Proceso",
        "Fecha_Proceso",
        "Hora_Proceso",
        "De_Estado_Proceso",
        "De_Tipo_Operacion",
        "De_Nombre_Centro",
        "De_Codigo_Centro",
        "De_Procedencia_Proceso",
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
