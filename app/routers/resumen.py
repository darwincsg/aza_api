"""
Router para endpoints de resumen/dashboard

Cache: 1 minuto (KPIs cambian frecuentemente)
Query param ?cache=false para forzar datos nuevos
"""
from fastapi import APIRouter, Query, Response
from typing import Optional
import time

from app.core.datalake import fetch_aggregated_data
from app.core.cache_utils import cached_endpoint
from app.models.schemas import ResumenResponse, ResumenMetaResponse

router = APIRouter(prefix="/v1/resumen", tags=["Resumen"])


@router.get("", response_model=ResumenResponse)
async def get_resumen(
    fecha_desde: Optional[str] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[str] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    cache: bool = Query(default=True, description="Usar caché (default: True)"),
    response: Response = None,
):
    """
    KPIs y agregaciones pre-calculadas para dashboards.
    
    Proporciona métricas rápidas sin descargar datos crudos:
    - Total de pesajes
    - Peso neto total
    - Peso neto promedio
    - Patentes únicas
    - Transportistas activos
    - Centros activos
    
    Filtros disponibles:
    - **fecha_desde**: Fecha de inicio (formato YYYY-MM-DD)
    - **fecha_hasta**: Fecha de fin (formato YYYY-MM-DD)
    - **cache**: Si False, omite el caché y trae datos frescos
    
    Cache: 1 minuto (KPIs cambian frecuentemente)
    """
    start_time = time.time()
    
    # Construir filtros para predicate pushdown
    filtros = {}
    periodo = {}
    
    if fecha_desde:
        filtros["Fecha_Proceso"] = (">=", fecha_desde)
        periodo["desde"] = fecha_desde
    if fecha_hasta:
        filtros["Fecha_Proceso"] = ("<=", fecha_hasta)
        periodo["hasta"] = fecha_hasta
    
    # Agregaciones para KPIs
    aggregations = [
        "COUNT(*) as total_pesajes",
        "SUM(Q_Peso_Neto) as peso_neto_total",
        "AVG(Q_Peso_Neto) as peso_neto_promedio",
        "COUNT(DISTINCT De_Patente) as patentes_unicas",
        "COUNT(DISTINCT De_Codigo_Transportista) as transportistas_activos",
        "COUNT(DISTINCT De_Codigo_Centro) as centros_activos",
    ]
    
    # Función fetch asíncrona wrapper
    async def fetch():
        return fetch_aggregated_data(
            aggregations=aggregations,
            filtros=filtros if filtros else None
        )
    
    data = await cached_endpoint(
        endpoint="resumen",
        params={
            "fecha_desde": fecha_desde,
            "fecha_hasta": fecha_hasta,
        },
        fetch_fn=fetch,
        force_refresh=not cache,
        response=response,
    )
    
    elapsed = (time.time() - start_time) * 1000
    
    return ResumenResponse(
        data=data,
        meta=ResumenMetaResponse(
            periodo=periodo,
            query_time_ms=elapsed
        )
    )
