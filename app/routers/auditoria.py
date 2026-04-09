"""
Router para endpoints de auditoría de pesajes
"""
from fastapi import APIRouter, Query
from typing import Optional
import time

from app.core.datalake import fetch_datalake_data
from app.models.schemas import ListResponse, MetaResponse

router = APIRouter(prefix="/v1/auditoria", tags=["Auditoría"])


@router.get("/pesos", response_model=ListResponse)
async def get_auditoria_pesos(
    fecha_desde: Optional[str] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[str] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    estado: Optional[str] = Query(default=None, description="Filtrar por estado"),
    peso_neto_min: Optional[float] = Query(default=None, ge=0, description="Peso neto mínimo"),
    peso_neto_max: Optional[float] = Query(default=None, ge=0, description="Peso neto máximo"),
    radioactivo: Optional[str] = Query(default=None, description="Filtrar por flag radioactivo"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
    ordenar_por: Optional[str] = Query(default="Fecha_Proceso DESC", description="Columna de ordenamiento"),
):
    """
    Análisis financiero y de inventario.
    
    Proporciona los deltas de peso para el cálculo de tickets.
    
    Filtros disponibles:
    - **fecha_desde**: Fecha de inicio (formato YYYY-MM-DD)
    - **fecha_hasta**: Fecha de fin (formato YYYY-MM-DD)
    - **estado**: Estado del proceso
    - **peso_neto_min**: Peso neto mínimo (inclusive)
    - **peso_neto_max**: Peso neto máximo (inclusive)
    - **radioactivo**: Filtrar por flag de radiactividad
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
    if peso_neto_min is not None:
        filtros["Q_Peso_Neto"] = (">=", peso_neto_min)
        filters_applied.append("peso_neto_min")
    if peso_neto_max is not None:
        filtros["Q_Peso_Neto"] = ("<=", peso_neto_max)
        filters_applied.append("peso_neto_max")
    if radioactivo:
        filtros["Flg_Radioactivo"] = radioactivo
        filters_applied.append("radioactivo")
    
    # Columnas específicas para auditoría de pesos
    columnas = [
        "N_Codigo_Proceso",
        "Fecha_Proceso",
        "Hora_Proceso",
        "De_Estado_Proceso",
        "Q_Peso_Bruto",
        "Q_Peso_Tara",
        "Q_Peso_Neto",
        "De_Unidad_Peso_Bruto",
        "Flg_Radioactivo",
        "Flg_Es_Compra_Metalica",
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
