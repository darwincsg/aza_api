"""
Router para métricas, healthcheck y administración del caché
"""
from fastapi import APIRouter, Query
from typing import Optional
import time
import duckdb

from app.core.config import get_settings
from app.core.cache import get_cache
from app.core.datalake import build_parquet_url

router = APIRouter(tags=["Administración"])


@router.get("/health")
async def health_check():
    """
    Healthcheck básico para monitoring.
    """
    settings = get_settings()
    
    return {
        "status": "healthy",
        "version": settings.api_version,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cache_enabled": settings.cache_enabled,
    }


@router.get("/health/detailed")
async def health_check_detailed():
    """
    Healthcheck avanzado con verificación de conexiones.
    
    Verifica:
    - Conexión a Azure Storage (accesibilidad del parquet)
    - Estado del caché
    - Funcionamiento de DuckDB
    - Latencia de consulta básica
    """
    settings = get_settings()
    checks = {}
    overall_healthy = True
    
    # 1. Verificar DuckDB
    try:
        start = time.time()
        con = duckdb.connect()
        con.execute("SELECT 1")
        duckdb_latency = (time.time() - start) * 1000
        checks["duckdb"] = {
            "status": "healthy",
            "latency_ms": round(duckdb_latency, 2)
        }
    except Exception as e:
        checks["duckdb"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_healthy = False
    
    # 2. Verificar caché
    try:
        cache = get_cache(settings.cache_max_size)
        cache_status = cache.get_status()
        checks["cache"] = {
            "status": "healthy",
            "size": cache_status["metrics"]["size"],
            "hit_rate": cache_status["metrics"]["hit_rate"],
            "max_size": settings.cache_max_size,
        }
    except Exception as e:
        checks["cache"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_healthy = False
    
    # 3. Verificar conexión Azure (solo accesibilidad)
    try:
        start = time.time()
        con = duckdb.connect()
        con.execute("INSTALL httpfs; LOAD httpfs;")
        
        # Query mínima para verificar accesibilidad
        url = build_parquet_url()
        test_query = f"SELECT COUNT(*) FROM read_parquet('{url}') LIMIT 1"
        con.execute(test_query)
        
        azure_latency = (time.time() - start) * 1000
        checks["azure_storage"] = {
            "status": "healthy",
            "latency_ms": round(azure_latency, 2),
            "url": settings.azure_storage_url
        }
    except Exception as e:
        checks["azure_storage"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        overall_healthy = False
    
    # 4. Configuración
    checks["configuration"] = {
        "cache_enabled": settings.cache_enabled,
        "debug_mode": settings.debug,
        "parquet_path": settings.parquet_path,
    }
    
    return {
        "status": "healthy" if overall_healthy else "unhealthy",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "version": settings.api_version,
        "checks": checks,
    }


@router.get("/metrics")
async def get_metrics():
    """
    Métricas para Prometheus/monitoring.
    
    Formato: Métricas estándar de caché y rendimiento.
    """
    settings = get_settings()
    cache = get_cache(settings.cache_max_size)
    cache_metrics = cache.get_status()
    
    return {
        "cache": {
            "hits": cache_metrics["metrics"]["hits"],
            "misses": cache_metrics["metrics"]["misses"],
            "evictions": cache_metrics["metrics"]["evictions"],
            "writes": cache_metrics["metrics"]["writes"],
            "hit_rate": cache_metrics["metrics"]["hit_rate"],
            "size": cache_metrics["metrics"]["size"],
            "max_size": cache_metrics["metrics"]["max_size"],
        },
        "config": {
            "cache_enabled": settings.cache_enabled,
            "cache_max_size": settings.cache_max_size,
        },
        "uptime": {
            "note": "Usar timestamp de inicio del servidor para calcular"
        }
    }


@router.get("/cache/status")
async def cache_status():
    """
    Estado detallado del caché.
    
    Muestra:
    - Métricas (hits, misses, hit rate)
    - Top 10 entradas más usadas
    - Configuración actual
    """
    settings = get_settings()
    cache = get_cache(settings.cache_max_size)
    
    return {
        "enabled": settings.cache_enabled,
        "max_size": settings.cache_max_size,
        "ttl_config": settings.cache_ttl_config,
        **cache.get_status()
    }


@router.post("/cache/clear")
async def cache_clear(
    confirm: bool = Query(default=False, description="Confirmar limpieza (required: true)")
):
    """
    Limpia todo el caché.
    
    Requiere `?confirm=true` para ejecutar.
    """
    if not confirm:
        return {
            "status": "cancelled",
            "message": "Use ?confirm=true para limpiar el caché"
        }
    
    cache = get_cache()
    cache.clear()
    
    return {
        "status": "success",
        "message": "Caché limpiado correctamente"
    }


@router.delete("/cache/key/{key}")
async def cache_delete_key(key: str):
    """
    Elimina una entrada específica del caché por su key.
    """
    cache = get_cache()
    deleted = cache.delete(key)
    
    return {
        "status": "success" if deleted else "not_found",
        "key": key[:50] + "..." if len(key) > 50 else key,
        "deleted": deleted
    }
