"""
Modelos Pydantic para API v2 - View_Ticket_chatarra (102 columnas)
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import date, datetime


# ============== Modelos de Query Parameters ==============

class V2PaginationParams(BaseModel):
    """Parámetros comunes de paginación v2"""
    limit: int = Field(default=100, ge=1, le=1000, description="Registros por página")
    offset: int = Field(default=0, ge=0, description="Número de registros a saltar")


class V2DateRangeParams(BaseModel):
    """Parámetros de rango de fechas v2"""
    fecha_desde: Optional[date] = Field(default=None, description="Fecha inicio (inclusive)")
    fecha_hasta: Optional[date] = Field(default=None, description="Fecha fin (inclusive)")
    
    @field_validator('fecha_hasta')
    @classmethod
    def validate_date_range(cls, v, info):
        if v and 'fecha_desde' in info.data and info.data['fecha_desde']:
            if v < info.data['fecha_desde']:
                raise ValueError('fecha_hasta no puede ser anterior a fecha_desde')
        return v


class V2TicketsParams(V2PaginationParams, V2DateRangeParams):
    """Parámetros para endpoint v2 de tickets"""
    estado_ticket: Optional[str] = Field(default=None, description="Estado del ticket")
    estado_chatarra: Optional[str] = Field(default=None, description="Estado de chatarra")
    tipo_ticket: Optional[str] = Field(default=None, description="Tipo de ticket")
    tipo_proceso_ticket: Optional[str] = Field(default=None, description="Tipo de proceso")
    cod_proveedor: Optional[str] = Field(default=None, description="Código de proveedor")
    cod_material: Optional[str] = Field(default=None, description="Código de material")
    centro: Optional[str] = Field(default=None, description="Centro")
    patente: Optional[str] = Field(default=None, description="Patente (soporta wildcards)")
    orden_compra: Optional[float] = Field(default=None, description="Número de orden de compra")
    comprador: Optional[str] = Field(default=None, description="Comprador")
    flag_compra: Optional[int] = Field(default=None, description="Flag de compra")
    turno: Optional[str] = Field(default=None, description="Turno")


class V2ComercialResumenParams(V2DateRangeParams):
    """Parámetros para endpoint v2 de resumen comercial"""
    centro: Optional[str] = Field(default=None, description="Filtrar por centro")
    tipo_chatarra: Optional[str] = Field(default=None, description="Tipo de chatarra")
    region: Optional[str] = Field(default=None, description="Región del proveedor")
    grupo_compra: Optional[str] = Field(default=None, description="Grupo de compra")


class V2ComercialTiemposParams(V2PaginationParams, V2DateRangeParams):
    """Parámetros para endpoint v2 de tiempos de ciclo"""
    clasificacion_tiempo: Optional[str] = Field(default=None, description="Clasificación tiempo (Rápido/Normal/Lento)")
    modo_transporte: Optional[str] = Field(default=None, description="Modo de transporte")
    categoria_camion: Optional[str] = Field(default=None, description="Categoría de camión")
    centro: Optional[str] = Field(default=None, description="Centro")


class V2ProveedoresAnalisisParams(V2PaginationParams, V2DateRangeParams):
    """Parámetros para endpoint v2 de análisis de proveedores"""
    cod_proveedor: Optional[str] = Field(default=None, description="Código específico de proveedor")
    region: Optional[str] = Field(default=None, description="Región del proveedor")
    zona: Optional[str] = Field(default=None, description="Zona del proveedor")
    clasificacion_prov: Optional[str] = Field(default=None, description="Clasificación del proveedor")
    segmento_prov: Optional[str] = Field(default=None, description="Segmento del proveedor")
    tipo_prov: Optional[str] = Field(default=None, description="Tipo de proveedor")


class V2MaterialesParams(V2PaginationParams, V2DateRangeParams):
    """Parámetros para endpoint v2 de materiales"""
    cod_material: Optional[str] = Field(default=None, description="Código de material")
    tipo_chatarra: Optional[str] = Field(default=None, description="Tipo de chatarra")
    grupo_compra: Optional[str] = Field(default=None, description="Grupo de compra")


class V2OrdenesCompraParams(V2PaginationParams, V2DateRangeParams):
    """Parámetros para endpoint v2 de órdenes de compra"""
    orden_compra: Optional[float] = Field(default=None, description="Número de OC")
    posicion_oc: Optional[float] = Field(default=None, description="Posición de OC")
    cod_proveedor: Optional[str] = Field(default=None, description="Proveedor")


# ============== Modelos de Response (Metadatos) ==============

class V2MetaResponse(BaseModel):
    """Metadatos de respuesta común para endpoints de lista v2"""
    total: int = Field(description="Total de registros disponibles")
    limit: int = Field(description="Límite aplicado")
    offset: int = Field(description="Offset aplicado")
    has_more: bool = Field(description="Indica si hay más registros")
    query_time_ms: float = Field(description="Tiempo de ejecución de la consulta en ms")
    filters_applied: List[str] = Field(description="Lista de filtros aplicados")


class V2TicketMetaResponse(BaseModel):
    """Metadatos para respuesta de ticket individual v2"""
    query_time_ms: float = Field(description="Tiempo de ejecución de la consulta en ms")
    columns_returned: int = Field(description="Número de columnas retornadas (102 max)")


class V2ResumenMetaResponse(BaseModel):
    """Metadatos para respuesta de resumen v2"""
    periodo: Dict[str, str] = Field(description="Período consultado")
    query_time_ms: float = Field(description="Tiempo de ejecución de la consulta en ms")
    ttl_seconds: int = Field(description="TTL del caché en segundos")


class V2ErrorResponse(BaseModel):
    """Modelo de error estándar v2"""
    code: str = Field(description="Código de error")
    message: str = Field(description="Mensaje descriptivo del error")
    status: int = Field(description="Código HTTP de estado")


# ============== Envelopes de Respuesta ==============

class V2ListResponse(BaseModel):
    """Envelope estándar para respuestas de lista v2"""
    data: List[Dict[str, Any]] = Field(description="Lista de registros")
    meta: V2MetaResponse = Field(description="Metadatos de la respuesta")


class V2TicketDetailResponse(BaseModel):
    """Respuesta para detalle de ticket v2"""
    data: Dict[str, Any] = Field(description="Datos completos del ticket (102 columnas)")
    meta: V2TicketMetaResponse = Field(description="Metadatos de la respuesta")


class V2ResumenResponse(BaseModel):
    """Respuesta para endpoint de resumen/dashboard v2"""
    data: Dict[str, Any] = Field(description="Datos agregados")
    meta: V2ResumenMetaResponse = Field(description="Metadatos de la respuesta")


class V2ErrorEnvelope(BaseModel):
    """Envelope para respuestas de error v2"""
    error: V2ErrorResponse = Field(description="Detalles del error")


# ============== Modelos Específicos por Endpoint ==============

class V2ComercialResumenData(BaseModel):
    """Estructura de datos para resumen comercial"""
    total_tickets: int = Field(description="Total de tickets en el período")
    cantidad_bruta_total_kg: Optional[float] = Field(description="Cantidad bruta total en kg")
    cantidad_material_total_kg: Optional[float] = Field(description="Cantidad de material total en kg")
    valor_total_clp: Optional[float] = Field(description="Valor total en CLP")
    valor_total_usd: Optional[float] = Field(description="Valor total en USD")
    flete_total_clp: Optional[float] = Field(description="Flete total en CLP")
    tickets_por_estado: Optional[Dict[str, int]] = Field(description="Tickets agrupados por estado")
    promedio_tiempo_ciclo_min: Optional[float] = Field(description="Tiempo promedio de ciclo en minutos")
    proveedores_activos: int = Field(description="Cantidad de proveedores activos")
    transportistas_activos: int = Field(description="Cantidad de transportistas activos")
    meta_tpv_cumplimiento_pct: Optional[float] = Field(description="Cumplimiento de meta TPV en %")


class V2TiemposCicloData(BaseModel):
    """Estructura de datos para tiempos de ciclo"""
    ticket: str = Field(description="ID del ticket")
    fecha: str = Field(description="Fecha del registro")
    estado_ticket: str = Field(description="Estado del ticket")
    tiempo_ciclo_total_min: Optional[float] = Field(description="Tiempo total de ciclo en minutos")
    tiempo_llegada_min: Optional[float] = Field(description="Tiempo de llegada en minutos")
    tiempo_pesaje_min: Optional[float] = Field(description="Tiempo de pesaje en minutos")
    tiempo_clasificacion_min: Optional[float] = Field(description="Tiempo de clasificación en minutos")
    clasificacion_tiempo_ciclo: Optional[str] = Field(description="Clasificación del tiempo de ciclo")
    centro: Optional[str] = Field(description="Centro de operación")
    patente: Optional[str] = Field(description="Patente del vehículo")


class V2ProveedorAnalisisData(BaseModel):
    """Estructura de datos para análisis de proveedores"""
    cod_proveedor: str = Field(description="Código de proveedor")
    proveedor: str = Field(description="Nombre del proveedor")
    rut_proveedor: Optional[str] = Field(description="RUT del proveedor")
    region: Optional[str] = Field(description="Región del proveedor")
    zona: Optional[str] = Field(description="Zona del proveedor")
    poblacion: Optional[str] = Field(description="Población/comuna del proveedor")
    clasificacion_prov: Optional[str] = Field(description="Clasificación del proveedor")
    segmento_prov: Optional[str] = Field(description="Segmento del proveedor")
    tipo_prov: Optional[str] = Field(description="Tipo de proveedor")
    tickets_mes: int = Field(description="Tickets en el mes")
    cantidad_material_kg: Optional[float] = Field(description="Cantidad de material en kg")
    valor_total_clp: Optional[float] = Field(description="Valor total en CLP")
    promedio_tiempo_entrega_min: Optional[float] = Field(description="Tiempo promedio de entrega")
    eficiencia_pct: Optional[float] = Field(description="Eficiencia en %")
