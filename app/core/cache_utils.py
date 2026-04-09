"""
Utilidades de caché para endpoints

Uso:
    from app.core.cache_utils import cached_endpoint, get_cache, generate_query_key
    
    @router.get("/endpoint")
    async def get_endpoint(cache: bool = True):
        result = await cached_endpoint(
            endpoint="logistica",
            params={"fecha_desde": "2026-04-01"},
            fetch_fn=fetch_data,
            force_refresh=not cache
        )
        return result
"""
from typing import Any, Callable, Dict, Optional
import time
from fastapi import Response

from app.core.cache import get_cache, generate_query_key, DEFAULT_TTL_CONFIG
from app.core.config import get_settings


async def cached_endpoint(
    endpoint: str,
    params: Dict[str, Any],
    fetch_fn: Callable,
    force_refresh: bool = False,
    response: Optional[Response] = None,
) -> Any:
    """
    Ejecuta una query con caché.
    
    Args:
        endpoint: Tipo de endpoint (tickets_detail, logistica, etc.)
        params: Parámetros de la query para generar el key
        fetch_fn: Función asíncrona que ejecuta la query real
        force_refresh: Si True, omite el caché y fuerza nueva consulta
        response: Objeto Response para agregar headers de caché
    
    Returns:
        Resultado de fetch_fn (desde caché o ejecutado)
    """
    settings = get_settings()
    
    # Verificar si caché está habilitado
    if not settings.cache_enabled or force_refresh:
        if response:
            response.headers["X-Cache-Status"] = "MISS"
            response.headers["X-Cache-Reason"] = "disabled_or_refresh"
        return await fetch_fn()
    
    # Generar key único
    cache_key = generate_query_key(endpoint, params)
    
    # Intentar obtener del caché
    cache = get_cache(settings.cache_max_size)
    entry = cache.get(cache_key)
    
    if entry is not None:
        # HIT
        if response:
            response.headers["X-Cache-Status"] = "HIT"
            response.headers["X-Cache-TTL"] = str(entry.remaining_ttl)
            response.headers["Cache-Control"] = f"public, max-age={entry.remaining_ttl}"
        return entry.data
    
    # MISS - ejecutar fetch
    result = await fetch_fn()
    
    # Guardar en caché
    ttl = settings.cache_ttl_config.get(endpoint, 120)
    cache.set(cache_key, result, ttl)
    
    if response:
        response.headers["X-Cache-Status"] = "MISS"
        response.headers["X-Cache-TTL"] = str(ttl)
        response.headers["Cache-Control"] = f"public, max-age={ttl}"
    
    return result


def get_cache_headers(
    status: str,
    ttl: int,
    reason: Optional[str] = None,
) -> Dict[str, str]:
    """
    Genera headers estándar para respuestas con caché.
    
    Args:
        status: "HIT" o "MISS"
        ttl: TTL en segundos
        reason: Razón del miss (opcional)
    
    Returns:
        Diccionario de headers
    """
    headers = {
        "X-Cache-Status": status,
        "X-Cache-TTL": str(ttl),
        "Cache-Control": f"public, max-age={ttl}",
    }
    
    if reason:
        headers["X-Cache-Reason"] = reason
    
    return headers


# Mapeo de endpoints a sus TTLs
ENDPOINT_TTL_MAP = {
    # v1 (View_Pesaje_camion)
    "tickets_detail": "tickets_detail",
    "tickets_list": "tickets_list",
    "logistica_flota": "logistica",
    "operacion_estados": "operacion",
    "auditoria_pesos": "auditoria",
    "transportistas": "transportistas",
    "resumen": "resumen",
    # v2 (View_Ticket_chatarra)
    "v2_tickets_detail": "v2_tickets_detail",
    "v2_tickets_list": "v2_tickets_list",
    "v2_comercial_resumen": "v2_comercial_resumen",
    "v2_comercial_tiempos": "v2_comercial_tiempos",
    "v2_proveedores": "v2_proveedores",
    "v2_materiales": "v2_materiales",
    "v2_ordenes": "v2_ordenes",
    "v2_fletes": "v2_fletes",
}
