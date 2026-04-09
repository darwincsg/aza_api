"""
Router v2 para endpoints de Órdenes de Compra - View_Ticket_chatarra
Seguimiento de OC, posiciones y contratos de proveedores
"""
from fastapi import APIRouter, Query
from typing import Optional
import time
from datetime import date
import numpy as np
import pandas as pd
from pandas.api.types import is_scalar as pd_is_scalar
from decimal import Decimal

from app.core.datalake import fetch_datalake_data_v2, fetch_aggregated_data_v2
from app.models.schemas_v2 import V2ListResponse, V2MetaResponse

router = APIRouter(prefix="/v2/ordenes-compra", tags=["v2 - Órdenes de Compra"])


def sanitize_value(value):
    """Convierte valores no serializables a tipos Python nativos"""
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        return [sanitize_value(v) for v in value]
    if isinstance(value, set):
        return [sanitize_value(v) for v in sorted(value, key=str)]
    if isinstance(value, np.ndarray):
        if value.size == 0:
            return None
        if value.size == 1:
            return sanitize_value(value.flat[0])
        return [sanitize_value(v) for v in value.flatten().tolist()]
    if isinstance(value, pd.Series):
        if len(value) == 0:
            return None
        if len(value) == 1:
            return sanitize_value(value.iloc[0])
        return [sanitize_value(v) for v in value.tolist()]
    if isinstance(value, Decimal):
        return float(value)
    if pd_is_scalar(value):
        if hasattr(value, "item") and not isinstance(value, (str, bytes)):
            try:
                return sanitize_value(value.item())
            except (ValueError, TypeError):
                pass
        try:
            if pd.isna(value):
                return None
        except (ValueError, TypeError):
            pass
        return value
    return value


def sanitize_dict(data: dict) -> dict:
    """Sanitiza todos los valores de un diccionario"""
    return {k: sanitize_value(v) for k, v in data.items()}


@router.get("/seguimiento", response_model=V2ListResponse)
async def seguimiento_ordenes_compra(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    orden_compra: Optional[float] = Query(default=None, description="Número de OC"),
    posicion_oc: Optional[float] = Query(default=None, description="Posición de OC"),
    cod_proveedor: Optional[str] = Query(default=None, description="Proveedor"),
    centro: Optional[str] = Query(default=None, description="Centro"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Seguimiento de órdenes de compra y sus posiciones.
    
    Retorna datos de OC incluyendo:
    - Número de OC y posición
    - Proveedor asociado
    - Material y cantidades
    - Estado de procesamiento
    - Centro de descarga
    - Contratos relacionados
    """
    start_time = time.time()
    
    # Construir filtros
    filtros = {}
    filtros_applied = []
    
    if fecha_desde:
        filtros["fecha"] = [(">=", fecha_desde.strftime("%Y-%m-%d"))]
        filtros_applied.append("fecha_desde")
    
    if fecha_hasta:
        if "fecha" in filtros:
            filtros["fecha"].append(("<=", fecha_hasta.strftime("%Y-%m-%d")))
        else:
            filtros["fecha"] = [("<=", fecha_hasta.strftime("%Y-%m-%d"))]
        filtros_applied.append("fecha_hasta")
    
    if orden_compra:
        filtros["orden_compra"] = orden_compra
        filtros_applied.append("orden_compra")
    
    if posicion_oc:
        filtros["posicion_orden_compra"] = posicion_oc
        filtros_applied.append("posicion_oc")
    
    if cod_proveedor:
        filtros["cod_proveedor"] = cod_proveedor
        filtros_applied.append("cod_proveedor")
    
    if centro:
        filtros["centro"] = centro
        filtros_applied.append("centro")
    
    # Columnas para seguimiento de OC
    columnas = [
        "orden_compra", "posicion_orden_compra",
        "cod_proveedor", "proveedor", "rut_proveedor",
        "cod_material", "material",
        "cantidad_bruta", "cantidad_material",
        "valor_total", "monto_flete_a_pagar",
        "cod_contrato_proveedores", "cod_lista_fletes",
        "centro", "centro_txt", "sector", "punto_descarga",
        "estado_ticket", "estado_chatarra",
        "fecha", "datetime_abierto", "datetime_procesado",
        "ticket", "comprador",
    ]
    
    df = fetch_datalake_data_v2(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por="orden_compra DESC, posicion_orden_compra ASC",
        limite=limit,
        offset=offset,
    )
    
    # Procesar datos
    if len(df) > 0:
        data = []
        for _, row in df.iterrows():
            data.append(sanitize_dict({
                "orden_compra": row.get("orden_compra"),
                "posicion_orden_compra": row.get("posicion_orden_compra"),
                "cod_proveedor": row.get("cod_proveedor", ""),
                "proveedor": row.get("proveedor", ""),
                "rut_proveedor": row.get("rut_proveedor", ""),
                "cod_material": row.get("cod_material", ""),
                "material": row.get("material", ""),
                "cantidad_bruta_kg": round(float(row.get("cantidad_bruta", 0) or 0), 2),
                "cantidad_material_kg": round(float(row.get("cantidad_material", 0) or 0), 2),
                "valor_total_clp": round(float(row.get("valor_total", 0) or 0), 2),
                "monto_flete_a_pagar_clp": round(float(row.get("monto_flete_a_pagar", 0) or 0), 2),
                "cod_contrato_proveedores": row.get("cod_contrato_proveedores"),
                "cod_lista_fletes": row.get("cod_lista_fletes"),
                "centro": row.get("centro", ""),
                "centro_txt": row.get("centro_txt", ""),
                "sector": row.get("sector", ""),
                "punto_descarga": row.get("punto_descarga", ""),
                "estado_ticket": row.get("estado_ticket", ""),
                "estado_chatarra": row.get("estado_chatarra", ""),
                "fecha": str(row.get("fecha", "")),
                "datetime_abierto": str(row.get("datetime_abierto", "")),
                "datetime_procesado": str(row.get("datetime_procesado", "")),
                "ticket": row.get("ticket", ""),
                "comprador": row.get("comprador", ""),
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


@router.get("/resumen", response_model=V2ListResponse)
async def resumen_ordenes_compra(
    fecha_desde: Optional[date] = Query(default=None, description="Fecha inicio (YYYY-MM-DD)"),
    fecha_hasta: Optional[date] = Query(default=None, description="Fecha fin (YYYY-MM-DD)"),
    cod_proveedor: Optional[str] = Query(default=None, description="Proveedor"),
    limit: int = Query(default=100, ge=1, le=1000, description="Registros por página"),
    offset: int = Query(default=0, ge=0, description="Offset para paginación"),
):
    """
    Resumen consolidado de órdenes de compra.
    
    Útil para identificar:
    - OC activas por proveedor
    - Volúmenes totales por OC
    - Estado de procesamiento
    """
    start_time = time.time()
    
    # Construir filtros
    filtros = {}
    filtros_applied = []
    
    if fecha_desde:
        filtros["fecha"] = [(">=", fecha_desde.strftime("%Y-%m-%d"))]
        filtros_applied.append("fecha_desde")
    
    if fecha_hasta:
        if "fecha" in filtros:
            filtros["fecha"].append(("<=", fecha_hasta.strftime("%Y-%m-%d")))
        else:
            filtros["fecha"] = [("<=", fecha_hasta.strftime("%Y-%m-%d"))]
        filtros_applied.append("fecha_hasta")
    
    if cod_proveedor:
        filtros["cod_proveedor"] = cod_proveedor
        filtros_applied.append("cod_proveedor")
    
    # Columnas para resumen
    columnas = [
        "orden_compra", "posicion_orden_compra",
        "cod_proveedor", "proveedor",
        "cantidad_material", "valor_total",
        "estado_ticket", "fecha",
    ]
    
    df = fetch_datalake_data_v2(
        columnas=columnas,
        filtros=filtros if filtros else None,
        ordenar_por="fecha DESC",
        limite=limit * 10,
        offset=offset,
    )
    
    # Agrupar por OC
    oc_dict = {}
    
    if len(df) > 0:
        for _, row in df.iterrows():
            oc = str(row.get("orden_compra", "UNKNOWN"))
            
            if oc not in oc_dict:
                # Convertir fecha inicial a string escalar
                fecha_inicial = row.get("fecha", "")
                if pd.isna(fecha_inicial):
                    fecha_inicial_str = ""
                elif hasattr(fecha_inicial, 'strftime'):
                    fecha_inicial_str = fecha_inicial.strftime("%Y-%m-%d")
                elif hasattr(fecha_inicial, 'item'):  # numpy scalar
                    fecha_inicial_str = str(fecha_inicial.item())
                else:
                    fecha_inicial_str = str(fecha_inicial) if fecha_inicial else ""
                
                oc_dict[oc] = {
                    "orden_compra": oc,
                    "cod_proveedor": str(row.get("cod_proveedor", "")) if row.get("cod_proveedor") is not None else "",
                    "proveedor": str(row.get("proveedor", "")) if row.get("proveedor") is not None else "",
                    "posiciones": set(),
                    "tickets": 0,
                    "cantidad_material_kg": 0.0,
                    "valor_total_clp": 0.0,
                    "estados": set(),
                    "fecha_ultima": fecha_inicial_str,
                }
            
            # Agregar posición
            pos = row.get("posicion_orden_compra")
            if pos is not None:
                oc_dict[oc]["posiciones"].add(str(pos))
            
            # Contar tickets
            oc_dict[oc]["tickets"] += 1
            
            # Sumar cantidades
            try:
                oc_dict[oc]["cantidad_material_kg"] += float(row.get("cantidad_material", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            try:
                oc_dict[oc]["valor_total_clp"] += float(row.get("valor_total", 0) or 0)
            except (ValueError, TypeError):
                pass
            
            # Estados
            estado = row.get("estado_ticket", "")
            if estado:
                oc_dict[oc]["estados"].add(estado)
            
            # Fecha última - convertir a string escalar para comparación consistente
            fecha_row = row.get("fecha", "")
            if pd.isna(fecha_row):
                fecha_str = ""
            elif hasattr(fecha_row, 'strftime'):
                fecha_str = fecha_row.strftime("%Y-%m-%d")
            elif hasattr(fecha_row, 'item'):  # numpy scalar
                fecha_str = str(fecha_row.item())
            else:
                fecha_str = str(fecha_row) if fecha_row else ""
            
            if fecha_str and fecha_str > oc_dict[oc]["fecha_ultima"]:
                oc_dict[oc]["fecha_ultima"] = fecha_str
        
        # Convertir a lista
        data = []
        for oc, info in oc_dict.items():
            data.append(sanitize_dict({
                "orden_compra": oc,
                "cod_proveedor": info["cod_proveedor"],
                "proveedor": info["proveedor"],
                "cantidad_posiciones": len(info["posiciones"]),
                "tickets_asociados": info["tickets"],
                "cantidad_material_kg": round(info["cantidad_material_kg"], 2),
                "valor_total_clp": round(info["valor_total_clp"], 2),
                "estados": list(info["estados"]),
                "fecha_ultima": info["fecha_ultima"],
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
            "total": len(oc_dict) if len(df) > 0 else 0,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < len(oc_dict) if len(df) > 0 else False,
            "query_time_ms": round(elapsed, 2),
            "filters_applied": filtros_applied
        }
    }
