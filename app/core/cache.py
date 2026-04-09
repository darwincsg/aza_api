"""
Sistema de Caché para RH-Engine API

Estrategia:
- Caché en memoria con TTL configurable
- Invalidación por query param ?cache=false
- Headers: Cache-Control, X-Cache-Status, X-Cache-TTL
- Métricas: hits, misses, evictions
"""
import hashlib
import json
import time
from typing import Any, Optional, Dict
from dataclasses import dataclass, field
from collections import OrderedDict


@dataclass
class CacheEntry:
    """Entrada de caché con metadata"""
    data: Any
    created_at: float
    ttl_seconds: int
    hits: int = 0
    
    @property
    def expires_at(self) -> float:
        return self.created_at + self.ttl_seconds
    
    @property
    def is_expired(self) -> bool:
        return time.time() > self.expires_at
    
    @property
    def remaining_ttl(self) -> int:
        return max(0, int(self.expires_at - time.time()))


@dataclass
class CacheMetrics:
    """Métricas del caché"""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    writes: int = 0
    
    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0


class MemoryCache:
    """
    Caché en memoria con TTL y LRU eviction.
    
    Thread-safe para uso con asyncio (operaciones atómicas).
    """
    
    def __init__(self, max_size: int = 1000):
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._max_size = max_size
        self._metrics = CacheMetrics()
    
    def _generate_key(self, prefix: str, data: Dict[str, Any]) -> str:
        """Genera key único basado en hash del contenido"""
        content = json.dumps(data, sort_keys=True, default=str)
        hash_digest = hashlib.sha256(content.encode()).hexdigest()[:16]
        return f"{prefix}:{hash_digest}"
    
    def get(self, key: str) -> Optional[CacheEntry]:
        """Obtiene entrada del caché"""
        if key not in self._cache:
            self._metrics.misses += 1
            return None
        
        entry = self._cache[key]
        
        if entry.is_expired:
            del self._cache[key]
            self._metrics.evictions += 1
            self._metrics.misses += 1
            return None
        
        # Mover al final (LRU)
        self._cache.move_to_end(key)
        entry.hits += 1
        self._metrics.hits += 1
        
        return entry
    
    def set(self, key: str, data: Any, ttl_seconds: int) -> None:
        """Guarda entrada en el caché"""
        # Eviction si está lleno
        while len(self._cache) >= self._max_size:
            oldest_key = next(iter(self._cache))
            del self._cache[oldest_key]
            self._metrics.evictions += 1
        
        entry = CacheEntry(
            data=data,
            created_at=time.time(),
            ttl_seconds=ttl_seconds
        )
        
        self._cache[key] = entry
        self._metrics.writes += 1
    
    def delete(self, key: str) -> bool:
        """Elimina entrada del caché"""
        if key in self._cache:
            del self._cache[key]
            return True
        return False
    
    def clear(self) -> None:
        """Limpia todo el caché"""
        self._cache.clear()
    
    def get_metrics(self) -> Dict[str, Any]:
        """Obtiene métricas del caché"""
        return {
            "hits": self._metrics.hits,
            "misses": self._metrics.misses,
            "evictions": self._metrics.evictions,
            "writes": self._metrics.writes,
            "hit_rate": round(self._metrics.hit_rate, 4),
            "size": len(self._cache),
            "max_size": self._max_size
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Estado detallado del caché"""
        now = time.time()
        entries_info = []
        
        for key, entry in list(self._cache.items())[:10]:  # Top 10
            entries_info.append({
                "key": key[:50] + "..." if len(key) > 50 else key,
                "age_seconds": int(now - entry.created_at),
                "remaining_ttl": entry.remaining_ttl,
                "hits": entry.hits
            })
        
        return {
            "metrics": self.get_metrics(),
            "top_entries": entries_info
        }


# Instancia global del caché
_cache_instance: Optional[MemoryCache] = None


def get_cache(max_size: int = 1000) -> MemoryCache:
    """Obtiene instancia singleton del caché"""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = MemoryCache(max_size=max_size)
    return _cache_instance


def generate_query_key(endpoint: str, params: Dict[str, Any]) -> str:
    """Genera key único para una query"""
    return hashlib.sha256(
        json.dumps({"endpoint": endpoint, "params": params}, sort_keys=True, default=str).encode()
    ).hexdigest()


# TTLs configurables por tipo de endpoint (en segundos)
DEFAULT_TTL_CONFIG = {
    "tickets_detail": 300,      # 5 min - detalle de ticket
    "tickets_list": 120,        # 2 min - listado de tickets
    "logistica": 180,           # 3 min - logística
    "operacion": 120,           # 2 min - operación
    "auditoria": 300,           # 5 min - auditoría (datos financieros)
    "transportistas": 300,      # 5 min - transportistas
    "resumen": 60,              # 1 min - KPIs (cambian frecuentemente)
}
