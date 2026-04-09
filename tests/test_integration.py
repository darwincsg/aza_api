"""
Tests de integración para RH-Engine API

Ejecutar: pytest tests/test_integration.py -v
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.cache import get_cache, MemoryCache


@pytest.fixture
def client():
    """Cliente de test para FastAPI"""
    return TestClient(app)


@pytest.fixture
def fresh_cache():
    """Caché limpio para cada test"""
    cache = MemoryCache(max_size=100)
    return cache


class TestHealthEndpoints:
    """Tests para endpoints de health y administración"""
    
    def test_health_basic(self, client):
        """Healthcheck básico debe retornar 200"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
    
    def test_health_detailed(self, client):
        """Healthcheck detallado verifica conexiones"""
        response = client.get("/health/detailed")
        assert response.status_code == 200
        data = response.json()
        assert "checks" in data
        assert "duckdb" in data["checks"]
        assert "cache" in data["checks"]
        assert "azure_storage" in data["checks"]
    
    def test_metrics(self, client):
        """Endpoint de métricas retorna estadísticas"""
        response = client.get("/metrics")
        assert response.status_code == 200
        data = response.json()
        assert "cache" in data
        assert "hits" in data["cache"]
        assert "misses" in data["cache"]
        assert "hit_rate" in data["cache"]
    
    def test_cache_status(self, client):
        """Estado del caché muestra configuración"""
        response = client.get("/cache/status")
        assert response.status_code == 200
        data = response.json()
        assert "enabled" in data
        assert "max_size" in data
        assert "ttl_config" in data


class TestCacheFunctionality:
    """Tests para funcionalidad de caché"""
    
    def test_cache_generate_key(self):
        """Generación de keys de caché es consistente"""
        from app.core.cache import generate_query_key
        
        params1 = {"id": 123, "fecha": "2026-04-01"}
        params2 = {"id": 123, "fecha": "2026-04-01"}
        params3 = {"id": 123, "fecha": "2026-04-02"}
        
        key1 = generate_query_key("tickets", params1)
        key2 = generate_query_key("tickets", params2)
        key3 = generate_query_key("tickets", params3)
        
        assert key1 == key2  # Mismos params = misma key
        assert key1 != key3  # Diferentes params = diferente key
    
    def test_cache_entry_expiration(self):
        """Entradas de caché expiran correctamente"""
        from app.core.cache import CacheEntry
        import time
        
        entry = CacheEntry(data={"test": "data"}, created_at=time.time(), ttl_seconds=1)
        
        assert not entry.is_expired
        assert entry.remaining_ttl <= 1
        
        time.sleep(1.1)
        
        assert entry.is_expired
        assert entry.remaining_ttl == 0
    
    def test_cache_lru_eviction(self):
        """Caché evicta entradas LRU cuando está lleno"""
        cache = MemoryCache(max_size=3)
        
        cache.set("key1", "value1", ttl_seconds=300)
        cache.set("key2", "value2", ttl_seconds=300)
        cache.set("key3", "value3", ttl_seconds=300)
        
        # Acceder a key1 para que no sea LRU
        cache.get("key1")
        
        # Agregar nueva entrada debería evictar key2 (LRU)
        cache.set("key4", "value4", ttl_seconds=300)
        
        assert cache.get("key1") is not None  # Usada recientemente
        assert cache.get("key2") is None      # LRU, fue evictada
        assert cache.get("key3") is not None
        assert cache.get("key4") is not None


class TestTicketEndpoints:
    """Tests para endpoints de tickets (requieren conexión Azure)"""
    
    def test_list_tickets_structure(self, client):
        """Listado de tickets retorna estructura correcta"""
        response = client.get("/v1/tickets?limit=5")
        
        # Puede ser 200 (éxito) o 500 (error de conexión Azure)
        if response.status_code == 200:
            data = response.json()
            assert "data" in data
            assert "meta" in data
            assert "total" in data["meta"]
            assert "limit" in data["meta"]
            assert "query_time_ms" in data["meta"]
    
    def test_ticket_with_cache_param(self, client):
        """Endpoint acepta parámetro cache=false"""
        # Con caché
        response1 = client.get("/v1/tickets?limit=5&cache=true")
        
        # Sin caché
        response2 = client.get("/v1/tickets?limit=5&cache=false")
        
        # Ambos deberían funcionar (aunque pueden fallar por Azure)
        # Lo importante es que el parámetro no causa error 422
        assert response1.status_code in [200, 500]
        assert response2.status_code in [200, 500]


class TestResumenEndpoint:
    """Tests para endpoint de resumen"""
    
    def test_resumen_structure(self, client):
        """Resumen retorna estructura correcta"""
        response = client.get("/v1/resumen")
        
        if response.status_code == 200:
            data = response.json()
            assert "data" in data
            assert "meta" in data
            assert "periodo" in data["meta"]
            assert "query_time_ms" in data["meta"]
            
            # Verificar KPIs esperados
            if data["data"]:
                assert "total_pesajes" in data["data"] or len(data["data"]) > 0


class TestCacheHeaders:
    """Tests para headers de caché"""
    
    def test_cache_headers_present(self, client):
        """Respuestas incluyen headers de caché"""
        response = client.get("/v1/tickets?limit=5")
        
        if response.status_code == 200:
            # Debería tener headers de caché
            assert "X-Cache-Status" in response.headers or "X-Cache-TTL" in response.headers


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
