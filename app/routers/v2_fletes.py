"""
Router v2 para endpoints de Fletes - View_Ticket_chatarra
Análisis de costos de transporte, ajustes, planes y listas de fletes
"""
from fastapi import APIRouter, Query
from typing import Optional
import time
from datetime import date
import pandas as pd
from decimal import Decimal

from app.core.datalake import fetch_datalake_data_v2, fetch_aggregated_data_v2
from app.models.schemas_v2 import V2ListResponse, V2MetaResponse

router = APIRouter(prefix="/v2/fletes", tags=["v2 - Fletes"])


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
async def analisis_fletes(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    cod_lista_fletes: Optional[str] = Query(default=None, description="Lista de fletes"),
    transportista: Optional[str] = Query(default=None, description="Transportista"),
    centro: Optional[str] = Query(default=None, description="Centro"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Análisis de costos de transporte, ajustes y planes de fletes.
    
    Retorna datos consolidados incluyendo:
    - Montos calculados y a pagar
    - Ajustes de flete
    - Planes FOB
    - Listas de fletes
    - Costos por transportista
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
    
    if cod_lista_fletes:
        filtros["cod_lista_fletes"] = cod_lista_fletes
        filtros_applied.append("cod_lista_fletes")
    
    if transportista:
        filtros["cod_transportista"] = transportista
        filtros_applied.append("transportista")
    
    if centro:
        filtros["centro"] = centro
        filtros_applied.append("centro")
    
    # Columnas para análisis de fletes
    columnas = [
        "cod_lista_fletes", "cod_contrato_proveedores",
        "monto_flete_calcula", "monto_flete_a_pagar", "monto_ajuste_flete", "monto_plan_flete_fob",
        "valor_flete_fob", "valor_flete_cif",
        "transportista", "rut_transportista",
        "centro", "centro_txt",
        "ticket", "fecha", "patente",
    ]
    
    df = fetch_datalake_data_v2(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por="fecha DESC",
        limite=limit * 10,
        offset=offset,
    )
    
    # Agrupar por lista de fletes
    if len(df) > 0:
        fletes_dict = {}
        
        for _, row in df.iterrows():
            cod_lista = str(row.get("cod_lista_fletes", "UNKNOWN"))
            
            if cod_lista not in fletes_dict:
                fletes_dict[cod_lista] = {
                    "cod_lista_fletes": cod_lista,
                    "cod_contrato_proveedores": row.get("cod_contrato_proveedores"),
                    "transportista": row.get("transportista", ""),
                    "rut_transportista": row.get("rut_transportista", ""),
                    "centro": row.get("centro", ""),
                    "tickets": 0,
                    "monto_flete_calcula_total": 0.0,
                    "monto_flete_a_pagar_total": 0.0,
                    "monto_ajuste_flete_total": 0.0,
                    "monto_plan_flete_fob_total": 0.0,
                    "valor_flete_fob_total": 0.0,
                    "valor_flete_cif_total": 0.0,
                    "patentes_unicas": set(),
                }
            
            fletes_dict[cod_lista]["tickets"] += 1
            
            # Sumar montos
            try:
                fletes_dict[cod_lista]["monto_flete_calcula_total"] += float(row.get("monto_flete_calcula", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                fletes_dict[cod_lista]["monto_flete_a_pagar_total"] += float(row.get("monto_flete_a_pagar", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                fletes_dict[cod_lista]["monto_ajuste_flete_total"] += float(row.get("monto_ajuste_flete", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                fletes_dict[cod_lista]["monto_plan_flete_fob_total"] += float(row.get("monto_plan_flete_fob", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                fletes_dict[cod_lista]["valor_flete_fob_total"] += float(row.get("valor_flete_fob", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                fletes_dict[cod_lista]["valor_flete_cif_total"] += float(row.get("valor_flete_cif", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            # Patentes únicas
            patente = row.get("patente", "")
            if patente:
                fletes_dict[cod_lista]["patentes_unicas"].add(patente)
        
        # Convertir a lista
        data = []
        for cod_lista, info in fletes_dict.items():
            data.append(sanitize_dict({
                "cod_lista_fletes": cod_lista,
                "cod_contrato_proveedores": info["cod_contrato_proveedores"],
                "transportista": info["transportista"],
                "rut_transportista": info["rut_transportista"],
                "centro": info["centro"],
                "tickets_asociados": info["tickets"],
                "monto_flete_calcula_total_clp": round(info["monto_flete_calcula_total"], 2),
                "monto_flete_a_pagar_total_clp": round(info["monto_flete_a_pagar_total"], 2),
                "monto_ajuste_flete_total_clp": round(info["monto_ajuste_flete_total"], 2),
                "monto_plan_flete_fob_total_clp": round(info["monto_plan_flete_fob_total"], 2),
                "valor_flete_fob_total_clp": round(info["valor_flete_fob_total"], 2),
                "valor_flete_cif_total_clp": round(info["valor_flete_cif_total"], 2),
                "patentes_unicas": len(info["patentes_unicas"]),
                "promedio_flete_por_ticket": round(
                    info["monto_flete_a_pagar_total"] / info["tickets"] if info["tickets"] > 0 else 0, 2
                ),
            }))
        
        # Ordenar por monto total a pagar
        data.sort(key=lambda x: x["monto_flete_a_pagar_total_clp"], reverse=True)
        
        # Aplicar paginación
        data_paginada = data[offset:offset + limit]
    else:
        data_paginada = []
    
    elapsed = (time.time() - start_time) * 1000
    
    return {
        "data": data_paginada,
        "meta": {
            "total": len(fletes_dict) if len(df) > 0 else 0,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < len(fletes_dict) if len(df) > 0 else False,
            "query_time_ms": round(elapsed, 2),
            "filters_applied": filtros_applied
        }
    }


@router.get("/detalle", response_model=V2ListResponse)
async def detalle_fletes(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    ticket: Optional[str] = Query(default=None, description="Ticket específico"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Detalle de fletes por ticket.
    
    Útil para auditoría y trazabilidad de costos de transporte.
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
    
    if ticket:
        filtros["ticket"] = ticket
        filtros_applied.append("ticket")
    
    # Columnas para detalle
    columnas = [
        "ticket", "fecha", "periodo",
        "monto_flete_calcula", "monto_flete_a_pagar", "monto_ajuste_flete", "monto_plan_flete_fob",
        "valor_flete_fob", "valor_flete_cif",
        "cod_lista_fletes", "cod_contrato_proveedores",
        "transportista", "rut_transportista",
        "patente", "centro",
        "proveedor", "material", "cantidad_material",
    ]
    
    df = fetch_datalake_data_v2(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por="fecha DESC",
        limite=limit,
        offset=offset,
    )
    
    # Procesar datos
    if len(df) > 0:
        data = []
        for _, row in df.iterrows():
            data.append(sanitize_dict({
                "ticket": row.get("ticket", ""),
                "fecha": str(row.get("fecha", "")),
                "periodo": row.get("periodo", ""),
                "monto_flete_calcula_clp": round(float(row.get("monto_flete_calcula", 0) or 0), 2),
                "monto_flete_a_pagar_clp": round(float(row.get("monto_flete_a_pagar", 0) or 0), 2),
                "monto_ajuste_flete_clp": round(float(row.get("monto_ajuste_flete", 0) or 0), 2),
                "monto_plan_flete_fob_clp": round(float(row.get("monto_plan_flete_fob", 0) or 0), 2),
                "valor_flete_fob_clp": round(float(row.get("valor_flete_fob", 0) or 0), 2),
                "valor_flete_cif_clp": round(float(row.get("valor_flete_cif", 0) or 0), 2),
                "cod_lista_fletes": row.get("cod_lista_fletes"),
                "cod_contrato_proveedores": row.get("cod_contrato_proveedores"),
                "transportista": row.get("transportista", ""),
                "rut_transportista": row.get("rut_transportista", ""),
                "patente": row.get("patente", ""),
                "centro": row.get("centro", ""),
                "proveedor": row.get("proveedor", ""),
                "material": row.get("material", ""),
                "cantidad_material_kg": round(float(row.get("cantidad_material", 0) or 0), 2),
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
