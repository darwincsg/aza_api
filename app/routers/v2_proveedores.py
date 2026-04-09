"""
Router v2 para endpoints de Proveedores - View_Ticket_chatarra
Análisis de rendimiento por proveedor, zona, región
"""
from fastapi import APIRouter, Query
from typing import Optional
import time
from datetime import date
import pandas as pd
from decimal import Decimal

from app.core.datalake import fetch_datalake_data_v2, fetch_aggregated_data_v2
from app.models.schemas_v2 import V2ListResponse, V2MetaResponse

router = APIRouter(prefix="/v2/proveedores", tags=["v2 - Proveedores"])


def sanitize_value(value):
    """Convierte valores no serializables a tipos Python nativos"""
    if value is None:
        return None
    if hasattr(value, 'item'):  # numpy types
        return value.item()
    if isinstance(value, Decimal):
        return float(value)
    if pd.isna(value):
        return None
    return value


def sanitize_dict(data: dict) -> dict:
    """Sanitiza todos los valores de un diccionario"""
    return {k: sanitize_value(v) for k, v in data.items()}


@router.get("/analisis", response_model=V2ListResponse)
async def analisis_proveedores(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    cod_proveedor: Optional[str] = Query(default=None, description="Código específico de proveedor"),
    region: Optional[str] = Query(default=None, description="Región del proveedor"),
    zona: Optional[str] = Query(default=None, description="Zona del proveedor"),
    clasificacion_prov: Optional[str] = Query(default=None, description="Clasificación del proveedor"),
    segmento_prov: Optional[str] = Query(default=None, description="Segmento del proveedor"),
    tipo_prov: Optional[str] = Query(default=None, description="Tipo de proveedor"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Análisis de proveedores por zona, volumen, calidad y eficiencia.
    
    Retorna datos consolidados por proveedor incluyendo:
    - Información geográfica (región, zona, población)
    - Clasificación y segmento
    - Volumen de tickets y material
    - Valorización total
    - Tiempos promedio de entrega
    - Eficiencia
    """
    start_time = time.time()
    
    # Construir filtros
    filtros = {}
    filtros_applied = []
    
    if fecha_desde:
        filtros["fecha"] = (">=", fecha_desde.strftime("%Y-%m-%d"))
        filtros_applied.append("fecha_desde")
    
    if fecha_hasta:
        filtros["fecha"] = ("<=", fecha_hasta.strftime("%Y-%m-%d"))
        filtros_applied.append("fecha_hasta")
    
    if cod_proveedor:
        filtros["cod_proveedor"] = cod_proveedor
        filtros_applied.append("cod_proveedor")
    
    if region:
        filtros["region_proveedor"] = region
        filtros_applied.append("region")
    
    if zona:
        filtros["zona_proveedor"] = zona
        filtros_applied.append("zona")
    
    if clasificacion_prov:
        filtros["clasificacion_prov"] = clasificacion_prov
        filtros_applied.append("clasificacion_prov")
    
    if segmento_prov:
        filtros["segmento_prov"] = segmento_prov
        filtros_applied.append("segmento_prov")
    
    if tipo_prov:
        filtros["tipo_prov"] = tipo_prov
        filtros_applied.append("tipo_prov")
    
    # Columnas para análisis de proveedores
    columnas = [
        "cod_proveedor", "proveedor", "rut_proveedor",
        "region_proveedor", "zona_proveedor", "poblacion_proveedor",
        "clasificacion_prov", "segmento_prov", "tipo_prov",
        "ticket", "cantidad_material", "valor_total",
        "tiempo_ciclo_procesado_min", "fecha",
    ]
    
    df = fetch_datalake_data_v2(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por="fecha DESC",
        limite=limit * 10,  # Más registros para agrupar mejor
        offset=offset,
    )
    
    # Agrupar por proveedor
    if len(df) > 0:
        proveedores_dict = {}
        
        for _, row in df.iterrows():
            cod = str(row.get("cod_proveedor", "UNKNOWN"))
            
            if cod not in proveedores_dict:
                proveedores_dict[cod] = {
                    "cod_proveedor": cod,
                    "proveedor": row.get("proveedor", ""),
                    "rut_proveedor": row.get("rut_proveedor", ""),
                    "region": row.get("region_proveedor", ""),
                    "zona": row.get("zona_proveedor", ""),
                    "poblacion": row.get("poblacion_proveedor", ""),
                    "clasificacion_prov": row.get("clasificacion_prov", ""),
                    "segmento_prov": row.get("segmento_prov", ""),
                    "tipo_prov": row.get("tipo_prov", ""),
                    "tickets_mes": 0,
                    "cantidad_material_kg": 0.0,
                    "valor_total_clp": 0.0,
                    "tiempos_ciclo": [],
                }
            
            proveedores_dict[cod]["tickets_mes"] += 1
            
            # Sumar cantidades
            try:
                cantidad = float(row.get("cantidad_material", 0) or 0)
                proveedores_dict[cod]["cantidad_material_kg"] += cantidad
            except (ValueError, TypeError):
                pass
            
            try:
                valor = float(row.get("valor_total", 0) or 0)
                proveedores_dict[cod]["valor_total_clp"] += valor
            except (ValueError, TypeError):
                pass
            
            try:
                tiempo = float(row.get("tiempo_ciclo_procesado_min", 0) or 0)
                if tiempo > 0:
                    proveedores_dict[cod]["tiempos_ciclo"].append(tiempo)
            except (ValueError, TypeError):
                pass
        
        # Calcular promedios y eficiencia
        data = []
        for cod, prov in proveedores_dict.items():
            # Calcular promedio de tiempo de ciclo
            tiempos = prov["tiempos_ciclo"]
            promedio_tiempo = sum(tiempos) / len(tiempos) if tiempos else 0
            
            # Eficiencia estimada (basado en tiempo vs un benchmark de 180 min)
            benchmark = 180
            eficiencia = min(100, (benchmark / promedio_tiempo * 100)) if promedio_tiempo > 0 else 100
            
            data.append(sanitize_dict({
                "cod_proveedor": cod,
                "proveedor": prov["proveedor"],
                "rut_proveedor": prov["rut_proveedor"],
                "region": prov["region"],
                "zona": prov["zona"],
                "poblacion": prov["poblacion"],
                "clasificacion_prov": prov["clasificacion_prov"],
                "segmento_prov": prov["segmento_prov"],
                "tipo_prov": prov["tipo_prov"],
                "tickets_mes": prov["tickets_mes"],
                "cantidad_material_kg": round(prov["cantidad_material_kg"], 2),
                "valor_total_clp": round(prov["valor_total_clp"], 2),
                "promedio_tiempo_entrega_min": round(promedio_tiempo, 2),
                "eficiencia_pct": round(eficiencia, 2),
            }))
        
        # Ordenar por valor total
        data.sort(key=lambda x: x["valor_total_clp"], reverse=True)
        
        # Aplicar paginación
        data_paginada = data[offset:offset + limit]
    else:
        data_paginada = []
    
    elapsed = (time.time() - start_time) * 1000
    
    return {
        "data": data_paginada,
        "meta": {
            "total": len(data),
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < len(data),
            "query_time_ms": round(elapsed, 2),
            "filters_applied": filtros_applied
        }
    }


@router.get("/ranking", response_model=V2ListResponse)
async def ranking_proveedores(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    por: str = Query(default="valor", description="Ordenar por: valor, volumen, eficiencia"),
    limit: int = Query(default=20, ge=1, le=100, description="Top N proveedores"),
):
    """
    Ranking de proveedores por valor, volumen o eficiencia.
    
    Útil para identificar proveedores clave y oportunidades de mejora.
    """
    start_time = time.time()
    
    # Reutilizar la lógica de análisis
    resultado = await analisis_proveedores(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        limit=1000,  # Traer todos para hacer ranking
        offset=0,
    )
    
    # resultado es un dict, no un objeto Pydantic
    data = resultado["data"]
    
    # Ordenar según criterio
    if por == "volumen":
        data.sort(key=lambda x: x["cantidad_material_kg"], reverse=True)
    elif por == "eficiencia":
        data.sort(key=lambda x: x["eficiencia_pct"], reverse=True)
    else:  # valor (default)
        data.sort(key=lambda x: x["valor_total_clp"], reverse=True)
    
    # Limitar al top N
    data = data[:limit]
    
    elapsed = (time.time() - start_time) * 1000
    
    return {
        "data": data,
        "meta": {
            "total": len(data),
            "limit": limit,
            "offset": 0,
            "has_more": False,
            "query_time_ms": round(elapsed, 2),
            "filters_applied": ["fecha_desde", "fecha_hasta", f"ranking_por_{por}"]
        }
    }
