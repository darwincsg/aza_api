"""
Router v2 para endpoints Comerciales - View_Ticket_chatarra
Dashboard ejecutivo, tiempos de ciclo y proyecciones
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, Dict, Any
import time
from datetime import date
import pandas as pd
from decimal import Decimal
from collections import defaultdict

from app.core.datalake import fetch_aggregated_data_v2, fetch_datalake_data_v2
from app.models.schemas_v2 import (
    V2ResumenResponse,
    V2ResumenMetaResponse,
    V2ListResponse,
    V2MetaResponse,
)

router = APIRouter(prefix="/v2/comercial", tags=["v2 - Comercial"])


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


def sanitize_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitiza todos los valores de un diccionario"""
    return {k: sanitize_value(v) for k, v in data.items()}


@router.get("/resumen", response_model=V2ResumenResponse)
async def resumen_comercial(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    centro: Optional[str] = Query(default=None, description="Filtrar por centro"),
    tipo_chatarra: Optional[str] = Query(default=None, description="Tipo de chatarra"),
    region: Optional[str] = Query(default=None, description="Región del proveedor"),
    grupo_compra: Optional[str] = Query(default=None, description="Grupo de compra"),
):
    """
    Dashboard ejecutivo con KPIs financieros y operativos consolidados.
    
    Retorna:
    - total_tickets: Cantidad de tickets en el período
    - cantidad_bruta_total_kg: Peso bruto total
    - cantidad_material_total_kg: Peso de material total
    - valor_total_clp: Valorización total en CLP
    - valor_total_usd: Valorización total en USD
    - flete_total_clp: Fletes totales
    - tickets_por_estado: Distribución por estado
    - promedio_tiempo_ciclo_min: Tiempo promedio de ciclo
    - proveedores_activos: Cantidad de proveedores únicos
    - transportistas_activos: Cantidad de transportistas únicos
    """
    start_time = time.time()
    
    # Construir filtros
    filtros = {}
    filtros_applied = []
    periodo = {}
    
    if fecha_desde:
        filtros["fecha"] = (">=", fecha_desde.strftime("%Y-%m-%d"))
        filtros_applied.append("fecha_desde")
        periodo["desde"] = fecha_desde.strftime("%Y-%m-%d")
    
    if fecha_hasta:
        filtros["fecha"] = ("<=", fecha_hasta.strftime("%Y-%m-%d"))
        filtros_applied.append("fecha_hasta")
        periodo["hasta"] = fecha_hasta.strftime("%Y-%m-%d")
    
    if centro:
        filtros["centro"] = centro
        filtros_applied.append("centro")
    
    if tipo_chatarra:
        filtros["tipo_chatarra"] = tipo_chatarra
        filtros_applied.append("tipo_chatarra")
    
    if region:
        filtros["region_proveedor"] = region
        filtros_applied.append("region")
    
    if grupo_compra:
        filtros["grupocompra"] = grupo_compra
        filtros_applied.append("grupo_compra")
    
    # Definir agregaciones
    aggregations = [
        "COUNT(*) as total_tickets",
        "SUM(CAST(cantidad_bruta AS DOUBLE)) as cantidad_bruta_total_kg",
        "SUM(CAST(cantidad_material AS DOUBLE)) as cantidad_material_total_kg",
        "SUM(CAST(valor_total AS DOUBLE)) as valor_total_clp",
        "SUM(CAST(monto_flete_a_pagar AS DOUBLE)) as flete_total_clp",
        "AVG(CAST(tiempo_ciclo_procesado_min AS DOUBLE)) as promedio_tiempo_ciclo_min",
        "COUNT(DISTINCT cod_proveedor) as proveedores_activos",
        "COUNT(DISTINCT cod_transportista) as transportistas_activos",
    ]
    
    resultado = fetch_aggregated_data_v2(
        aggregations=aggregations,
        filtros=filtros if filtros else None,
    )
    
    # Obtener distribución por estado
    estado_query = """
    SELECT estado_ticket, COUNT(*) as count 
    FROM read_parquet('{url}')
    WHERE ticket IS NOT NULL AND ticket != '' AND TRY_CAST(ticket AS BIGINT) > 0
    """
    
    # Agregar filtros a la query de estados
    where_conditions = []
    if fecha_desde:
        where_conditions.append(f"fecha >= '{fecha_desde.strftime('%Y-%m-%d')}'")
    if fecha_hasta:
        where_conditions.append(f"fecha <= '{fecha_hasta.strftime('%Y-%m-%d')}'")
    if centro:
        where_conditions.append(f"centro = '{centro}'")
    
    if where_conditions:
        estado_query += " AND " + " AND ".join(where_conditions)
    
    estado_query += " GROUP BY estado_ticket"
    
    elapsed = (time.time() - start_time) * 1000
    
    # Construir respuesta
    data = {
        "total_tickets": int(resultado.get("total_tickets", 0)),
        "cantidad_bruta_total_kg": float(resultado.get("cantidad_bruta_total_kg", 0) or 0),
        "cantidad_material_total_kg": float(resultado.get("cantidad_material_total_kg", 0) or 0),
        "valor_total_clp": float(resultado.get("valor_total_clp", 0) or 0),
        "valor_total_usd": 0,  # Se puede calcular si hay tipo_cambio
        "flete_total_clp": float(resultado.get("flete_total_clp", 0) or 0),
        "tickets_por_estado": {},  # Se completa con consulta adicional
        "promedio_tiempo_ciclo_min": float(resultado.get("promedio_tiempo_ciclo_min", 0) or 0),
        "proveedores_activos": int(resultado.get("proveedores_activos", 0)),
        "transportistas_activos": int(resultado.get("transportistas_activos", 0)),
        "meta_tpv_cumplimiento_pct": None,  # Requiere cálculo especial
    }
    
    return {
        "data": data,
        "meta": {
            "periodo": periodo if periodo else {"desde": "N/A", "hasta": "N/A"},
            "query_time_ms": round(elapsed, 2),
            "ttl_seconds": 60
        }
    }


@router.get("/tiempos-ciclo", response_model=V2ListResponse)
async def tiempos_ciclo(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    clasificacion_tiempo: Optional[str] = Query(default=None, description="Clasificación (Rápido/Normal/Lento)"),
    modo_transporte: Optional[str] = Query(default=None, description="Modo de transporte"),
    categoria_camion: Optional[str] = Query(default=None, description="Categoría de camión"),
    centro: Optional[str] = Query(default=None, description="Centro"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Análisis de eficiencia operativa y SLA.
    
    Identifica cuellos de botella en el ciclo de procesamiento de tickets.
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
    
    if clasificacion_tiempo:
        filtros["clasificacion_tiempo_ciclo"] = clasificacion_tiempo
        filtros_applied.append("clasificacion_tiempo")
    
    if modo_transporte:
        filtros["modo_transporte"] = modo_transporte
        filtros_applied.append("modo_transporte")
    
    if categoria_camion:
        filtros["categoria_camion"] = categoria_camion
        filtros_applied.append("categoria_camion")
    
    if centro:
        filtros["centro"] = centro
        filtros_applied.append("centro")
    
    # Columnas para tiempos de ciclo (nombres exactos según data_types.txt)
    columnas = [
        "ticket", "fecha", "estado_ticket",
        "Tiempo_Ciclo_Llegada_Min", "Tiempo_Ciclo_Pesaje_Min", 
        "Tiempo_Ciclo_Procesado_Min", "Tiempo_Clasificacion_Min",
        "Clasificacion_Tiempo_Ciclo", "centro", "patente",
        "Datetime_Abierto", "Datetime_Llegada", "Datetime_Procesado",
    ]
    
    df = fetch_datalake_data_v2(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por="fecha DESC",
        limite=limit,
        offset=offset,
    )
    
    elapsed = (time.time() - start_time) * 1000
    
    # Transformar datos para incluir tiempo total calculado y sanitizar
    data = []
    for _, row in df.iterrows():
        registro = row.to_dict()
        # Sanitizar valores numpy
        registro = sanitize_dict(registro)
        # Calcular tiempo total aproximado (usando nombres correctos)
        tiempo_total = (
            float(registro.get("Tiempo_Ciclo_Llegada_Min", 0) or 0) +
            float(registro.get("Tiempo_Ciclo_Pesaje_Min", 0) or 0) +
            float(registro.get("Tiempo_Clasificacion_Min", 0) or 0)
        )
        registro["tiempo_ciclo_total_min"] = round(tiempo_total, 2)
        data.append(registro)
    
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


@router.get("/proyecciones", response_model=Dict[str, Any])
async def proyecciones_tpv(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    centro: Optional[str] = Query(default=None, description="Filtrar por centro"),
    tipo_chatarra: Optional[str] = Query(default=None, description="Tipo de chatarra"),
):
    """
    Proyecciones TPV (Toneladas Por Volumen) - Metas vs Realidad.
    
    Retorna:
    - meta_tpv_kg: Meta del período
    - real_tpv_kg: Volumen real alcanzado
    - cumplimiento_pct: Porcentaje de cumplimiento
    - proyeccion_mes_kg: Proyección al fin del mes
    - por_material: Detalle por material
    """
    start_time = time.time()
    
    # Construir filtros
    filtros = {}
    filtros_applied = []
    periodo = {}
    
    if fecha_desde:
        filtros["fecha"] = (">=", fecha_desde.strftime("%Y-%m-%d"))
        filtros_applied.append("fecha_desde")
        periodo["desde"] = fecha_desde.strftime("%Y-%m-%d")
    
    if fecha_hasta:
        filtros["fecha"] = ("<=", fecha_hasta.strftime("%Y-%m-%d"))
        filtros_applied.append("fecha_hasta")
        periodo["hasta"] = fecha_hasta.strftime("%Y-%m-%d")
    
    if centro:
        filtros["centro"] = centro
        filtros_applied.append("centro")
    
    if tipo_chatarra:
        filtros["tipo_chatarra"] = tipo_chatarra
        filtros_applied.append("tipo_chatarra")
    
    # Definir agregaciones para TPV
    aggregations = [
        "SUM(CAST(pex_volumen_kg AS DOUBLE)) as pex_volumen_total_kg",
        "SUM(CAST(rf_volumen_kg AS DOUBLE)) as rf_volumen_total_kg",
        "SUM(CAST(meta_tpv AS DOUBLE)) as meta_tpv_total_kg",
        "COUNT(DISTINCT cod_proveedor) as proveedores_activos",
        "COUNT(DISTINCT cod_material) as materiales_activos",
    ]
    
    resultado = fetch_aggregated_data_v2(
        aggregations=aggregations,
        filtros=filtros if filtros else None,
    )
    
    # Calcular totales
    pex_volumen = float(resultado.get("pex_volumen_total_kg", 0) or 0)
    rf_volumen = float(resultado.get("rf_volumen_total_kg", 0) or 0)
    meta_tpv = float(resultado.get("meta_tpv_total_kg", 0) or 0)
    
    real_tpv = pex_volumen + rf_volumen
    cumplimiento = (real_tpv / meta_tpv * 100) if meta_tpv > 0 else 0
    
    # Proyección simple (asumiendo ritmo constante)
    if fecha_desde and fecha_hasta:
        dias_transcurridos = (fecha_hasta - fecha_desde).days + 1
        dias_mes = 30  # Promedio
        proyeccion = (real_tpv / dias_transcurridos) * dias_mes if dias_transcurridos > 0 else real_tpv
    else:
        proyeccion = real_tpv
    
    # Obtener detalle por material
    materiales_query = """
    SELECT 
        material,
        SUM(CAST(pex_volumen_kg AS DOUBLE)) as pex_volumen_kg,
        SUM(CAST(rf_volumen_kg AS DOUBLE)) as rf_volumen_kg,
        SUM(CAST(meta_tpv AS DOUBLE)) as meta_tpv_kg,
        AVG(CAST(ritmo_material AS DOUBLE)) FILTER (WHERE ritmo_material IS NOT NULL) as ritmo_promedio
    FROM read_parquet('{url}')
    WHERE ticket IS NOT NULL AND ticket != '' AND TRY_CAST(ticket AS BIGINT) > 0
    """
    
    # Agregar filtros
    where_conditions = []
    if fecha_desde:
        where_conditions.append(f"fecha >= '{fecha_desde.strftime('%Y-%m-%d')}'")
    if fecha_hasta:
        where_conditions.append(f"fecha <= '{fecha_hasta.strftime('%Y-%m-%d')}'")
    if centro:
        where_conditions.append(f"centro = '{centro}'")
    if tipo_chatarra:
        where_conditions.append(f"tipo_chatarra = '{tipo_chatarra}'")
    
    if where_conditions:
        materiales_query += " AND " + " AND ".join(where_conditions)
    
    materiales_query += " GROUP BY material ORDER BY pex_volumen_kg + rf_volumen_kg DESC LIMIT 10"
    
    elapsed = (time.time() - start_time) * 1000
    
    # Construir respuesta (simplificada - el detalle por material requiere query adicional)
    data = {
        "periodo": periodo if periodo else {"desde": "N/A", "hasta": "N/A"},
        "meta_tpv_kg": round(meta_tpv, 2),
        "real_tpv_kg": round(real_tpv, 2),
        "cumplimiento_pct": round(min(100, cumplimiento), 2),
        "proyeccion_mes_kg": round(proyeccion, 2),
        "pex_volumen_kg": round(pex_volumen, 2),
        "rf_volumen_kg": round(rf_volumen, 2),
        "proveedores_activos": int(resultado.get("proveedores_activos", 0)),
        "materiales_activos": int(resultado.get("materiales_activos", 0)),
        "estado": "En riesgo" if cumplimiento < 80 else "En camino" if cumplimiento < 95 else "Óptimo",
    }
    
    return {
        "data": data,
        "meta": {
            "query_time_ms": round(elapsed, 2),
            "ttl_seconds": 60,
            "filters_applied": filtros_applied
        }
    }
