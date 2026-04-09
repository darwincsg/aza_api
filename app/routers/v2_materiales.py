"""
Router v2 para endpoints de Materiales - View_Ticket_chatarra
Análisis de materiales por precio, volumen, tendencias y valorización
"""
from fastapi import APIRouter, Query
from typing import Optional
import time
from datetime import date
import pandas as pd
from decimal import Decimal

from app.core.datalake import fetch_datalake_data_v2, fetch_aggregated_data_v2
from app.models.schemas_v2 import V2ListResponse, V2MetaResponse

router = APIRouter(prefix="/v2/materiales", tags=["v2 - Materiales"])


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


@router.get("/valorizacion", response_model=V2ListResponse)
async def valorizacion_materiales(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    cod_material: Optional[str] = Query(default=None, description="Código de material específico"),
    tipo_chatarra: Optional[str] = Query(default=None, description="Tipo de chatarra"),
    grupo_compra: Optional[str] = Query(default=None, description="Grupo de compra"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Análisis de materiales por precio, volumen y valorización.
    
    Retorna datos consolidados por material incluyendo:
    - Información del material (código, nombre, tipo)
    - Volúmenes totales (kg)
    - Precios PEX y RF (CLP/USD)
    - Valorización total
    - Ritmo de material
    - Cumplimiento de metas TPV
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
    
    if cod_material:
        filtros["cod_material"] = cod_material
        filtros_applied.append("cod_material")
    
    if tipo_chatarra:
        filtros["tipo_chatarra"] = tipo_chatarra
        filtros_applied.append("tipo_chatarra")
    
    if grupo_compra:
        filtros["grupocompra"] = grupo_compra
        filtros_applied.append("grupo_compra")
    
    # Columnas para análisis de materiales
    columnas = [
        "cod_material", "material", "tipo_chatarra", "grupocompra",
        "cantidad_material", "cantidad_bruta", "cantidad_impurezas",
        "pex_volumen_kg", "rf_volumen_kg",
        "pex_precio_clp", "pex_precio_usd",
        "rf_precio_clp", "rf_precio_usd",
        "valor_total", "ritmo_material", "meta_tpv",
        "ticket", "fecha",
    ]
    
    df = fetch_datalake_data_v2(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por="fecha DESC",
        limite=limit * 10,  # Más registros para agrupar mejor
        offset=offset,
    )
    
    # Agrupar por material
    if len(df) > 0:
        materiales_dict = {}
        
        for _, row in df.iterrows():
            cod = str(row.get("cod_material", "UNKNOWN"))
            
            if cod not in materiales_dict:
                materiales_dict[cod] = {
                    "cod_material": cod,
                    "material": row.get("material", ""),
                    "tipo_chatarra": row.get("tipo_chatarra", ""),
                    "grupo_compra": row.get("grupocompra", ""),
                    "ritmo_material": row.get("ritmo_material", ""),
                    "meta_tpv_kg": 0.0,
                    "tickets_mes": 0,
                    "cantidad_bruta_kg": 0.0,
                    "cantidad_material_kg": 0.0,
                    "cantidad_impurezas_kg": 0.0,
                    "pex_volumen_kg": 0.0,
                    "rf_volumen_kg": 0.0,
                    "pex_precio_clp": 0.0,
                    "pex_precio_usd": 0.0,
                    "rf_precio_clp": 0.0,
                    "rf_precio_usd": 0.0,
                    "valor_total_clp": 0.0,
                    "precios_history": [],
                }
            
            materiales_dict[cod]["tickets_mes"] += 1
            
            # Sumar cantidades
            try:
                materiales_dict[cod]["cantidad_bruta_kg"] += float(row.get("cantidad_bruta", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                materiales_dict[cod]["cantidad_material_kg"] += float(row.get("cantidad_material", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                materiales_dict[cod]["cantidad_impurezas_kg"] += float(row.get("cantidad_impurezas", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                materiales_dict[cod]["pex_volumen_kg"] += float(row.get("pex_volumen_kg", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                materiales_dict[cod]["rf_volumen_kg"] += float(row.get("rf_volumen_kg", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                materiales_dict[cod]["valor_total_clp"] += float(row.get("valor_total", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            # Capturar precios (promediar)
            try:
                pex_clp = float(row.get("pex_precio_clp", 0) or 0)
                if pex_clp > 0:
                    materiales_dict[cod]["precios_history"].append({
                        "pex_clp": pex_clp,
                        "pex_usd": float(row.get("pex_precio_usd", 0) or 0),
                        "rf_clp": float(row.get("rf_precio_clp", 0) or 0),
                        "rf_usd": float(row.get("rf_precio_usd", 0) or 0),
                    })
            except (ValueError, TypeError):
                pass
            
            # Meta TPV
            try:
                meta = float(row.get("meta_tpv", 0) or 0)
                if meta > 0:
                    materiales_dict[cod]["meta_tpv_kg"] = meta
            except (ValueError, TypeError):
                pass
        
        # Calcular promedios de precios y eficiencia
        data = []
        for cod, mat in materiales_dict.items():
            # Calcular promedios de precios
            precios_history = mat["precios_history"]
            if precios_history:
                pex_clp_prom = sum(p["pex_clp"] for p in precios_history) / len(precios_history)
                pex_usd_prom = sum(p["pex_usd"] for p in precios_history) / len(precios_history)
                rf_clp_prom = sum(p["rf_clp"] for p in precios_history) / len(precios_history)
                rf_usd_prom = sum(p["rf_usd"] for p in precios_history) / len(precios_history)
            else:
                pex_clp_prom = pex_usd_prom = rf_clp_prom = rf_usd_prom = 0
            
            # Calcular cumplimiento de meta TPV
            meta_tpv = mat["meta_tpv_kg"]
            volumen_total = mat["pex_volumen_kg"] + mat["rf_volumen_kg"]
            cumplimiento_tpv = (volumen_total / meta_tpv * 100) if meta_tpv > 0 else 0
            
            data.append(sanitize_dict({
                "cod_material": cod,
                "material": mat["material"],
                "tipo_chatarra": mat["tipo_chatarra"],
                "grupo_compra": mat["grupo_compra"],
                "ritmo_material": mat["ritmo_material"],
                "tickets_mes": mat["tickets_mes"],
                "cantidad_bruta_kg": round(mat["cantidad_bruta_kg"], 2),
                "cantidad_material_kg": round(mat["cantidad_material_kg"], 2),
                "cantidad_impurezas_kg": round(mat["cantidad_impurezas_kg"], 2),
                "pex_volumen_kg": round(mat["pex_volumen_kg"], 2),
                "rf_volumen_kg": round(mat["rf_volumen_kg"], 2),
                "volumen_total_kg": round(volumen_total, 2),
                "meta_tpv_kg": round(meta_tpv, 2),
                "cumplimiento_tpv_pct": round(min(100, cumplimiento_tpv), 2),
                "pex_precio_prom_clp": round(pex_clp_prom, 2),
                "pex_precio_prom_usd": round(pex_usd_prom, 4),
                "rf_precio_prom_clp": round(rf_clp_prom, 2),
                "rf_precio_prom_usd": round(rf_usd_prom, 4),
                "valor_total_clp": round(mat["valor_total_clp"], 2),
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


@router.get("/tendencias", response_model=V2ListResponse)
async def tendencias_materiales(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    cod_material: Optional[str] = Query(default=None, description="Código de material"),
    grupo_compra: Optional[str] = Query(default=None, description="Grupo de compra"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Tendencias de precios y volúmenes por material.
    
    Útil para identificar fluctuaciones de precios y patrones de compra.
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
    
    if cod_material:
        filtros["cod_material"] = cod_material
        filtros_applied.append("cod_material")
    
    if grupo_compra:
        filtros["grupocompra"] = grupo_compra
        filtros_applied.append("grupo_compra")
    
    # Columnas para tendencias
    columnas = [
        "fecha", "periodo", "cod_material", "material",
        "cantidad_material", "pex_precio_clp", "pex_precio_usd",
        "rf_precio_clp", "rf_precio_usd", "valor_total",
    ]
    
    df = fetch_datalake_data_v2(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por="fecha DESC",
        limite=limit,
        offset=offset,
    )
    
    # Agrupar por período (mes) y material
    if len(df) > 0:
        data = []
        for _, row in df.iterrows():
            data.append(sanitize_dict({
                "fecha": str(row.get("fecha", "")),
                "periodo": row.get("periodo", ""),
                "cod_material": row.get("cod_material", ""),
                "material": row.get("material", ""),
                "cantidad_material_kg": round(float(row.get("cantidad_material", 0) or 0), 2),
                "pex_precio_clp": round(float(row.get("pex_precio_clp", 0) or 0), 2),
                "pex_precio_usd": round(float(row.get("pex_precio_usd", 0) or 0), 4),
                "rf_precio_clp": round(float(row.get("rf_precio_clp", 0) or 0), 2),
                "rf_precio_usd": round(float(row.get("rf_precio_usd", 0) or 0), 4),
                "valor_total_clp": round(float(row.get("valor_total", 0) or 0), 2),
            }))
    else:
        data = []
    
    elapsed = (time.time() - start_time) * 1000
    
    return {
        "data": data,
        "meta": {
            "total": len(data),
            "limit": limit,
            "offset": offset,
            "has_more": len(data) == limit,
            "query_time_ms": round(elapsed, 2),
            "filters_applied": filtros_applied
        }
    }
