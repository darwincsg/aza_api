"""
Configuración de la aplicación API
"""
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Configuración de la aplicación cargada desde variables de entorno"""
    
    # Azure Storage - v1 (View_Pesaje_camion)
    azure_storage_url: str
    azure_sas_token: str
    parquet_path: str = "sqlpool/consume/View_Pesaje_camion.parquet"
    
    # Azure Storage - v2 (View_Ticket_chatarra)
    parquet_path_v2: str = "sqlpool/consume/View_Ticket_chatarra.parquet"
    
    # JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # API
    api_title: str = "RH-Engine API"
    api_version: str = "2.0.0"
    debug: bool = False
    
    # Paginación
    default_limit: int = 100
    max_limit: int = 1000
    
    # Caché - v1
    cache_enabled: bool = True
    cache_max_size: int = 1000
    cache_ttl_tickets_detail: int = 300      # 5 min
    cache_ttl_tickets_list: int = 120        # 2 min
    cache_ttl_logistica: int = 180           # 3 min
    cache_ttl_operacion: int = 120           # 2 min
    cache_ttl_auditoria: int = 300           # 5 min
    cache_ttl_transportistas: int = 300      # 5 min
    cache_ttl_resumen: int = 60              # 1 min
    
    # Caché - v2 (View_Ticket_chatarra)
    cache_ttl_v2_tickets_detail: int = 300   # 5 min
    cache_ttl_v2_tickets_list: int = 120     # 2 min
    cache_ttl_v2_comercial_resumen: int = 60 # 1 min
    cache_ttl_v2_comercial_tiempos: int = 120 # 2 min
    cache_ttl_v2_proveedores: int = 300      # 5 min
    cache_ttl_v2_materiales: int = 300       # 5 min
    cache_ttl_v2_ordenes: int = 180          # 3 min
    cache_ttl_v2_fletes: int = 300           # 5 min
    
    @property
    def parquet_url(self) -> str:
        """Construye la URL completa del archivo Parquet v1"""
        return f"{self.azure_storage_url}/{self.parquet_path}?{self.azure_sas_token}"
    
    @property
    def parquet_url_v2(self) -> str:
        """Construye la URL completa del archivo Parquet v2 (View_Ticket_chatarra)"""
        return f"{self.azure_storage_url}/{self.parquet_path_v2}?{self.azure_sas_token}"
    
    @property
    def cache_ttl_config(self) -> dict:
        """Configuración de TTLs por tipo de endpoint"""
        return {
            # v1 (View_Pesaje_camion)
            "tickets_detail": self.cache_ttl_tickets_detail,
            "tickets_list": self.cache_ttl_tickets_list,
            "logistica": self.cache_ttl_logistica,
            "operacion": self.cache_ttl_operacion,
            "auditoria": self.cache_ttl_auditoria,
            "transportistas": self.cache_ttl_transportistas,
            "resumen": self.cache_ttl_resumen,
            # v2 (View_Ticket_chatarra)
            "v2_tickets_detail": self.cache_ttl_v2_tickets_detail,
            "v2_tickets_list": self.cache_ttl_v2_tickets_list,
            "v2_comercial_resumen": self.cache_ttl_v2_comercial_resumen,
            "v2_comercial_tiempos": self.cache_ttl_v2_comercial_tiempos,
            "v2_proveedores": self.cache_ttl_v2_proveedores,
            "v2_materiales": self.cache_ttl_v2_materiales,
            "v2_ordenes": self.cache_ttl_v2_ordenes,
            "v2_fletes": self.cache_ttl_v2_fletes,
        }
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Obtiene la configuración de la aplicación (cached).
    Usar esta función para obtener settings en toda la app.
    """
    return Settings()
