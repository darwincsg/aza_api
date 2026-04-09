# 📘 PRD — RH-Engine API v2.0 (View_Ticket_Chatarra)

> **API Comercial y de Gestión de Chatarra**
>
> **Fecha:** 2026-04-09  
> **Estado:** Draft para revisión  
> **Fuente de datos:** `sqlpool/consume/View_Ticket_chatarra.parquet` (102 columnas)  
> **Versión anterior:** View_Pesaje_camion (56 columnas) — Fases 1-3 completadas ✅

---

## 1. Contexto y Evolución

### ¿Por qué una v2?

| Aspecto | View_Pesaje_camion (v1) | View_Ticket_chatarra (v2) |
|---------|------------------------|---------------------------|
| **Enfoque** | Pesaje operativo de camiones | Gestión comercial de chatarra |
| **Datos** | 56 columnas | 102 columnas (+82% más información) |
| **Timestamps** | 2 (Proceso, Peso) | 12 (ciclo completo desde apertura a cierre) |
| **Valorización** | Solo pesos brutos | Precios CLP/USD, fletes, totales |
| **Geografía** | Sin datos | Región/Zona/Distrito/Población del proveedor |
| **SLA** | Sin métricas | Tiempos de ciclo, clasificación |
| **Materiales** | No aplica | Completo con ritmo y metas |
| **Órdenes de Compra** | No aplica | OC + Posición tracking |
| **Contratos** | No aplica | Cod_Contrato_Proveedores |

### Nueva Filosofía: Del "¿Cuánto pesa?" al "¿Cuánto cuesta y cuánto tardó?"

La v1 era operativa — velocidad de camiones en báscula.  
La v2 es comercial — valorización, eficiencia, análisis de proveedores, proyecciones.

---

## 2. Nuevas Dimensiones de Datos

### 2.1 Ciclo de Vida del Ticket (12 Timestamps)

| Timestamp | Propósito | Endpoint Relacionado |
|-----------|-----------|---------------------|
| `Datetime_Abierto` | Inicio del ticket | `/v2/tickets/{id}/timeline` |
| `Datetime_En_Transito` | Sale del origen | `/v2/tickets/{id}/timeline` |
| `Datetime_Llegada` | Llega a planta | `/v2/tickets/{id}/timeline` |
| `Datetime_En_Proceso` | Ingresa a proceso | `/v2/tickets/{id}/timeline` |
| `Datetime_Clasif_Int` | Clasificación intermedia | `/v2/tickets/{id}/timeline` |
| `Datetime_Clasif_Fin` | Clasificación final | `/v2/tickets/{id}/timeline` |
| `Datetime_Pesaje_Inicial` | Primer pesaje | `/v2/tickets/{id}/timeline` |
| `Datetime_Pesaje_Final` | Peso final | `/v2/tickets/{id}/timeline` |
| `Datetime_Procesado` | Fin del proceso | `/v2/tickets/{id}/timeline` |
| `Datetime_Rechazado` | Si fue rechazado | `/v2/tickets/{id}/timeline` |
| `Datetime_Cancelado` | Si fue cancelado | `/v2/tickets/{id}/timeline` |
| `Datetime_Liberacion_Proceso` | Liberación final | `/v2/tickets/{id}/timeline` |

### 2.2 Métricas de Tiempo (SLA)

| Campo | Unidad | Descripción |
|-------|--------|-------------|
| `Tiempo_Ciclo_Llegada_Min` | Minutos | Desde apertura hasta llegada |
| `Tiempo_Ciclo_Pesaje_Min` | Minutos | Desde apertura hasta pesaje |
| `Tiempo_Ciclo_Procesado_Min` | Minutos | Desde apertura hasta procesado |
| `Tiempo_Clasificacion_Min` | Minutos | Duración de clasificación |
| `Tiempo_Llegada_Min` | Minutos | Tiempo en llegada |
| `Tiempo_Pesaje_Min` | Minutos | Tiempo en pesaje |
| `Tiempo_Promedio_Vehicular_Min` | Minutos | Promedio vehicular |
| `Tiempo_Servicio_Transporte_Min` | Minutos | Servicio de transporte |
| `TiempoAbiertoHastaFinal` | String | Descripción temporal |
| `Clasificacion_Tiempo_Ciclo` | String | Clasificación (Rápido/Lento/Normal) |
| `dias_habiles_en_curso` | Días | Días hábiles desde apertura |
| `dias_habiles_mes` | Días | Días hábiles del mes actual |

### 2.3 Valorización (Monetización)

| Campo | Moneda | Descripción |
|-------|--------|-------------|
| `valor_lista` | CLP | Valor de lista base |
| `valor_total` | CLP | Valor total calculado |
| `valor_flete_fob` | CLP | Flete FOB |
| `valor_flete_cif` | CLP | Flete CIF |
| `valor_costo_proceso` | CLP | Costo de proceso |
| `valor_complemento` | CLP | Complemento |
| `valor_bonificacion` | CLP | Bonificación |
| `valor_extra` | CLP | Extra |
| `PEX_Precio_CLP` | CLP | Precio PEX en CLP |
| `PEX_Precio_USD` | USD | Precio PEX en USD |
| `RF_Precio_CLP` | CLP | Precio RF en CLP |
| `RF_Precio_USD` | USD | Precio RF en USD |
| `Monto_Flete_Calcula` | String | Monto flete calculado |
| `Monto_Flete_A_Pagar` | String | Monto a pagar |
| `Monto_Ajuste_Flete` | String | Ajuste de flete |
| `Monto_Plan_flete_fob` | String | Plan FOB |

### 2.4 Geolocalización del Proveedor

| Campo | Ejemplo | Descripción |
|-------|---------|-------------|
| `Region_Proveedor` | "Metropolitana" | Región |
| `Zona_Proveedor` | "Norte" | Zona |
| `Poblacion_Proveedor` | "Santiago" | Comuna |
| `Distrito_Proveedor` | "Santiago Centro" | Distrito |

---

## 3. Arquitectura de Endpoints v2

### Principios Conservados de v1

| Principio | Implementación |
|-----------|----------------|
| **Predicate Pushdown** | DuckDB filtra antes de transferir |
| **Column Pruning** | Solo columnas necesarias por endpoint |
| **Paginación Nativa** | LIMIT/OFFSET en motor de datos |
| **Query Time Tracking** | Tiempo de ejecución en meta |
| **Filtro Global Implícito** | Según campo calidad de la vista |

### 3.1 Endpoints para Gestores (Dashboards y KPIs)

#### 📊 `/v2/comercial/resumen` — Dashboard Ejecutivo

**Propósito:** KPIs financieros y operativos consolidados.

**Filtros disponibles:**
| Parámetro | Tipo | Pushdown | Descripción |
|-----------|------|----------|-------------|
| `fecha_desde` | YYYY-MM-DD | ✅ | Inicio periodo |
| `fecha_hasta` | YYYY-MM-DD | ✅ | Fin periodo |
| `centro` | string | ✅ | Filtrar por centro |
| `tipo_chatarra` | string | ✅ | Tipo de chatarra |
| `region` | string | ✅ | Región proveedor |
| `grupo_compra` | string | ✅ | Grupo de compra |

**Columnas retornadas (agregaciones):**
```json
{
  "data": {
    "total_tickets": 15420,
    "cantidad_bruta_total_kg": 462600000,
    "cantidad_material_total_kg": 450000000,
    "valor_total_clp": 85000000000,
    "valor_total_usd": 95000000,
    "flete_total_clp": 4200000000,
    "tickets_por_estado": {
      "Procesado": 14000,
      "En_Proceso": 1200,
      "Rechazado": 220
    },
    "promedio_tiempo_ciclo_min": 180,
    "proveedores_activos": 342,
    "transportistas_activos": 28,
    "meta_tpv_cumplimiento_pct": 94.5
  },
  "meta": {
    "periodo": { "desde": "2026-04-01", "hasta": "2026-04-09" },
    "query_time_ms": 85,
    "ttl_seconds": 60
  }
}
```

---

#### ⏱️ `/v2/comercial/tiempos-ciclo` — Análisis de SLA

**Propósito:** Eficiencia operativa, identificación de cuellos de botella.

**Filtros adicionales:**
| Parámetro | Pushdown | Descripción |
|-----------|----------|-------------|
| `clasificacion_tiempo` | ✅ | Rápido/Normal/Lento |
| `modo_transporte` | ✅ | Modo de transporte |
| `categoria_camion` | ✅ | Categoría vehículo |

**Columnas retornadas:**
```json
{
  "data": [
    {
      "ticket": "TKT-2026-001",
      "fecha": "2026-04-01",
      "estado_ticket": "Procesado",
      "tiempo_ciclo_total_min": 240,
      "tiempo_llegada_min": 60,
      "tiempo_pesaje_min": 30,
      "tiempo_clasificacion_min": 90,
      "clasificacion_tiempo_ciclo": "Normal",
      "centro": "PLANTA_NORTE",
      "patente": "ABCD12"
    }
  ],
  "meta": {
    "total": 15420,
    "promedios": {
      "tiempo_ciclo_promedio": 180,
      "tiempo_p95": 360,
      "tiempo_p99": 480
    }
  }
}
```

---

#### 📈 `/v2/comercial/proyecciones` — Metas vs Realidad

**Propósito:** Seguimiento de TPV (Toneladas Por Volumen) y metas.

**Columnas clave:** `meta_TPV`, `PEX_Volumen_kg`, `RF_Volumen_kg`, `ritmo_material`

**Respuesta:**
```json
{
  "data": {
    "periodo": "2026-04",
    "meta_tpv_kg": 500000000,
    "real_tpv_kg": 472500000,
    "cumplimiento_pct": 94.5,
    "proyeccion_mes_kg": 520000000,
    "por_material": [
      {
        "material": "Chatarra Pesada",
        "meta_kg": 200000000,
        "real_kg": 185000000,
        "cumplimiento_pct": 92.5,
        "ritmo_promedio": "Alto"
      }
    ]
  }
}
```

---

### 3.2 Endpoints para Productores (Gestión de Compras)

#### 🏭 `/v2/proveedores/analisis` — Rendimiento por Proveedor

**Propósito:** Análisis de proveedores por zona, volumen, calidad.

**Filtros disponibles:**
| Parámetro | Pushdown | Descripción |
|-----------|----------|-------------|
| `cod_proveedor` | ✅ | Código específico |
| `region` | ✅ | Región proveedor |
| `zona` | ✅ | Zona |
| `clasificacion_prov` | ✅ | Clasificación proveedor |
| `segmento_prov` | ✅ | Segmento |
| `tipo_prov` | ✅ | Tipo de proveedor |

**Columnas retornadas (ejemplo):**
```json
{
  "data": [
    {
      "cod_proveedor": "PRV-001",
      "proveedor": "Metales del Sur S.A.",
      "rut_proveedor": "76.123.456-7",
      "region": "Metropolitana",
      "zona": "Sur",
      "poblacion": "La Florida",
      "clasificacion_prov": "Premium",
      "segmento_prov": "Industrial",
      "tipo_prov": "Mayorista",
      "tickets_mes": 45,
      "cantidad_material_kg": 1250000,
      "valor_total_clp": 235000000,
      "promedio_tiempo_entrega_min": 165,
      "eficiencia_pct": 96.2
    }
  ]
}
```

---

#### 📦 `/v2/materiales/valorizacion` — Precios y Volúmenes

**Propósito:** Análisis de materiales por precio, volumen, tendencias.

**Filtros:**
| Parámetro | Pushdown | Descripción |
|-----------|----------|-------------|
| `cod_material` | ✅ | Material específico |
| `tipo_chatarra` | ✅ | Tipo de chatarra |
| `grupo_compra` | ✅ | Grupo |

**Columnas clave:** `material`, `PEX_Precio_CLP`, `PEX_Precio_USD`, `cantidad_material`, `valor_total`

---

#### 📋 `/v2/ordenes-compra/seguimiento` — Tracking de OC

**Propósito:** Seguimiento de órdenes de compra y sus posiciones.

**Filtros:**
| Parámetro | Pushdown | Descripción |
|-----------|----------|-------------|
| `orden_compra` | ✅ | Número OC |
| `posicion_oc` | ✅ | Posición específica |
| `cod_proveedor` | ✅ | Proveedor |

**Columnas clave:** `Orden_Compra`, `Posicion_Orden_Compra`, `Cod_Contrato_Proveedores`, `proveedor`, `material`

---

### 3.3 Endpoints para Programadores (Trazabilidad)

#### 🎫 `/v2/tickets/{ticket}` — Ficha Completa

**Propósito:** Vista completa de un ticket con las 102 columnas.

**Respuesta:**
```json
{
  "data": {
    "ticket": "TKT-2026-001",
    "cod_estado_ticket": 5,
    "estado_ticket": "Procesado",
    "estado_chatarra": "Aceptado",
    "tipo_ticket": "Compra",
    "tipo_proceso_ticket": "Directo",
    "fecha": "2026-04-01",
    "anno": 2026,
    "mes": "04",
    "periodo": "2026-04",
    "turno": "Mañana",
    "proveedor": "Metales del Sur S.A.",
    "rut_proveedor": "76.123.456-7",
    "region_proveedor": "Metropolitana",
    "zona_proveedor": "Sur",
    "transportista": "Transportes Rápidos",
    "rut_transportista": "76.987.654-3",
    "nombre_conductor": "Juan Pérez",
    "rut_conductor": "12.345.678-9",
    "patente": "ABCD12",
    "categoria_camion": "Batea",
    "cod_categoria_camion": "BCAM",
    "material": "Chatarra Pesada",
    "cod_material": "CPES",
    "cantidad_bruta": "32000.50",
    "cantidad_material": "31500.00",
    "cantidad_impurezas": "500.50",
    "pex_volumen_kg": 31500.00,
    "pex_precio_clp": "850.00",
    "pex_precio_usd": "0.95",
    "valor_total": "26775000.00",
    "monto_flete_a_pagar": "450000.00",
    "orden_compra": 12345,
    "posicion_orden_compra": 1,
    "cod_contrato_proveedores": 789,
    "timestamps": {
      "abierto": "2026-04-01T06:00:00",
      "llegada": "2026-04-01T07:00:00",
      "pesaje_inicial": "2026-04-01T07:15:00",
      "clasif_inicio": "2026-04-01T07:30:00",
      "clasif_fin": "2026-04-01T08:30:00",
      "pesaje_final": "2026-04-01T09:00:00",
      "procesado": "2026-04-01T09:15:00"
    },
    "tiempos": {
      "ciclo_total_min": 195,
      "llegada_min": 60,
      "pesaje_min": 15,
      "clasificacion_min": 60
    },
    "centro": "PLANTA_NORTE",
    "sector": "Recepción",
    "punto_descarga": "Báscula A",
    "comprador": "Pedro Gómez"
  },
  "meta": {
    "query_time_ms": 120,
    "columns_returned": 102,
    "ttl_seconds": 300
  }
}
```

---

#### 📅 `/v2/tickets/{ticket}/timeline` — Línea de Tiempo

**Propósito:** Estados del ticket en orden cronológico.

**Columnas:** Los 12 timestamps con duraciones entre estados.

---

#### ⏲️ `/v2/tickets/{ticket}/tiempos` — Métricas de Ciclo

**Propósito:** Análisis detallado de tiempos del ticket.

**Respuesta:**
```json
{
  "data": {
    "ticket": "TKT-2026-001",
    "clasificacion_tiempo_ciclo": "Normal",
    "tiempos": {
      "abierto_a_llegada_min": 60,
      "llegada_a_pesaje_inicial_min": 15,
      "pesaje_inicial_a_clasif_min": 15,
      "clasificacion_duracion_min": 60,
      "clasif_a_pesaje_final_min": 30,
      "pesaje_final_a_procesado_min": 15,
      "tiempo_total_ciclo_min": 195
    },
    "benchmarks": {
      "vs_promedio_material": "+8%",
      "vs_promedio_proveedor": "-5%",
      "percentil": "P65"
    }
  }
}
```

---

### 3.4 Endpoints Transversales

#### 🔍 `/v2/tickets` — Búsqueda y Listado

**Propósito:** Listado filtrable de tickets (similar a v1 pero con más filtros).

**Filtros extendidos:**
| Parámetro | Pushdown | Descripción |
|-----------|----------|-------------|
| `fecha_desde/hasta` | ✅ | Rango fecha |
| `estado_ticket` | ✅ | Estado del ticket |
| `estado_chatarra` | ✅ | Estado chatarra |
| `tipo_ticket` | ✅ | Tipo |
| `tipo_proceso_ticket` | ✅ | Proceso |
| `proveedor` | ✅ | Código proveedor |
| `material` | ✅ | Código material |
| `centro` | ✅ | Centro |
| `patente` | ✅ | Patente (ILIKE) |
| `orden_compra` | ✅ | OC |
| `comprador` | ✅ | Comprador |
| `flag_compra` | ✅ | Flag compra |
| `turno` | ✅ | Turno |

---

#### 💰 `/v2/fletes/analisis` — Gestión de Fletes

**Propósito:** Análisis de costos de transporte, ajustes, planes.

**Columnas clave:** `Monto_Flete_Calcula`, `Monto_Flete_A_Pagar`, `Monto_Ajuste_Flete`, `Cod_Lista_Fletes`, `valor_flete_fob`, `valor_flete_cif`

---

## 4. Matriz de Columnas por Endpoint

| Endpoint | Columnas | Ahorro vs 102 cols |
|----------|----------|-------------------|
| `/v2/comercial/resumen` | Agregaciones (~15) | ~85% |
| `/v2/comercial/tiempos-ciclo` | ~20 campos | ~80% |
| `/v2/proveedores/analisis` | ~15 campos | ~85% |
| `/v2/materiales/valorizacion` | ~12 campos | ~88% |
| `/v2/ordenes-compra/seguimiento` | ~15 campos | ~85% |
| `/v2/tickets/{id}` | 102 (completo) | 0% |
| `/v2/tickets/{id}/timeline` | ~15 timestamps | ~85% |
| `/v2/tickets/{id}/tiempos` | ~12 métricas | ~88% |
| `/v2/tickets` (lista) | ~25 campos | ~75% |
| `/v2/fletes/analisis` | ~15 campos | ~85% |

---

## 5. Roadmap de Implementación v2

### Fase 1 — Fundamentos (Semana 1-2)
- [ ] Actualizar `datalake.py` para soportar View_Ticket_chatarra
- [ ] Nuevo campo de calidad: verificar filtro global para esta vista
- [ ] Schema Pydantic para 102 columnas
- [ ] Tests de conectividad con nuevo parquet

### Fase 2 — Endpoints Core (Semana 3-4)
- [ ] `GET /v2/tickets/{ticket}` — Ficha completa
- [ ] `GET /v2/tickets` — Listado con filtros extendidos
- [ ] `GET /v2/comercial/resumen` — Dashboard ejecutivo
- [ ] `GET /v2/proveedores/analisis` — Análisis proveedores

### Fase 3 — Especialización (Semana 5-6)
- [ ] `GET /v2/comercial/tiempos-ciclo` — SLA
- [ ] `GET /v2/tickets/{id}/timeline` — Timeline
- [ ] `GET /v2/tickets/{id}/tiempos` — Métricas ciclo
- [ ] `GET /v2/materiales/valorizacion` — Materiales
- [ ] `GET /v2/ordenes-compra/seguimiento` — OC
- [ ] `GET /v2/fletes/analisis` — Fletes

### Fase 4 — Avanzado (Semana 7-8)
- [ ] `GET /v2/comercial/proyecciones` — Proyecciones TPV
- [ ] Agregaciones complejas en DuckDB (GROUP BY, WINDOW)
- [ ] Caché por rango de fechas
- [ ] Rate limiting específico por endpoint

---

## 6. Nuevos Filtros Pushdown

| Parámetro | Columna | Operador | Endpoint |
|-----------|---------|----------|----------|
| `tipo_chatarra` | `tipo_chatarra` | `=` | Comercial, Materiales |
| `region` | `Region_Proveedor` | `=` | Proveedores, Comercial |
| `zona` | `Zona_Proveedor` | `=` | Proveedores |
| `clasificacion_prov` | `clasificacion_prov` | `=` | Proveedores |
| `segmento_prov` | `segmento_prov` | `=` | Proveedores |
| `tipo_prov` | `tipo_prov` | `=` | Proveedores |
| `orden_compra` | `Orden_Compra` | `=` | OC, Tickets |
| `posicion_oc` | `Posicion_Orden_Compra` | `=` | OC |
| `turno` | `Turno` | `=` | Tickets, Tiempos |
| `comprador` | `comprador` | `=` | Tickets |
| `cod_material` | `cod_material` | `=` | Materiales |
| `grupo_compra` | `grupocompra` | `=` | Materiales, Comercial |
| `modo_transporte` | `modo_transporte` | `=` | Tiempos |
| `clasificacion_tiempo` | `Clasificacion_Tiempo_Ciclo` | `=` | Tiempos |

---

## 7. Apéndice: Columnas View_Ticket_chatarra (102)

### Identificadores y Referencias
- `ticket` — ID del ticket
- `Cod_Contrato_Proveedores` — Código de contrato de proveedores
- `Cod_Lista_Fletes` — Código/lista de fletes
- `Orden_Compra` — Número de orden de compra
- `Posicion_Orden_Compra` — Posición de la orden
- `cod_material` — Código de material
- `cod_proveedor` — Código de proveedor
- `cod_transportista` — Código de transportista
- `cod_categoria_camion` — Código de categoría de camión
- `cod_estado_ticket` — Código de estado del ticket
- `cod_procedencia` — Código de procedencia
- `cod_sector` — Código de sector
- `de_codigo_sociedad` — Código de sociedad

### Fechas y Tiempos de Proceso
- `fecha` — Fecha del registro
- `FECHA_CARGA` — Fecha de carga
- `Datetime_Abierto` — Fecha/hora apertura
- `Datetime_En_Transito` — Fecha/hora en tránsito
- `Datetime_Llegada` — Fecha/hora llegada
- `Datetime_En_Proceso` — Fecha/hora en proceso
- `Datetime_Clasif_Int` — Fecha/hora clasificación intermedia
- `Datetime_Clasif_Fin` — Fecha/hora clasificación final
- `Datetime_Pesaje_Inicial` — Fecha/hora pesaje inicial
- `Datetime_Pesaje_Final` — Fecha/hora pesaje final
- `Datetime_Procesado` — Fecha/hora procesado
- `Datetime_Rechazado` — Fecha/hora rechazo
- `Datetime_Cancelado` — Fecha/hora cancelación
- `Datetime_Liberacion_Proceso` — Fecha/hora liberación de proceso
- `anno` — Año
- `mes` — Mes
- `periodo` — Periodo

### Métricas de Tiempo (SLA / Ciclo)
- `Clasificacion_Tiempo_Ciclo` — Clasificación del tiempo de ciclo
- `TiempoAbiertoHastaFinal` — Tiempo desde apertura a cierre final
- `Tiempo_Ciclo_Llegada_Min` — Minutos de ciclo hasta llegada
- `Tiempo_Ciclo_Pesaje_Min` — Minutos de ciclo hasta pesaje
- `Tiempo_Ciclo_Procesado_Min` — Minutos de ciclo hasta procesado
- `Tiempo_Clasificacion_Min` — Minutos de clasificación
- `Tiempo_Llegada_Min` — Minutos de llegada
- `Tiempo_Pesaje_Min` — Minutos de pesaje
- `Tiempo_Promedio_Vehicular_Min` — Minutos promedio vehicular
- `Tiempo_Servicio_Transporte_Min` — Minutos de servicio transporte
- `dias_habiles_en_curso` — Días hábiles transcurridos
- `dias_habiles_mes` — Días hábiles del mes

### Estado y Clasificaciones
- `estado_ticket` — Estado del ticket
- `estado_chatarra` — Estado del flujo de chatarra
- `tipo_ticket` — Tipo de ticket
- `tipo_proceso_ticket` — Tipo de proceso del ticket
- `tipo_chatarra` — Tipo de chatarra
- `categoria_camion` — Categoría del camión
- `clasificacion_prov` — Clasificación del proveedor
- `segmento_prov` — Segmento del proveedor
- `tipo_prov` — Tipo de proveedor
- `tipo_prov_2` — Tipo de proveedor (clasificación secundaria)
- `grupocompra` — Grupo de compra
- `material` — Material
- `ritmo_material` — Ritmo/cadencia del material
- `flag_compra` — Flag de compra
- `Turno` — Turno operativo
- `Procedencia` — Procedencia

### Pesos y Cantidades
- `cantidad_bruta` — Cantidad bruta
- `cantidad_material` — Cantidad de material
- `cantidad_impurezas` — Cantidad de impurezas
- `Peso_Salida` — Peso de salida
- `PEX_Volumen_kg` — Volumen PEX en kg
- `RF_Volumen_kg` — Volumen RF en kg

### Montos, Precios y Valorización
- `Monto_Flete_Calcula` — Monto de flete calculado
- `Monto_Flete_A_Pagar` — Monto de flete a pagar
- `Monto_Ajuste_Flete` — Monto de ajuste de flete
- `Monto_Plan_flete_fob` — Monto planificado flete FOB
- `valor_lista` — Valor de lista
- `valor_total` — Valor total
- `valor_flete_fob` — Valor de flete FOB
- `valor_flete_cif` — Valor de flete CIF
- `valor_costo_proceso` — Costo de proceso
- `valor_complemento` — Valor complemento
- `valor_bonificacion` — Valor bonificación
- `valor_extra` — Valor extra
- `PEX_Precio_CLP` — Precio PEX en CLP
- `PEX_Precio_USD` — Precio PEX en USD
- `RF_Precio_CLP` — Precio RF en CLP
- `RF_Precio_USD` — Precio RF en USD
- `meta_TPV` — Meta TPV
- `tipo_cambio_usd` — Tipo de cambio USD
- `tipo_cambio_usd_dia` — Tipo de cambio USD del día

### Proveedor
- `proveedor` — Nombre del proveedor
- `rut_proveedor` — RUT del proveedor
- `Distrito_Proveedor` — Distrito del proveedor
- `Poblacion_Proveedor` — Población/comuna del proveedor
- `Region_Proveedor` — Región del proveedor
- `Zona_Proveedor` — Zona del proveedor

### Transporte y Conductor
- `transportista` — Nombre de transportista
- `rut_transportista` — RUT del transportista
- `Nombre_Conductor` — Nombre del conductor
- `Rut_Conductor` — RUT del conductor
- `patente` — Patente del vehículo
- `modo_transporte` — Modo de transporte

### Centro, Sector y Descarga
- `centro` — Código de centro
- `centro_txt` — Nombre/texto de centro
- `sector` — Sector
- `punto_descarga` — Punto de descarga
- `comprador` — Comprador responsable

### Observaciones y Campos Libres
- `de_observaciones` — Observaciones del registro

---

## 8. Compatibilidad y Migración

### v1 → v2
- Los endpoints v1 continúan operando con View_Pesaje_camion
- v2 usa View_Ticket_chatarra (vista complementaria, no reemplazo)
- Los clientes pueden migrar gradualmente

### Convención de URLs
- v1: `/v1/...` (operacional)
- v2: `/v2/...` (comercial/gestión)

### Datos Compartidos
Ambas vistas comparten `FECHA_CARGA` para sincronización temporal.
