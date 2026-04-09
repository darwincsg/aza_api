"""
Motor de acceso al DataLake con Predicate Pushdown via DuckDB

Arquitectura:
- Listados con filtros: DuckDB lee directo de Azure con pushdown (NO descarga todo)
- Detalle completo: PyArrow descarga + sanitize Decimals (necesita todas las columnas)

PROBLEMA RAÍZ RESUELTO:
  - Snappy decompression failure: se soluciona con filtro global TRY_CAST(Id_Ticket AS BIGINT) > 0
  - DECIMAL(7,2) overflow: se soluciona con sanitize_decimals() para detalle completo
"""
import duckdb
import pandas as pd
from typing import Optional, List, Dict, Any
from datetime import datetime
import time
from decimal import Decimal

from app.core.config import get_settings


def sanitize_decimals(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convierte columnas con valores Decimal de Python a float64.

    DuckDB infiere Decimal como DECIMAL(7,2), lo que revienta con valores
    grandes (ej: 192800.00 kg). float64 evita el problema sin perder precisión
    relevante para pesos industriales.
    """
    for col in df.columns:
        sample = df[col].dropna().iloc[0] if not df[col].dropna().empty else None
        if isinstance(sample, Decimal):
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def cargar_parquet(ruta_relativa: Optional[str] = None, columnas: Optional[List[str]] = None) -> pd.DataFrame:
    """
    Descarga un Parquet desde Azure Blob Storage con PyArrow.
    Aplica sanitización de Decimals antes de retornar.
    
    Usar SOLO para endpoints de detalle completo (no para listados con filtros).
    """
    url = build_parquet_url(ruta_relativa)
    print(f"📥 Descargando: {ruta_relativa or 'default'}")
    df = pd.read_parquet(url, columns=columnas, engine="pyarrow")
    df = sanitize_decimals(df)
    print(f"✅ Shape: {df.shape}")
    return df


def build_where_clause(
    filtros: Dict[str, Any],
    filtro_global: bool = True,
    version: str = "v1"
) -> tuple[str, List[Any]]:
    """
    Construye la cláusula WHERE con predicate pushdown.
    
    Soporta dos formatos de filtros:
    1. Valor simple: {"columna": "valor"} → columna = ?
    2. Con operador: {"columna": (">=", "valor")} → columna >= ?
    
    Args:
        filtros: Diccionario de filtros {columna: valor} o {columna: (operador, valor)}
        filtro_global: Si True, agrega el filtro global de calidad
        version: "v1" (View_Pesaje_camion) o "v2" (View_Ticket_chatarra)
    
    Returns:
        Tuple con (cláusula WHERE, parámetros)
    """
    condiciones = []
    params = []
    
    # Filtro global implícito según versión
    if filtro_global:
        if version == "v2":
            # v2: View_Ticket_chatarra usa campo 'ticket' como ID principal
            # Filtramos tickets no vacíos y numéricos válidos
            condiciones.append("ticket IS NOT NULL AND ticket != '' AND TRY_CAST(ticket AS BIGINT) > 0")
        else:
            # v1: View_Pesaje_camion usa Id_Ticket
            condiciones.append("Id_Ticket IS NOT NULL AND Id_Ticket != '' AND TRY_CAST(Id_Ticket AS BIGINT) > 0")
    
    # Filtros personalizados
    if filtros:
        for columna, valor in filtros.items():
            if valor is not None:
                # Formato con lista de tuplas: [(\">=\", \"2026-03-20\"), (\"<=\", \"2026-03-28\")]
                # Permite múltiples condiciones sobre la misma columna
                if isinstance(valor, list):
                    for condicion in valor:
                        if isinstance(condicion, tuple) and len(condicion) == 2:
                            operador, val = condicion
                            condiciones.append(f"{columna} {operador} ?")
                            params.append(val)
                # Formato con operador: (operador, valor)
                elif isinstance(valor, tuple) and len(valor) == 2:
                    operador, val = valor
                    condiciones.append(f"{columna} {operador} ?")
                    params.append(val)
                elif isinstance(valor, str):
                    # Para strings, usar LIKE si contiene * al inicio/final
                    if valor.startswith('*') and valor.endswith('*'):
                        condiciones.append(f"{columna} ILIKE ?")
                        params.append(f"%{valor[1:-1]}%")
                    elif valor.startswith('*'):
                        condiciones.append(f"{columna} ILIKE ?")
                        params.append(f"%{valor[1:]}")
                    elif valor.endswith('*'):
                        condiciones.append(f"{columna} ILIKE ?")
                        params.append(f"{valor[:-1]}%")
                    else:
                        condiciones.append(f"{columna} = ?")
                        params.append(valor)
                elif isinstance(valor, (int, float)):
                    condiciones.append(f"{columna} = ?")
                    params.append(valor)
                elif isinstance(valor, datetime):
                    condiciones.append(f"{columna} = ?")
                    params.append(valor.strftime('%Y-%m-%d'))
                elif isinstance(valor, list) and len(valor) > 0 and not isinstance(valor[0], tuple):
                    # Lista para IN clause (ej: [1, 2, 3]), no lista de tuplas de operadores
                    condiciones.append(f"{columna} IN ({','.join(['?'] * len(valor))})")
                    params.extend(valor)
    
    where_clause = ""
    if condiciones:
        where_clause = " WHERE " + " AND ".join(condiciones)
    
    return where_clause, params


def build_parquet_url(ruta_relativa: Optional[str] = None, version: str = "v1") -> str:
    """
    Construye la URL completa del archivo Parquet.
    Maneja correctamente el SAS token con o sin '?' inicial.
    
    Args:
        ruta_relativa: Ruta relativa del parquet (opcional)
        version: "v1" o "v2" para usar el path configurado correspondiente
    """
    settings = get_settings()
    if version == "v2":
        base_path = ruta_relativa or settings.parquet_path_v2
    else:
        base_path = ruta_relativa or settings.parquet_path
    sas_token = settings.azure_sas_token
    
    # Si el SAS token ya comienza con '?', no agregamos otro
    if sas_token.startswith('?'):
        return f"{settings.azure_storage_url}/{base_path}{sas_token}"
    else:
        return f"{settings.azure_storage_url}/{base_path}?{sas_token}"


def fetch_by_id_ticket(
    id_ticket: str,
    ruta_relativa: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Obtiene un ticket por su Id_Ticket.
    
    ESTRATEGIA: Descarga completa con PyArrow + sanitize Decimals.
    Necesitamos las 56 columnas, no hay pushdown posible.
    
    Args:
        id_ticket: ID del ticket (string, ej: "000000443476")
        ruta_relativa: Ruta relativa del parquet (opcional)
    
    Returns:
        Diccionario con los datos del ticket o None si no existe
    """
    print(f"🔍 Buscando por Id_Ticket: {id_ticket}")
    
    try:
        # PyArrow descarga todo el parquet (necesitamos las 56 columnas)
        df = cargar_parquet(ruta_relativa)
        
        # Filtrar en Pandas (ya está en memoria)
        resultado = df[df["Id_Ticket"].astype(str) == str(id_ticket)]
        
        if len(resultado) > 0:
            print(f"✅ Ticket encontrado!")
            return resultado.iloc[0].to_dict()
        
        print(f"⚠️ Ticket con Id_Ticket={id_ticket} no encontrado")
        return None
        
    except Exception as e:
        print(f"❌ Error al obtener ticket {id_ticket}: {e}")
        import traceback
        traceback.print_exc()
        return None


def fetch_by_codigo_proceso(
    codigo_proceso: str,
    ruta_relativa: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Obtiene un ticket por su N_Codigo_Proceso.
    
    ESTRATEGIA: Descarga completa con PyArrow + sanitize Decimals.
    Necesitamos las 56 columnas, no hay pushdown posible.
    
    Args:
        codigo_proceso: Código de proceso (string, ej: "000000000000892863")
        ruta_relativa: Ruta relativa del parquet (opcional)
    
    Returns:
        Diccionario con los datos del ticket o None si no existe
    """
    print(f"🔍 Buscando por N_Codigo_Proceso: {codigo_proceso}")
    
    try:
        # PyArrow descarga todo el parquet (necesitamos las 56 columnas)
        df = cargar_parquet(ruta_relativa)
        
        # Filtrar en Pandas (ya está en memoria)
        resultado = df[df["N_Codigo_Proceso"].astype(str) == str(codigo_proceso)]
        
        if len(resultado) > 0:
            print(f"✅ Proceso encontrado!")
            return resultado.iloc[0].to_dict()
        
        print(f"⚠️ Proceso con N_Codigo_Proceso={codigo_proceso} no encontrado")
        return None
        
    except Exception as e:
        print(f"❌ Error al obtener proceso {codigo_proceso}: {e}")
        import traceback
        traceback.print_exc()
        return None


def fetch_datalake_data(
    columnas: List[str],
    filtros: Optional[Dict[str, Any]] = None,
    ordenar_por: Optional[str] = None,
    limite: Optional[int] = None,
    offset: Optional[int] = None,
    ruta_relativa: Optional[str] = None,
) -> pd.DataFrame:
    """
    Motor unificado para extraer datos del DataLake con optimizaciones.
    
    ESTRATEGIA: DuckDB lee directo de Azure con Predicate Pushdown.
    - Column pruning: solo se descargan las columnas solicitadas
    - Predicate pushdown: filtros se resuelven en DuckDB antes de transferir
    - Paginación: LIMIT/OFFSET en el motor de datos
    
    Args:
        columnas: Lista de nombres de columnas a seleccionar
        filtros: Diccionario de filtros {nombre_columna: valor}
        ordenar_por: Columna para ordenar (ej: "Fecha_Proceso DESC")
        limite: Máximo número de registros a retornar
        offset: Número de registros a saltar (paginación)
        ruta_relativa: Ruta relativa del parquet (opcional, usa default si None)
    
    Returns:
        DataFrame con los datos consultados
    """
    url = build_parquet_url(ruta_relativa)
    
    # Construir SELECT con column pruning
    cols_str = ", ".join(columnas)
    query = f"SELECT {cols_str} FROM read_parquet('{url}')"
    
    # Construir WHERE con predicate pushdown (incluye filtro global)
    where_clause, params = build_where_clause(filtros)
    if where_clause:
        query += where_clause
    
    # Ordenamiento
    if ordenar_por:
        query += f" ORDER BY {ordenar_por}"
    
    # Paginación
    if limite is not None:
        query += f" LIMIT {int(limite)}"
    if offset is not None:
        query += f" OFFSET {int(offset)}"
    
    # Ejecutar consulta - DuckDB lee directo de Azure con pushdown
    try:
        print(f"📡 Consultando DataLake... ({len(columnas)} columnas)")
        
        start_time = time.time()
        con = duckdb.connect()
        con.execute("INSTALL httpfs; LOAD httpfs;")
        
        # Ejecutar con parámetros para prevenir SQL injection
        result = con.execute(query, params).df()
        
        elapsed = (time.time() - start_time) * 1000
        print(f"✅ Datos recuperados: {len(result)} filas en {elapsed:.2f}ms")
        
        return result
        
    except Exception as e:
        print(f"❌ Error de orquestación en el DataLake: {e}")
        import traceback
        traceback.print_exc()
        return pd.DataFrame()


def fetch_aggregated_data(
    aggregations: List[str],
    filtros: Optional[Dict[str, Any]] = None,
    ruta_relativa: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Obtiene datos agregados para dashboards.
    
    ESTRATEGIA: DuckDB lee directo de Azure con Predicate Pushdown.
    
    Args:
        aggregations: Lista de funciones de agregación (COUNT, SUM, AVG, etc.)
        filtros: Filtros para predicate pushdown
        ruta_relativa: Ruta relativa del parquet (opcional)
    
    Returns:
        Diccionario con los resultados de las agregaciones
    """
    url = build_parquet_url(ruta_relativa)
    
    # Construir SELECT con agregaciones
    agg_str = ", ".join(aggregations)
    query = f"SELECT {agg_str} FROM read_parquet('{url}')"
    
    # WHERE con predicate pushdown
    where_clause, params = build_where_clause(filtros)
    if where_clause:
        query += where_clause
    
    try:
        start_time = time.time()
        con = duckdb.connect()
        con.execute("INSTALL httpfs; LOAD httpfs;")
        
        result = con.execute(query, params).df()
        
        elapsed = (time.time() - start_time) * 1000
        print(f"✅ Agregación completada en {elapsed:.2f}ms")
        
        if len(result) > 0:
            return result.iloc[0].to_dict()
        return {}
        
    except Exception as e:
        print(f"❌ Error en agregación: {e}")
        return {}


# ============================================================================
# FUNCIONES V2 - View_Ticket_chatarra (102 columnas)
# ============================================================================

def fetch_by_ticket_v2(
    ticket: str,
    ruta_relativa: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Obtiene un ticket completo por su ID (View_Ticket_chatarra - 102 columnas).
    
    ESTRATEGIA: Descarga completa con PyArrow + sanitize Decimals.
    Necesitamos las 102 columnas, no hay pushdown posible.
    
    Args:
        ticket: ID del ticket (string, ej: "000000443476")
        ruta_relativa: Ruta relativa del parquet v2 (opcional)
    
    Returns:
        Diccionario con los datos del ticket o None si no existe
    """
    print(f"🔍 [v2] Buscando ticket: {ticket}")
    
    try:
        df = cargar_parquet(ruta_relativa or "sqlpool/consume/View_Ticket_chatarra.parquet")
        
        # Filtrar en Pandas (ya está en memoria)
        resultado = df[df["ticket"].astype(str) == str(ticket)]
        
        if len(resultado) > 0:
            print(f"✅ [v2] Ticket encontrado!")
            return resultado.iloc[0].to_dict()
        
        print(f"⚠️ [v2] Ticket {ticket} no encontrado")
        return None
        
    except Exception as e:
        print(f"❌ [v2] Error al obtener ticket {ticket}: {e}")
        import traceback
        traceback.print_exc()
        return None


def fetch_datalake_data_v2(
    columnas: List[str],
    filtros: Optional[Dict[str, Any]] = None,
    ordenar_por: Optional[str] = None,
    limite: Optional[int] = None,
    offset: Optional[int] = None,
    ruta_relativa: Optional[str] = None,
) -> pd.DataFrame:
    """
    Motor unificado v2 para extraer datos del DataLake con optimizaciones.
    
    ESTRATEGIA: DuckDB lee directo de Azure con Predicate Pushdown.
    - Column pruning: solo se descargan las columnas solicitadas
    - Predicate pushdown: filtros se resuelven en DuckDB antes de transferir
    - Filtro global: ticket válido (elimina ruido)
    - Paginación: LIMIT/OFFSET en el motor de datos
    
    Args:
        columnas: Lista de nombres de columnas a seleccionar
        filtros: Diccionario de filtros {nombre_columna: valor}
        ordenar_por: Columna para ordenar (ej: "fecha DESC")
        limite: Máximo número de registros a retornar
        offset: Número de registros a saltar (paginación)
        ruta_relativa: Ruta relativa del parquet v2 (opcional)
    
    Returns:
        DataFrame con los datos consultados
    """
    url = build_parquet_url(ruta_relativa, version="v2")
    
    # Construir SELECT con column pruning
    cols_str = ", ".join(columnas)
    query = f"SELECT {cols_str} FROM read_parquet('{url}')"
    
    # Construir WHERE con predicate pushdown (filtro global v2)
    where_clause, params = build_where_clause(filtros, version="v2")
    if where_clause:
        query += where_clause
    
    # Ordenamiento
    if ordenar_por:
        query += f" ORDER BY {ordenar_por}"
    
    # Paginación
    if limite is not None:
        query += f" LIMIT {int(limite)}"
    if offset is not None:
        query += f" OFFSET {int(offset)}"
    
    # Ejecutar consulta - DuckDB lee directo de Azure con pushdown
    try:
        print(f"📡 [v2] Consultando DataLake... ({len(columnas)} columnas)")
        
        start_time = time.time()
        con = duckdb.connect()
        con.execute("INSTALL httpfs; LOAD httpfs;")
        
        result = con.execute(query, params).df()
        
        elapsed = (time.time() - start_time) * 1000
        print(f"✅ [v2] Datos recuperados: {len(result)} filas en {elapsed:.2f}ms")
        
        return result
        
    except Exception as e:
        print(f"❌ [v2] Error de orquestación en el DataLake: {e}")
        import traceback
        traceback.print_exc()
        return pd.DataFrame()


def fetch_aggregated_data_v2(
    aggregations: List[str],
    filtros: Optional[Dict[str, Any]] = None,
    ruta_relativa: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Obtiene datos agregados para dashboards v2.
    
    ESTRATEGIA: DuckDB lee directo de Azure con Predicate Pushdown.
    
    Args:
        aggregations: Lista de funciones de agregación (COUNT, SUM, AVG, etc.)
        filtros: Filtros para predicate pushdown
        ruta_relativa: Ruta relativa del parquet v2 (opcional)
    
    Returns:
        Diccionario con los resultados de las agregaciones
    """
    url = build_parquet_url(ruta_relativa, version="v2")
    
    # Construir SELECT con agregaciones
    agg_str = ", ".join(aggregations)
    query = f"SELECT {agg_str} FROM read_parquet('{url}')"
    
    # WHERE con predicate pushdown (filtro global v2)
    where_clause, params = build_where_clause(filtros, version="v2")
    if where_clause:
        query += where_clause
    
    try:
        start_time = time.time()
        con = duckdb.connect()
        con.execute("INSTALL httpfs; LOAD httpfs;")
        
        result = con.execute(query, params).df()
        
        elapsed = (time.time() - start_time) * 1000
        print(f"✅ [v2] Agregación completada en {elapsed:.2f}ms")
        
        if len(result) > 0:
            return result.iloc[0].to_dict()
        return {}
        
    except Exception as e:
        print(f"❌ [v2] Error en agregación: {e}")
        return {}
