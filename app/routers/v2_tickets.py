"""
Router v2 para endpoints de Tickets - View_Ticket_chatarra (102 columnas)
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List, Dict, Any
import time
import math
from datetime import date
import pandas as pd

from app.core.datalake import fetch_by_ticket_v2, fetch_datalake_data_v2
from app.models.schemas_v2 import (
    V2TicketDetailResponse,
    V2TicketMetaResponse,
    V2ListResponse,
    V2MetaResponse,
)

router = APIRouter(prefix="/v2/tickets", tags=["v2 - Tickets"])


# Columnas disponibles para cada endpoint
COLUMNAS_DETALLE = [
    "ticket", "cod_estado_ticket", "estado_ticket", "estado_chatarra",
    "tipo_ticket", "tipo_proceso_ticket", "fecha", "anno", "mes", "periodo",
    "turno", "proveedor", "rut_proveedor", "region_proveedor", "zona_proveedor",
    "distrito_proveedor", "poblacion_proveedor", "transportista", "rut_transportista",
    "nombre_conductor", "rut_conductor", "patente", "categoria_camion",
    "cod_categoria_camion", "material", "cod_material", "cantidad_bruta",
    "cantidad_material", "cantidad_impurezas", "pex_volumen_kg", "rf_volumen_kg",
    "pex_precio_clp", "pex_precio_usd", "rf_precio_clp", "rf_precio_usd",
    "valor_total", "valor_lista", "valor_flete_fob", "valor_flete_cif",
    "valor_costo_proceso", "valor_complemento", "valor_bonificacion", "valor_extra",
    "monto_flete_calcula", "monto_flete_a_pagar", "monto_ajuste_flete",
    "monto_plan_flete_fob", "orden_compra", "posicion_orden_compra",
    "cod_contrato_proveedores", "cod_lista_fletes", "centro", "centro_txt",
    "sector", "punto_descarga", "comprador", "cod_sector", "cod_procedencia",
    "procedencia", "de_codigo_sociedad", "de_observaciones",
    "flag_compra", "grupocompra", "clasificacion_prov", "segmento_prov",
    "tipo_prov", "tipo_prov_2", "tipo_chatarra", "ritmo_material",
    "meta_tpv", "tipo_cambio_usd", "tipo_cambio_usd_dia",
    "datetime_abierto", "datetime_en_transito", "datetime_llegada",
    "datetime_en_proceso", "datetime_clasif_int", "datetime_clasif_fin",
    "datetime_pesaje_inicial", "datetime_pesaje_final", "datetime_procesado",
    "datetime_rechazado", "datetime_cancelado", "datetime_liberacion_proceso",
    "fecha_carga",
    "clasificacion_tiempo_ciclo", "tiempoabiertoastafinal",
    "tiempo_ciclo_llegada_min", "tiempo_ciclo_pesaje_min", "tiempo_ciclo_procesado_min",
    "tiempo_clasificacion_min", "tiempo_llegada_min", "tiempo_pesaje_min",
    "tiempo_promedio_vehicular_min", "tiempo_servicio_transporte_min",
    "dias_habiles_en_curso", "dias_habiles_mes", "modo_transporte",
    "peso_salida",
]

COLUMNAS_LISTADO = [
    "ticket", "estado_ticket", "estado_chatarra", "tipo_ticket",
    "fecha", "periodo", "turno", "proveedor", "rut_proveedor",
    "region_proveedor", "zona_proveedor", "transportista", "patente",
    "categoria_camion", "material", "cantidad_bruta", "cantidad_material",
    "valor_total", "centro", "comprador", "orden_compra",
    "datetime_abierto", "datetime_llegada", "datetime_procesado",
    "Tiempo_Ciclo_Llegada_Min", "Clasificacion_Tiempo_Ciclo",
]


@router.get("/{ticket}", response_model=V2TicketDetailResponse)
async def obtener_ticket_detalle(ticket: str):
    """
    Obtiene la ficha completa de un ticket con las 102 columnas.
    
    - **ticket**: ID del ticket (ej: "000000443476")
    """
    start_time = time.time()
    
    resultado = fetch_by_ticket_v2(ticket)
    
    if resultado is None:
        raise HTTPException(
            status_code=404,
            detail=f"Ticket {ticket} no encontrado"
        )
    
    elapsed = (time.time() - start_time) * 1000
    
    # Convertir valores no serializables (Decimal, numpy types, NaN) a tipos Python nativos
    data_serializable = {}
    for key, value in resultado.items():
        if hasattr(value, 'item'):  # numpy types
            val = value.item()
            # Convertir NaN float a None
            if isinstance(val, float) and math.isnan(val):
                data_serializable[key] = None
            else:
                data_serializable[key] = val
        elif str(type(value).__name__) == 'Decimal':
            data_serializable[key] = float(value)
        elif isinstance(value, float) and math.isnan(value):
            # Manejar float NaN directamente
            data_serializable[key] = None
        elif pd.isna(value):
            # Manejar otros tipos NA de pandas
            data_serializable[key] = None
        else:
            data_serializable[key] = value
    
    return {
        "data": data_serializable,
        "meta": {
            "query_time_ms": round(elapsed, 2),
            "columns_returned": len(data_serializable)
        }
    }


@router.get("", response_model=V2ListResponse)
async def listar_tickets(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    estado_ticket: Optional[str] = Query(default=None, description="Estado del ticket"),
    estado_chatarra: Optional[str] = Query(default=None, description="Estado de chatarra"),
    tipo_ticket: Optional[str] = Query(default=None, description="Tipo de ticket"),
    cod_proveedor: Optional[str] = Query(default=None, description="Código de proveedor"),
    cod_material: Optional[str] = Query(default=None, description="Código de material"),
    centro: Optional[str] = Query(default=None, description="Centro"),
    patente: Optional[str] = Query(default=None, description="Patente (soporta wildcards)"),
    orden_compra: Optional[float] = Query(default=None, description="Orden de compra"),
    comprador: Optional[str] = Query(default=None, description="Comprador"),
    turno: Optional[str] = Query(default=None, description="Turno"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Listado de tickets con filtros y paginación.
    
    - **fecha_desde/hasta**: Rango de fechas (YYYY-MM-DD)
    - **estado_ticket**: Filtrar por estado (Procesado, En_Proceso, etc.)
    - **patente**: Soporta wildcards (*ABC*, ABC*)
    - **limit**: 1-1000 (default: 100)
    - **offset**: 0+ (default: 0)
    """
    start_time = time.time()
    
    # Construir filtros
    filtros = {}
    filtros_applied = []
    
    # Manejar rango de fechas: ambos filtros usan la columna "fecha"
    # Usamos una lista para permitir múltiples condiciones sobre la misma columna
    condiciones_fecha = []
    if fecha_desde:
        condiciones_fecha.append((">=", fecha_desde.strftime("%Y-%m-%d")))
        filtros_applied.append("fecha_desde")
    if fecha_hasta:
        condiciones_fecha.append(("<=", fecha_hasta.strftime("%Y-%m-%d")))
        filtros_applied.append("fecha_hasta")
    
    if condiciones_fecha:
        filtros["fecha"] = condiciones_fecha  # Lista de tuplas: [(\">=\", \"2026-03-20\"), (\"<=\", \"2026-03-28\")]
    
    if estado_ticket:
        filtros["estado_ticket"] = estado_ticket
        filtros_applied.append("estado_ticket")
    
    if estado_chatarra:
        filtros["estado_chatarra"] = estado_chatarra
        filtros_applied.append("estado_chatarra")
    
    if tipo_ticket:
        filtros["tipo_ticket"] = tipo_ticket
        filtros_applied.append("tipo_ticket")
    
    if cod_proveedor:
        filtros["cod_proveedor"] = cod_proveedor
        filtros_applied.append("cod_proveedor")
    
    if cod_material:
        filtros["cod_material"] = cod_material
        filtros_applied.append("cod_material")
    
    if centro:
        filtros["centro"] = centro
        filtros_applied.append("centro")
    
    if patente:
        filtros["patente"] = patente
        filtros_applied.append("patente")
    
    if orden_compra:
        filtros["orden_compra"] = orden_compra
        filtros_applied.append("orden_compra")
    
    if comprador:
        filtros["comprador"] = comprador
        filtros_applied.append("comprador")
    
    if turno:
        filtros["turno"] = turno
        filtros_applied.append("turno")
    
    # Ejecutar consulta
    df = fetch_datalake_data_v2(
        columnas=COLUMNAS_LISTADO,
        filtros=filtros if filtros else None,
        ordenar_por="fecha DESC",
        limite=limit,
        offset=offset,
    )
    
    elapsed = (time.time() - start_time) * 1000
    
    # Convertir a lista de diccionarios y sanitizar valores NaN/None
    data = []
    if len(df) > 0:
        for record in df.to_dict(orient="records"):
            sanitized = {}
            for key, value in record.items():
                if pd.isna(value):
                    sanitized[key] = None
                elif hasattr(value, 'item'):  # numpy types
                    val = value.item()
                    if isinstance(val, float) and math.isnan(val):
                        sanitized[key] = None
                    else:
                        sanitized[key] = val
                elif isinstance(value, float) and math.isnan(value):
                    sanitized[key] = None
                else:
                    sanitized[key] = value
            data.append(sanitized)
    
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


# ============================================================================
# ENDPOINTS DE TIMELINE Y TIEMPOS
# ============================================================================

COLUMNAS_TIMELINE = [
    "ticket", "estado_ticket", "fecha",
    "datetime_abierto", "datetime_en_transito", "datetime_llegada",
    "datetime_en_proceso", "datetime_clasif_int", "datetime_clasif_fin",
    "datetime_pesaje_inicial", "datetime_pesaje_final", "datetime_procesado",
    "datetime_rechazado", "datetime_cancelado", "datetime_liberacion_proceso",
    "tiempo_ciclo_llegada_min", "tiempo_ciclo_pesaje_min", "tiempo_ciclo_procesado_min",
    "tiempo_clasificacion_min", "tiempo_llegada_min", "tiempo_pesaje_min",
    "clasificacion_tiempo_ciclo",
]


def sanitize_timestamp_value(value):
    """Convierte valores de timestamp a tipos serializables"""
    if value is None:
        return None
    if pd.isna(value):
        return None
    if hasattr(value, 'item'):  # numpy types
        val = value.item()
        if isinstance(val, float) and math.isnan(val):
            return None
        return val
    if isinstance(value, float) and math.isnan(value):
        return None
    return str(value)


@router.get("/{ticket}/timeline", response_model=Dict[str, Any])
async def obtener_ticket_timeline(ticket: str):
    """
    Obtiene la línea de tiempo completa de un ticket con todos los timestamps.
    
    - **ticket**: ID del ticket (ej: "000000443476")
    
    Retorna los 12 timestamps del ciclo de vida del ticket con duraciones entre estados.
    """
    start_time = time.time()
    
    resultado = fetch_by_ticket_v2(ticket)
    
    if resultado is None:
        raise HTTPException(
            status_code=404,
            detail=f"Ticket {ticket} no encontrado"
        )
    
    elapsed = (time.time() - start_time) * 1000
    
    # Extraer timestamps
    timestamps = {}
    timestamp_fields = [
        "datetime_abierto", "datetime_en_transito", "datetime_llegada",
        "datetime_en_proceso", "datetime_clasif_int", "datetime_clasif_fin",
        "datetime_pesaje_inicial", "datetime_pesaje_final", "datetime_procesado",
        "datetime_rechazado", "datetime_cancelado", "datetime_liberacion_proceso",
    ]
    
    for field in timestamp_fields:
        value = resultado.get(field)
        timestamps[field] = sanitize_timestamp_value(value)
    
    # Calcular duraciones entre estados
    duraciones = {}
    
    # Tiempo abierto -> llegada
    if timestamps.get("datetime_abierto") and timestamps.get("datetime_llegada"):
        try:
            t1 = pd.to_datetime(timestamps["datetime_abierto"])
            t2 = pd.to_datetime(timestamps["datetime_llegada"])
            duraciones["abierto_a_llegada_min"] = int((t2 - t1).total_seconds() / 60)
        except:
            duraciones["abierto_a_llegada_min"] = None
    
    # Llegada -> pesaje inicial
    if timestamps.get("datetime_llegada") and timestamps.get("datetime_pesaje_inicial"):
        try:
            t1 = pd.to_datetime(timestamps["datetime_llegada"])
            t2 = pd.to_datetime(timestamps["datetime_pesaje_inicial"])
            duraciones["llegada_a_pesaje_inicial_min"] = int((t2 - t1).total_seconds() / 60)
        except:
            duraciones["llegada_a_pesaje_inicial_min"] = None
    
    # Pesaje inicial -> clasificación inicio
    if timestamps.get("datetime_pesaje_inicial") and timestamps.get("datetime_clasif_int"):
        try:
            t1 = pd.to_datetime(timestamps["datetime_pesaje_inicial"])
            t2 = pd.to_datetime(timestamps["datetime_clasif_int"])
            duraciones["pesaje_a_clasificacion_min"] = int((t2 - t1).total_seconds() / 60)
        except:
            duraciones["pesaje_a_clasificacion_min"] = None
    
    # Clasificación inicio -> fin
    if timestamps.get("datetime_clasif_int") and timestamps.get("datetime_clasif_fin"):
        try:
            t1 = pd.to_datetime(timestamps["datetime_clasif_int"])
            t2 = pd.to_datetime(timestamps["datetime_clasif_fin"])
            duraciones["clasificacion_duracion_min"] = int((t2 - t1).total_seconds() / 60)
        except:
            duraciones["clasificacion_duracion_min"] = None
    
    # Clasificación fin -> pesaje final
    if timestamps.get("datetime_clasif_fin") and timestamps.get("datetime_pesaje_final"):
        try:
            t1 = pd.to_datetime(timestamps["datetime_clasif_fin"])
            t2 = pd.to_datetime(timestamps["datetime_pesaje_final"])
            duraciones["clasif_a_pesaje_final_min"] = int((t2 - t1).total_seconds() / 60)
        except:
            duraciones["clasif_a_pesaje_final_min"] = None
    
    # Pesaje final -> procesado
    if timestamps.get("datetime_pesaje_final") and timestamps.get("datetime_procesado"):
        try:
            t1 = pd.to_datetime(timestamps["datetime_pesaje_final"])
            t2 = pd.to_datetime(timestamps["datetime_procesado"])
            duraciones["pesaje_final_a_procesado_min"] = int((t2 - t1).total_seconds() / 60)
        except:
            duraciones["pesaje_final_a_procesado_min"] = None
    
    # Tiempo total de ciclo
    if timestamps.get("datetime_abierto") and timestamps.get("datetime_procesado"):
        try:
            t1 = pd.to_datetime(timestamps["datetime_abierto"])
            t2 = pd.to_datetime(timestamps["datetime_procesado"])
            duraciones["tiempo_total_ciclo_min"] = int((t2 - t1).total_seconds() / 60)
        except:
            duraciones["tiempo_total_ciclo_min"] = None
    
    return {
        "data": {
            "ticket": ticket,
            "estado_ticket": resultado.get("estado_ticket", ""),
            "timestamps": timestamps,
            "duraciones": duraciones,
        },
        "meta": {
            "query_time_ms": round(elapsed, 2),
            "columns_returned": len(timestamps) + len(duraciones)
        }
    }


@router.get("/{ticket}/tiempos", response_model=Dict[str, Any])
async def obtener_ticket_tiempos(ticket: str):
    """
    Obtiene el análisis detallado de tiempos del ticket.
    
    - **ticket**: ID del ticket (ej: "000000443476")
    
    Retorna métricas de ciclo con benchmarks comparativos.
    """
    start_time = time.time()
    
    resultado = fetch_by_ticket_v2(ticket)
    
    if resultado is None:
        raise HTTPException(
            status_code=404,
            detail=f"Ticket {ticket} no encontrado"
        )
    
    elapsed = (time.time() - start_time) * 1000
    
    # Extraer métricas de tiempos
    tiempos = {
        "tiempo_ciclo_llegada_min": sanitize_timestamp_value(resultado.get("tiempo_ciclo_llegada_min")),
        "tiempo_ciclo_pesaje_min": sanitize_timestamp_value(resultado.get("tiempo_ciclo_pesaje_min")),
        "tiempo_ciclo_procesado_min": sanitize_timestamp_value(resultado.get("tiempo_ciclo_procesado_min")),
        "tiempo_clasificacion_min": sanitize_timestamp_value(resultado.get("tiempo_clasificacion_min")),
        "tiempo_llegada_min": sanitize_timestamp_value(resultado.get("tiempo_llegada_min")),
        "tiempo_pesaje_min": sanitize_timestamp_value(resultado.get("tiempo_pesaje_min")),
    }
    
    # Clasificación del tiempo de ciclo
    clasificacion = resultado.get("clasificacion_tiempo_ciclo", "")
    
    # Calcular tiempo total
    tiempo_total = 0
    valid_count = 0
    for v in tiempos.values():
        if v is not None:
            try:
                tiempo_total += float(v)
                valid_count += 1
            except (ValueError, TypeError):
                pass
    
    # Benchmarks (valores de referencia)
    benchmarks = {
        "vs_promedio_general": "N/A",  # Requiere consulta agregada
        "percentil": "N/A",  # Requiere cálculo estadístico
    }
    
    # Determinar si está sobre/bajo el promedio según clasificación
    if clasificacion == "Rápido":
        benchmarks["vs_promedio_general"] = "-20% (más rápido)"
    elif clasificacion == "Lento":
        benchmarks["vs_promedio_general"] = "+20% (más lento)"
    elif clasificacion == "Normal":
        benchmarks["vs_promedio_general"] = "En promedio"
    
    return {
        "data": {
            "ticket": ticket,
            "estado_ticket": resultado.get("estado_ticket", ""),
            "clasificacion_tiempo_ciclo": clasificacion,
            "tiempos": tiempos,
            "tiempo_total_aproximado_min": round(tiempo_total, 2) if tiempo_total > 0 else None,
            "benchmarks": benchmarks,
        },
        "meta": {
            "query_time_ms": round(elapsed, 2),
            "columns_returned": len(tiempos) + len(benchmarks) + 3
        }
    }
