"""
Rate Limiting para RH-Engine API v2

Estrategia:
- Rate limiting simple basado en IP
- Límites configurables por endpoint
- Headers: X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset
"""
import time
from typing import Dict, Optional
from collections import defaultdict
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class RateLimiter:
    """
    Rate limiter simple basado en ventana deslizante.
    
    Thread-safe para uso con asyncio.
    """
    
    def __init__(self):
        # {ip: {endpoint: [(timestamp, count)]}}
        self._requests: Dict[str, Dict[str, list]] = defaultdict(lambda: defaultdict(list))
    
    def is_allowed(self, ip: str, endpoint: str, limit: int, window_seconds: int) -> tuple[bool, int, int]:
        """
        Verifica si la request está permitida.
        
        Args:
            ip: IP del cliente
            endpoint: Endpoint solicitado
            limit: Máximo de requests por ventana
            window_seconds: Ventana de tiempo en segundos
        
        Returns:
            Tuple (allowed, remaining, reset_timestamp)
        """
        now = time.time()
        window_start = now - window_seconds
        
        # Limpiar requests antiguos
        self._requests[ip][endpoint] = [
            ts for ts in self._requests[ip][endpoint]
            if ts > window_start
        ]
        
        # Contar requests en ventana
        current_count = len(self._requests[ip][endpoint])
        remaining = max(0, limit - current_count)
        reset_timestamp = int(now + window_seconds)
        
        if current_count >= limit:
            return False, 0, reset_timestamp
        
        # Registrar request
        self._requests[ip][endpoint].append(now)
        return True, remaining - 1, reset_timestamp
    
    def cleanup(self, max_age_seconds: int = 3600):
        """Limpia requests antiguos para evitar memory leak"""
        now = time.time()
        cutoff = now - max_age_seconds
        
        for ip in list(self._requests.keys()):
            for endpoint in list(self._requests[ip].keys()):
                self._requests[ip][endpoint] = [
                    ts for ts in self._requests[ip][endpoint]
                    if ts > cutoff
                ]
                if not self._requests[ip][endpoint]:
                    del self._requests[ip][endpoint]
            if not self._requests[ip]:
                del self._requests[ip]


# Límites por endpoint v2
V2_RATE_LIMITS = {
    # Endpoints críticos (más restrictivos)
    "/v2/comercial/resumen": {"limit": 30, "window": 60},      # 30 req/min
    "/v2/comercial/proyecciones": {"limit": 30, "window": 60},  # 30 req/min
    
    # Endpoints de listado (moderados)
    "/v2/tickets": {"limit": 60, "window": 60},                 # 60 req/min
    "/v2/proveedores": {"limit": 60, "window": 60},             # 60 req/min
    "/v2/materiales": {"limit": 60, "window": 60},              # 60 req/min
    "/v2/ordenes-compra": {"limit": 60, "window": 60},          # 60 req/min
    "/v2/fletes": {"limit": 60, "window": 60},                  # 60 req/min
    
    # Endpoints de detalle (menos restrictivos)
    "/v2/tickets/{ticket}": {"limit": 100, "window": 60},       # 100 req/min
    "/v2/comercial/tiempos-ciclo": {"limit": 100, "window": 60}, # 100 req/min
    
    # Default
    "default": {"limit": 60, "window": 60},                      # 60 req/min
}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware de rate limiting para endpoints v2.
    """
    
    def __init__(self, app, enabled: bool = True):
        super().__init__(app)
        self.enabled = enabled
        self.limiter = RateLimiter()
    
    def _get_client_ip(self, request: Request) -> str:
        """Obtiene IP del cliente considerando proxies"""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"
    
    def _get_endpoint_key(self, path: str) -> str:
        """Normaliza el path para matching de límites"""
        # Remover query params
        path = path.split("?")[0]
        
        # Normalizar paths con parámetros
        if path.startswith("/v2/tickets/") and path != "/v2/tickets/":
            parts = path.split("/")
            if len(parts) >= 4:
                if parts[3] in ["timeline", "tiempos"]:
                    return f"/v2/tickets/{{ticket}}/{parts[3]}"
                else:
                    return "/v2/tickets/{ticket}"
        
        # Matching exacto o por prefijo
        for key in V2_RATE_LIMITS:
            if key != "default" and path.startswith(key.rstrip("/")):
                return key
        
        return "default"
    
    async def dispatch(self, request: Request, call_next) -> Response:
        # Solo aplicar a endpoints v2
        if not self.enabled or not request.url.path.startswith("/v2/"):
            return await call_next(request)
        
        client_ip = self._get_client_ip(request)
        endpoint_key = self._get_endpoint_key(request.url.path)
        
        # Obtener límites
        limits = V2_RATE_LIMITS.get(endpoint_key, V2_RATE_LIMITS["default"])
        limit = limits["limit"]
        window = limits["window"]
        
        # Verificar rate limit
        allowed, remaining, reset_ts = self.limiter.is_allowed(
            client_ip, endpoint_key, limit, window
        )
        
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Demasiadas requests. Intente más tarde.",
                        "status": 429,
                        "retry_after": reset_ts - int(time.time())
                    }
                }
            )
        
        # Ejecutar request
        response = await call_next(request)
        
        # Agregar headers de rate limit
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_ts)
        
        return response


# Instancia global del middleware
def get_rate_limit_middleware(enabled: bool = True) -> RateLimitMiddleware:
    """Obtiene instancia del middleware de rate limiting"""
    return RateLimitMiddleware(app=None, enabled=enabled)
