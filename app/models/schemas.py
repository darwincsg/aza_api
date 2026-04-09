"""
Modelos Pydantic para validación de requests y responses
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import date, datetime


# ============== Modelos de Query Parameters ==============

class PaginationParams(BaseModel):
    """Parámetros comunes de paginación"""
    limit: int = Field(default=100, ge=1, le=1000, description="Registros por página")
    offset: int = Field(default=0, ge=0, description="Número de registros a saltar")


class DateRangeParams(BaseModel):
    """Parámetros de rango de fechas"""
    fecha_desde: Optional[date] = Field(default=None, description="Fecha inicio (inclusive)")
    fecha_hasta: Optional[date] = Field(default=None, description="Fecha fin (inclusive)")
    
    @field_validator('fecha_hasta')
    @classmethod
    def validate_date_range(cls, v, info):
        if v and 'fecha_desde' in info.data and info.data['fecha_desde']:
            if v < info.data['fecha_desde']:
                raise ValueError('fecha_hasta no puede ser anterior a fecha_desde')
        return v


class LogisticaFlotaParams(PaginationParams, DateRangeParams):
    """Parámetros para endpoint de logística de flota"""
    estado: Optional[str] = Field(default=None, description="Filtrar por estado del proceso")
    categoria: Optional[str] = Field(default=None, description="Filtrar por categoría de camión")
    patente: Optional[str] = Field(default=None, description="Filtrar por patente (soporta wildcards)")


class OperacionEstadosParams(PaginationParams, DateRangeParams):
    """Parámetros para endpoint de estados operativos"""
    estado: Optional[str] = Field(default=None, description="Filtrar por estado")
    tipo_operacion: Optional[str] = Field(default=None, description="Filtrar por tipo de operación")
    centro: Optional[str] = Field(default=None, description="Filtrar por código de centro")


class AuditoriaPesosParams(PaginationParams, DateRangeParams):
    """Parámetros para endpoint de auditoría de pesos"""
    estado: Optional[str] = Field(default=None, description="Filtrar por estado")
    peso_neto_min: Optional[float] = Field(default=None, ge=0, description="Peso neto mínimo")
    peso_neto_max: Optional[float] = Field(default=None, ge=0, description="Peso neto máximo")
    radioactivo: Optional[str] = Field(default=None, description="Filtrar por flag radioactivo")


class TransportistasParams(PaginationParams, DateRangeParams):
    """Parámetros para endpoint de transportistas"""
    transportista: Optional[str] = Field(default=None, description="Filtrar por código de transportista")
    chofer: Optional[str] = Field(default=None, description="Filtrar por código de chofer")


# ============== Modelos de Response ==============

class MetaResponse(BaseModel):
    """Metadatos de respuesta común para endpoints de lista"""
    total: int = Field(description="Total de registros disponibles")
    limit: int = Field(description="Límite aplicado")
    offset: int = Field(description="Offset aplicado")
    has_more: bool = Field(description="Indica si hay más registros")
    query_time_ms: float = Field(description="Tiempo de ejecución de la consulta en ms")
    filters_applied: List[str] = Field(description="Lista de filtros aplicados")


class TicketMetaResponse(BaseModel):
    """Metadatos para respuesta de ticket individual"""
    query_time_ms: float = Field(description="Tiempo de ejecución de la consulta en ms")
    columns_returned: int = Field(description="Número de columnas retornadas")


class ResumenMetaResponse(BaseModel):
    """Metadatos para respuesta de resumen"""
    periodo: Dict[str, str] = Field(description="Período consultado")
    query_time_ms: float = Field(description="Tiempo de ejecución de la consulta en ms")


class ErrorResponse(BaseModel):
    """Modelo de error estándar"""
    code: str = Field(description="Código de error")
    message: str = Field(description="Mensaje descriptivo del error")
    status: int = Field(description="Código HTTP de estado")


# ============== Envelopes de Respuesta ==============

class ListResponse(BaseModel):
    """Envelope estándar para respuestas de lista"""
    data: List[Dict[str, Any]] = Field(description="Lista de registros")
    meta: MetaResponse = Field(description="Metadatos de la respuesta")


class TicketDetailResponse(BaseModel):
    """Respuesta para detalle de ticket"""
    data: Dict[str, Any] = Field(description="Datos completos del ticket")
    meta: TicketMetaResponse = Field(description="Metadatos de la respuesta")


class ResumenResponse(BaseModel):
    """Respuesta para endpoint de resumen/dashboard"""
    data: Dict[str, Any] = Field(description="Datos agregados")
    meta: ResumenMetaResponse = Field(description="Metadatos de la respuesta")


class ErrorEnvelope(BaseModel):
    """Envelope para respuestas de error"""
    error: ErrorResponse = Field(description="Detalles del error")
