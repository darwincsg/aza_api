# 🚀 RH-Engine API

DataLake API con **Predicate Pushdown via DuckDB** para consulta optimizada de datos de pesaje de camiones desde Azure Storage.

## 📋 Características Clave

- **Predicate Pushdown**: Los filtros se resuelven en DuckDB antes de transferir datos por la red
- **Column Pruning**: Solo se descargan las columnas solicitadas
- **Filtro Global Implícito**: `TRY_CAST(Id_Ticket AS BIGINT) > 0` elimina ~56% de ruido
- **Paginación Nativa**: LIMIT/OFFSET ejecutados en el motor de datos
- **Query Time Tracking**: Todas las respuestas incluyen el tiempo de ejecución
- **OpenAPI Auto-Generated**: Documentación interactiva en `/docs` y `/redoc`

## 🏗️ Arquitectura

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────────┐
│   Cliente   │────▶│  FastAPI     │────▶│   DuckDB    │────▶│ Azure Blob   │
│  (HTTP/JSON)│     │  (REST API)  │     │ (SQL Engine)│     │   Storage    │
└─────────────┘     └──────────────┘     └─────────────┘     └──────────────┘
                           │                    │
                           │                    └─ Predicate Pushdown
                           │                       (filtros antes de transferir)
                           └─ Validación Pydantic
```

## 🚀 Quick Start

### 1. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 2. Configurar variables de entorno

Copiar `.env.example` a `.env` y completar con tus credenciales:

```bash
cp .env.example .env
```

Editar `.env`:

```env
# Azure Storage
AZURE_STORAGE_URL=https://<tu-storage-account>.blob.core.windows.net
AZURE_SAS_TOKEN=<tu-sas-token>
PARQUET_PATH=sqlpool/consume/View_Pesaje_camion.parquet

# JWT (para futura autenticación)
JWT_SECRET_KEY=<tu-secret-key>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# API
API_TITLE=RH-Engine API
API_VERSION=1.0.0
DEBUG=true

# Paginación
DEFAULT_LIMIT=100
MAX_LIMIT=1000
```

### 3. Iniciar el servidor

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Acceder a la documentación

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Healthcheck**: http://localhost:8000/health

## 🛤️ Endpoints Disponibles

### Tickets

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v1/tickets/{codigo_proceso}` | Detalle completo de un ticket (56 columnas) |
| GET | `/v1/tickets` | Listado de tickets con filtros y paginación |

### Logística

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v1/logistica/flota` | Categorías de vehículos y trazabilidad |

**Filtros disponibles:**
- `fecha_desde`, `fecha_hasta` (YYYY-MM-DD)
- `estado` (Finalizado, En Proceso, etc.)
- `categoria` (código de categoría)
- `patente` (soporta wildcards: `*ABC*`, `ABC*`)

### Operación

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v1/operacion/estados` | Monitoreo de flujo de trabajo |

**Filtros disponibles:**
- `fecha_desde`, `fecha_hasta`
- `estado`
- `tipo_operacion` (Compra, Traslado, Venta)
- `centro` (código de centro)

### Auditoría

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v1/auditoria/pesos` | Análisis financiero y de inventario |

**Filtros disponibles:**
- `fecha_desde`, `fecha_hasta`
- `estado`
- `peso_neto_min`, `peso_neto_max`
- `radioactivo`

### Transportistas

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v1/transportistas` | Gestión de terceros y choferes |

**Filtros disponibles:**
- `fecha_desde`, `fecha_hasta`
- `estado`
- `transportista` (código de transportista)
- `chofer` (código de chofer)

### Resumen

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v1/resumen` | KPIs y agregaciones para dashboards |

**Filtros disponibles:**
- `fecha_desde`, `fecha_hasta`

**Métricas retornadas:**
- `total_pesajes`
- `peso_neto_total`
- `peso_neto_promedio`
- `patentes_unicas`
- `transportistas_activos`
- `centros_activos`

---

## 🆕 Endpoints v2 (View_Ticket_chatarra - 102 columnas)

### Tickets v2

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v2/tickets/{ticket}` | Ficha completa de un ticket (102 columnas) |
| GET | `/v2/tickets` | Listado con filtros extendidos y paginación |

**Filtros disponibles en listado:**
- `fecha_desde`, `fecha_hasta` (YYYY-MM-DD)
- `estado_ticket`, `estado_chatarra`
- `tipo_ticket`, `tipo_proceso_ticket`
- `cod_proveedor`, `cod_material`
- `centro`, `patente` (wildcards)
- `orden_compra`, `comprador`, `turno`

### Comercial v2

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v2/comercial/resumen` | Dashboard ejecutivo con KPIs financieros |
| GET | `/v2/comercial/tiempos-ciclo` | Análisis de SLA y eficiencia operativa |

**KPIs retornados en `/resumen`:**
- `total_tickets`
- `cantidad_bruta_total_kg`
- `cantidad_material_total_kg`
- `valor_total_clp`
- `valor_total_usd`
- `flete_total_clp`
- `tickets_por_estado`
- `promedio_tiempo_ciclo_min`
- `proveedores_activos`
- `transportistas_activos`

### Proveedores v2

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/v2/proveedores/analisis` | Rendimiento por proveedor/zona/región |
| GET | `/v2/proveedores/ranking` | Top N proveedores por valor/volumen/eficiencia |

**Filtros disponibles:**
- `fecha_desde`, `fecha_hasta`
- `cod_proveedor`, `region`, `zona`
- `clasificacion_prov`, `segmento_prov`, `tipo_prov`

**Datos retornados:**
- Información geográfica (región, zona, población)
- Clasificación y segmento
- Volumen de tickets y material (kg)
- Valorización total (CLP)
- Tiempo promedio de entrega (min)
- Eficiencia (%)

---

## 📊 Ejemplos de Uso

### Obtener detalle de ticket

```bash
curl http://localhost:8000/v1/tickets/12345
```

**Respuesta:**
```json
{
  "data": {
    "N_Codigo_Proceso": 12345,
    "Fecha_Proceso": "2026-04-01",
    "Hora_Proceso": "2026-04-01T08:30:00",
    "De_Patente": "ABCD12",
    "Q_Peso_Bruto": 45000,
    "Q_Peso_Tara": 15000,
    "Q_Peso_Neto": 30000,
    "...": "..."
  },
  "meta": {
    "query_time_ms": 120,
    "columns_returned": 56
  }
}
```

### Listar logística de flota con filtros

```bash
curl "http://localhost:8000/v1/logistica/flota?fecha_desde=2026-04-01&fecha_hasta=2026-04-09&categoria=BCAM&limit=50"
```

**Respuesta:**
```json
{
  "data": [
    {
      "N_Codigo_Proceso": 12345,
      "Fecha_Proceso": "2026-04-01",
      "Hora_Proceso": "2026-04-01T08:30:00",
      "De_Estado_Proceso": "Finalizado",
      "De_Codigo_Categoria_Camion": "BCAM",
      "De_Categoria_Camion": "Batea Camión",
      "De_Patente": "ABCD12"
    }
  ],
  "meta": {
    "total": 50,
    "limit": 50,
    "offset": 0,
    "has_more": true,
    "query_time_ms": 145,
    "filters_applied": ["fecha_desde", "fecha_hasta", "categoria"]
  }
}
```

### Auditoría de pesos con rango de peso neto

```bash
curl "http://localhost:8000/v1/auditoria/pesos?peso_neto_min=25000&peso_neto_max=35000&limit=100"
```

### 🆕 Ejemplos v2

#### Obtener ficha completa de ticket (102 columnas)

```bash
curl http://localhost:8000/v2/tickets/000000443476
```

**Respuesta:**
```json
{
  "data": {
    "ticket": "000000443476",
    "estado_ticket": "Procesado",
    "estado_chatarra": "Aceptado",
    "tipo_ticket": "Compra",
    "fecha": "2026-04-01",
    "proveedor": "Metales del Sur S.A.",
    "rut_proveedor": "76.123.456-7",
    "region_proveedor": "Metropolitana",
    "zona_proveedor": "Sur",
    "transportista": "Transportes Rápidos",
    "patente": "ABCD12",
    "material": "Chatarra Pesada",
    "cantidad_bruta": "32000.50",
    "cantidad_material": "31500.00",
    "valor_total": "26775000.00",
    "monto_flete_a_pagar": "450000.00",
    "orden_compra": 12345,
    "centro": "PLANTA_NORTE",
    "datetime_abierto": "2026-04-01T06:00:00",
    "datetime_llegada": "2026-04-01T07:00:00",
    "datetime_procesado": "2026-04-01T09:15:00",
    "tiempo_ciclo_procesado_min": 195,
    "...": "..."
  },
  "meta": {
    "query_time_ms": 145,
    "columns_returned": 102
  }
}
```

#### Dashboard comercial

```bash
curl "http://localhost:8000/v2/comercial/resumen?fecha_desde=2026-04-01&fecha_hasta=2026-04-09"
```

**Respuesta:**
```json
{
  "data": {
    "total_tickets": 15420,
    "cantidad_bruta_total_kg": 462600000,
    "cantidad_material_total_kg": 450000000,
    "valor_total_clp": 85000000000,
    "flete_total_clp": 4200000000,
    "promedio_tiempo_ciclo_min": 180,
    "proveedores_activos": 342,
    "transportistas_activos": 28
  },
  "meta": {
    "periodo": { "desde": "2026-04-01", "hasta": "2026-04-09" },
    "query_time_ms": 95,
    "ttl_seconds": 60
  }
}
```

#### Análisis de proveedores por región

```bash
curl "http://localhost:8000/v2/proveedores/analisis?region=Metropolitana&limit=10"
```

**Respuesta:**
```json
{
  "data": [
    {
      "cod_proveedor": "PRV-001",
      "proveedor": "Metales del Sur S.A.",
      "region": "Metropolitana",
      "zona": "Sur",
      "clasificacion_prov": "Premium",
      "tickets_mes": 45,
      "cantidad_material_kg": 1250000,
      "valor_total_clp": 235000000,
      "promedio_tiempo_entrega_min": 165,
      "eficiencia_pct": 96.2
    }
  ],
  "meta": {
    "total": 34,
    "limit": 10,
    "offset": 0,
    "has_more": true,
    "query_time_ms": 178,
    "filters_applied": ["region", "fecha_desde", "fecha_hasta"]
  }
}
```

## 🔧 Estructura del Proyecto

```
aza_api/
├── app/
│   ├── __init__.py
│   ├── main.py              # Punto de entrada FastAPI
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py        # Configuración con Pydantic Settings (v1 + v2)
│   │   └── datalake.py      # Motor DuckDB (v1 + v2)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py       # Modelos Pydantic v1
│   │   └── schemas_v2.py    # Modelos Pydantic v2 (102 columnas)
│   └── routers/
│       ├── __init__.py
│       ├── tickets.py       # Endpoints v1 tickets
│       ├── logistica.py     # Endpoints v1 logística
│       ├── operacion.py     # Endpoints v1 operación
│       ├── auditoria.py     # Endpoints v1 auditoría
│       ├── transportistas.py # Endpoints v1 transportistas
│       ├── resumen.py       # Endpoints v1 resumen
│       ├── admin.py         # Health, metrics, cache
│       ├── v2_tickets.py    # 🆕 Endpoints v2 tickets (102 cols)
│       ├── v2_comercial.py  # 🆕 Endpoints v2 comercial
│       └── v2_proveedores.py # 🆕 Endpoints v2 proveedores
├── .env.example             # Plantilla de configuración (v1 + v2)
├── requirements.txt         # Dependencias Python
├── PRD.md                   # Documento de requisitos v1
├── PRD_V2_Ticket_Chatarra.md # 🆕 Documento de requisitos v2
└── README.md                # Este archivo
```

## 🎯 Optimizaciones de Rendimiento

### Predicate Pushdown

DuckDB resuelve los filtros **antes** de descargar datos del parquet:

```
┌─────────────────────────────────────────────────┐
│  API Request: ?fecha_desde=2026-04-01&estado=Finalizado  │
├─────────────────────────────────────────────────┤
│  DuckDB genera:                                  │
│  SELECT cols FROM read_parquet('azure://...')   │
│  WHERE TRY_CAST(Id_Ticket AS BIGINT) > 0        │
│    AND Fecha_Proceso >= '2026-04-01'            │
│    AND De_Estado_Proceso = 'Finalizado'          │
│  LIMIT 100 OFFSET 0                              │
├─────────────────────────────────────────────────┤
│  → Solo se descargan los row groups relevantes  │
│  → Solo las columnas solicitadas                │
│  → ~90% menos de transferencia vs full scan     │
└─────────────────────────────────────────────────┘
```

### Columnas por Endpoint

Cada endpoint solicita solo las columnas necesarias:

| Endpoint | Columnas | Ahorro aprox. |
|----------|----------|---------------|
| `/v1/logistica/flota` | 7 | ~87% |
| `/v1/operacion/estados` | 8 | ~85% |
| `/v1/auditoria/pesos` | 10 | ~82% |
| `/v1/transportistas` | 10 | ~82% |
| `/v1/tickets/{id}` | 56 | 0% (detalle completo) |
| `/v1/procesos/{id}` | 56 | 0% (detalle completo) |

## 🔐 Seguridad

### Estado Actual

- Zero-trust architecture (lista para autenticación)
- **Autenticación**: Deuda Técnica — pendiente de definición de requisitos
- **Rate Limiting**: Deuda Técnica — pendiente de definición de requisitos

### Roadmap Seguridad

- [ ] Autenticación JWT con tokens de acceso
- [ ] Rate limiting por cliente
- [ ] API keys para servicios internos

## 📈 Roadmap

### Fase 1 — Core ✅ (Completado)
- [x] Setup FastAPI + DuckDB + estructura de proyecto
- [x] Implementar `fetch_datalake_data()` con pushdown completo
- [x] Endpoint `/v1/tickets/{codigo_proceso}`
- [x] Endpoint `/v1/logistica/flota`
- [x] Endpoint `/v1/operacion/estados`
- [x] Endpoint `/v1/auditoria/pesos`
- [x] Validación de query params con Pydantic
- [x] Error handling estándar

### Fase 2 — Expansión ✅ (Completado)
- [x] Endpoint `/v1/transportistas`
- [x] Endpoint `/v1/resumen` (agregaciones)
- [x] Logging estructurado
- [ ] ~~Autenticación JWT~~ → **Deuda Técnica** (pendiente de definición)
- [ ] ~~Rate limiting básico~~ → **Deuda Técnica** (pendiente de definición)

### Fase 3 — Producción ✅ (Completado)
- [x] Caché de queries frecuentes con TTL configurable
- [x] Métricas y monitoring (`/metrics`, `/health/detailed`)
- [x] Tests de integración
- [x] Healthcheck avanzado con verificación de Azure
- [ ] ~~Autenticación JWT~~ → **Deuda Técnica** (pendiente de definición)

---

## 🆕 Roadmap v2 (View_Ticket_chatarra)

### Fase 1 — Fundamentos ✅ (Completado)
- [x] Actualizar `config.py` con settings v2
- [x] Actualizar `datalake.py` con funciones v2
- [x] Definir filtro global: `TRY_CAST(ticket AS BIGINT) > 0`
- [x] Crear `schemas_v2.py` con modelos Pydantic
- [x] Router `/v2/tickets` (listado + detalle)
- [x] Router `/v2/comercial` (resumen + tiempos-ciclo)
- [x] Router `/v2/proveedores` (análisis + ranking)

### Fase 2 — Expansión (Pendiente)
- [ ] `/v2/materiales/valorizacion` — Precios y volúmenes por material
- [ ] `/v2/ordenes-compra/seguimiento` — Tracking de OC
- [ ] `/v2/fletes/analisis` — Gestión de fletes
- [ ] `/v2/tickets/{id}/timeline` — Línea de tiempo de estados
- [ ] `/v2/tickets/{id}/tiempos` — Métricas de ciclo detalladas

### Fase 3 — Avanzado (Pendiente)
- [ ] `/v2/comercial/proyecciones` — Metas vs realidad (TPV)
- [ ] Agregaciones complejas con WINDOW functions
- [ ] Caché por rango de fechas
- [ ] Rate limiting específico por endpoint

## 🧪 Testing

```bash
# Ejecutar tests (pendiente de implementación)
pytest

# Test de healthcheck
curl http://localhost:8000/health
```

## 📝 Notas Técnicas

### Filtro Global

Todos los endpoints aplican implícitamente:

```sql
TRY_CAST(Id_Ticket AS BIGINT) > 0
```

Esto elimina el **56.59% de ruido** detectado en el DataLake, retornando solo registros con trazabilidad garantizada.

### Formatos de Fecha

- **Input**: `YYYY-MM-DD` (ej: `2026-04-01`)
- **Output**: `YYYY-MM-DD` para fechas, `ISO 8601` para timestamps

### Paginación

- `limit`: 1-1000 (default: 100)
- `offset`: 0+ (default: 0)
- `has_more`: `true` si hay más registros disponibles

### Caché

Todos los endpoints de lista y detalle utilizan caché en memoria con TTL configurable.

**Query parameter:**
- `?cache=false` → Omite el caché y fuerza traer datos nuevos desde Azure

**Headers de respuesta:**
- `X-Cache-Status`: `HIT` o `MISS`
- `X-Cache-TTL`: Segundos restantes antes de expirar
- `Cache-Control`: `public, max-age=<ttl>`

**TTLs por defecto:**

| Endpoint | TTL | Razón |
|----------|-----|-------|
| `/v1/resumen` | 1 min | KPIs cambian frecuentemente |
| `/v1/tickets` (listado) | 2 min | Datos dinámicos |
| `/v1/logistica/flota` | 3 min | Datos semi-estables |
| `/v1/operacion/estados` | 2 min | Datos dinámicos |
| `/v1/auditoria/pesos` | 5 min | Datos financieros estables |
| `/v1/transportistas` | 5 min | Datos maestros |
| `/v1/tickets/{id}` | 5 min | Detalle completo estable |

**Ejemplos:**

```bash
# Con caché (default)
curl http://localhost:8000/v1/tickets/12345

# Forzar datos nuevos (sin caché)
curl "http://localhost:8000/v1/tickets/12345?cache=false"

# Ver headers de caché
curl -i http://localhost:8000/v1/resumen
# Respuesta incluye:
# X-Cache-Status: HIT
# X-Cache-TTL: 45
# Cache-Control: public, max-age=45
```

**Endpoints de administración:**

```bash
# Healthcheck detallado
curl http://localhost:8000/health/detailed

# Métricas de caché
curl http://localhost:8000/metrics

# Estado del caché
curl http://localhost:8000/cache/status

# Limpiar caché completo
curl -X POST "http://localhost:8000/cache/clear?confirm=true"

# Eliminar entrada específica
curl -X DELETE http://localhost:8000/cache/key/<key>
```

## 📄 Licencia

Propietario - AZA

## 👥 Contacto

Para soporte o consultas técnicas, contactar al equipo de desarrollo.
