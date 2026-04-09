# 📘 Guía de Negocio — RH-Engine API

> **Documentación orientada a valor comercial y oportunidades de negocio**
> 
> **Fecha:** 2026-04-09  
> **Audiencia:** Gerentes, analistas comerciales, equipos de compras, logística y finanzas

---

## 📖 Introducción

Esta API no es solo una herramienta técnica — es una **palanca estratégica** para transformar datos operativos en ventajas competitivas. Cada endpoint está diseñado para responder preguntas de negocio críticas y habilitar decisiones basadas en evidencia.

### Dos Mundos de Datos

| Dimensión | **V1 — Movimientos Externos** | **V2 — Movimientos Internos** |
|-----------|-------------------------------|-------------------------------|
| **Fuente** | `View_Pesaje_camion.parquet` | `View_Ticket_chatarra.parquet` |
| **Enfoque** | Pesaje de camiones en báscula | Gestión completa de chatarra |
| **Pregunta clave** | ¿Cuánto pesa? ¿Cuándo pasó? | ¿Cuánto cuesta? ¿Cuánto tardó? ¿Qué rentabilidad genera? |
| **Datos** | 56 columnas operativas | 102 columnas comerciales |
| **Valor de negocio** | Trazabilidad logística | Rentabilidad, SLA, análisis de proveedores |

---

# 🚛 V1 — Movimientos Externos (Pesaje de Camiones)

> **Filosofía:** Control operativo del flujo de camiones. Ideal para logística, auditoría de pesos y trazabilidad de transporte.

## Endpoints Disponibles

---

## 1. `/v1/tickets/{codigo_proceso}` — Detalle de Pesaje

### 🎯 Propósito de Negocio

Obtener la **ficha completa de un pesaje específico** con todos los datos operativos: pesos, balanzas usadas, transportista, chofer, y timestamps del proceso.

### 💡 Oportunidad de Negocio

- **Auditoría forense:** Cuando hay discrepancias de peso, este endpoint entrega toda la evidencia en una sola llamada.
- **Trazabilidad completa:** Permite reconstruir el historial de un camión específico para investigar patrones de comportamiento.
- **Validación de contratos:** Verificar que los pesos facturados coinciden con los pesos registrados en báscula.

### 📊 Ejemplo de Uso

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
    "De_Nombre_Transportista": "Transportes Rápidos Ltda.",
    "De_Nombre_Chofer": "Juan Pérez González",
    "De_Rut_Chofer": "12.345.678-9",
    "Q_Peso_Bruto": 45000,
    "Q_Peso_Tara": 15000,
    "Q_Peso_Neto": 30000,
    "De_Balanza_Peso_Bruto": "Báscula Norte",
    "De_Balanza_Peso_Tara": "Báscula Norte",
    "De_Estado_Proceso": "Finalizado",
    "De_Tipo_Operacion": "Compra",
    "Flg_Radioactivo": false
  },
  "meta": {
    "query_time_ms": 120,
    "columns_returned": 56
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** Un proveedor reclama que se le pagó menos peso del declarado.

**Acción:** Consultar el ticket específico y verificar:
- Peso neto registrado
- Balanzas utilizadas (¿calibradas?)
- Timestamps (¿hubo demora anormal?)
- Chofer y transportista (¿es el mismo que declaró?)

**Resultado:** Evidencia objetiva para resolver la disputa en minutos, no días.

---

## 2. `/v1/tickets` — Listado de Pesajes

### 🎯 Propósito de Negocio

Listar múltiples pesajes con filtros por fecha, estado, tipo de operación y centro. Con paginación para manejar grandes volúmenes.

### 💡 Oportunidad de Negocio

- **Reportes diarios/semanales:** Extraer todos los pesajes de un período para consolidar volúmenes comprados.
- **Detección de anomalías:** Filtrar por estado "En Proceso" para identificar camiones retenidos más de lo normal.
- **Segmentación por tipo de operación:** Separar compras, traslados y ventas para análisis de flujo de materiales.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v1/tickets?fecha_desde=2026-04-01&fecha_hasta=2026-04-09&estado=Finalizado&limit=100"
```

**Respuesta:**
```json
{
  "data": [
    {
      "N_Codigo_Proceso": 12345,
      "Fecha_Proceso": "2026-04-01",
      "De_Patente": "ABCD12",
      "Q_Peso_Neto": 30000,
      "De_Estado_Proceso": "Finalizado",
      "De_Tipo_Operacion": "Compra"
    }
  ],
  "meta": {
    "total": 1547,
    "limit": 100,
    "offset": 0,
    "has_more": true,
    "query_time_ms": 145
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** El gerente de compras necesita saber cuántas toneladas se compraron esta semana.

**Acción:** Listar todos los tickets con `tipo_operacion=Compra` en el rango de fechas, sumar `Q_Peso_Neto`.

**Resultado:** Volumen total de compras en tiempo real, sin esperar reportes manuales de operaciones.

---

## 3. `/v1/logistica/flota` — Categorías de Vehículos y Trazabilidad

### 🎯 Propósito de Negocio

Analizar la composición de la flota que ingresa a planta: categorías de camiones, patentes, y frecuencia de uso.

### 💡 Oportunidad de Negocio

- **Optimización de capacidad:** Identificar qué categorías de camiones son más frecuentes y ajustar la programación de descargas.
- **Control de acceso:** Verificar que solo camiones autorizados (patentes registradas) estén ingresando.
- **Negociación con transportistas:** Saber qué transportistas mueven más volumen para negociar mejores tarifas.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v1/logistica/flota?fecha_desde=2026-04-01&categoria=BCAM&limit=50"
```

**Respuesta:**
```json
{
  "data": [
    {
      "N_Codigo_Proceso": 12345,
      "Fecha_Proceso": "2026-04-01",
      "De_Codigo_Categoria_Camion": "BCAM",
      "De_Categoria_Camion": "Batea Camión",
      "De_Patente": "ABCD12",
      "De_Nombre_Transportista": "Transportes Rápidos Ltda."
    }
  ],
  "meta": {
    "total": 342,
    "limit": 50,
    "query_time_ms": 132
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** La planta está saturada en horas pico. Se necesita entender el flujo de camiones.

**Acción:** Listar la flota por categoría y hora de llegada. Identificar que el 60% son camiones batea que llegan entre 7:00-9:00.

**Resultado:** Re-programar ventanas de descarga para distribuir la carga y reducir tiempos de espera en un 40%.

---

## 4. `/v1/operacion/estados` — Monitoreo de Flujo de Trabajo

### 🎯 Propósito de Negocio

Seguir el estado de las operaciones en tiempo real: cuántos procesos están "En Proceso", "Finalizado", "Rechazado", etc.

### 💡 Oportunidad de Negocio

- **Alertas tempranas:** Si el número de procesos "En Proceso" supera un umbral, hay un cuello de botella.
- **Balance de turnos:** Comparar estados por turno para identificar cuál es más eficiente.
- **Reportes de productividad:** Cuántos procesos se completaron hoy vs. la meta diaria.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v1/operacion/estados?fecha_desde=2026-04-09&estado=En Proceso"
```

**Respuesta:**
```json
{
  "data": [
    {
      "N_Codigo_Proceso": 12389,
      "Fecha_Proceso": "2026-04-09",
      "De_Estado_Proceso": "En Proceso",
      "De_Tipo_Operacion": "Compra",
      "De_Nombre_Centro": "PLANTA_NORTE"
    }
  ],
  "meta": {
    "total": 23,
    "query_time_ms": 98
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** El supervisor nota que hay 23 camiones "En Proceso" a las 10:00 AM — inusualmente alto.

**Acción:** Consultar este endpoint y cruzar con `/logistica/flota` para ver qué camiones están retenidos.

**Resultado:** Se detecta que la báscula 2 está fuera de servicio. Se desvía tráfico a báscula 1 y se reduce el backlog en 2 horas.

---

## 5. `/v1/auditoria/pesos` — Análisis Financiero y de Inventario

### 🎯 Propósito de Negocio

Auditar pesos con filtros avanzados: rango de peso neto, flag de radiactivo, estado. Critical para control financiero.

### 💡 Oportunidad de Negocio

- **Detección de fraude:** Pesos netos atípicos (ej: >50 toneladas en camiones que normalmente llevan 30) pueden indicar manipulación.
- **Control de material radiactivo:** Filtrar por `radioactivo=true` para trazabilidad regulatoria.
- **Reconciliación de inventario:** Cruzar pesos de entrada con pesos de salida para detectar mermas no declaradas.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v1/auditoria/pesos?peso_neto_min=25000&peso_neto_max=35000&limit=100"
```

**Respuesta:**
```json
{
  "data": [
    {
      "N_Codigo_Proceso": 12345,
      "Fecha_Proceso": "2026-04-01",
      "Q_Peso_Neto": 30000,
      "De_Estado_Proceso": "Finalizado",
      "Flg_Radioactivo": false,
      "De_Nombre_Transportista": "Transportes Rápidos Ltda."
    }
  ],
  "meta": {
    "total": 847,
    "limit": 100,
    "query_time_ms": 156
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** Finanzas sospecha que hay camiones declarando pesos netos inconsistentes con el tipo de vehículo.

**Acción:** Filtrar pesos netos >40,000 kg y cruzar con categoría de camión. Si un camión "Camión Rígido" (capacidad típica 25T) registra 45T, hay alerta.

**Resultado:** Se identifican 3 casos de posible sobrecarga o error de registro. Se investiga y se ajusta el proceso de pesaje.

---

## 6. `/v1/transportistas` — Gestión de Terceros y Choferes

### 🎯 Propósito de Negocio

Listar y analizar transportistas y choferes: volúmenes movidos, frecuencia, clasificación.

### 💡 Oportunidad de Negocio

- **Ranking de transportistas:** Identificar cuáles mueven más volumen para negociar contratos preferenciales.
- **Control de choferes:** Verificar que los choferes registrados sean los que realmente están operando.
- **Evaluación de desempeño:** Cruzar transportista con tiempos de espera (desde `/operacion/estados`) para medir eficiencia.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v1/transportistas?fecha_desde=2026-04-01&transportista=TRAN001"
```

**Respuesta:**
```json
{
  "data": [
    {
      "N_Codigo_Proceso": 12345,
      "Fecha_Proceso": "2026-04-01",
      "De_Codigo_Transportista": "TRAN001",
      "De_Nombre_Transportista": "Transportes Rápidos Ltda.",
      "De_Clasificacion_Transportista": "Preferencial",
      "De_Nombre_Chofer": "Juan Pérez González",
      "De_Rut_Chofer": "12.345.678-9"
    }
  ],
  "meta": {
    "total": 156,
    "limit": 100,
    "query_time_ms": 142
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** Compras quiere renovar contratos con transportistas. Necesita datos de volumen y confiabilidad.

**Acción:** Listar todos los transportistas del último trimestre, contar viajes y sumar pesos netos.

**Resultado:** Se identifica que 3 transportistas concentran el 70% del volumen. Se negocian tarifas preferenciales por volumen comprometido, ahorrando 8% en fletes.

---

## 7. `/v1/resumen` — KPIs y Agregaciones para Dashboards

### 🎯 Propósito de Negocio

Obtener métricas consolidadas en una sola llamada: total de pesajes, peso neto total, patentes únicas, transportistas activos.

### 💡 Oportunidad de Negocio

- **Dashboards ejecutivos:** Alimentar tableros de control con KPIs en tiempo real.
- **Reportes automáticos:** Programar llamadas diarias para generar reportes de gestión.
- **Alertas de volumen:** Si `total_pesajes` cae por debajo de un umbral, hay un problema operativo.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v1/resumen?fecha_desde=2026-04-01&fecha_hasta=2026-04-09"
```

**Respuesta:**
```json
{
  "data": {
    "total_pesajes": 1547,
    "peso_neto_total": 46410000,
    "peso_neto_promedio": 30000,
    "patentes_unicas": 234,
    "transportistas_activos": 28,
    "centros_activos": 3
  },
  "meta": {
    "query_time_ms": 89
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** El gerente general quiere un resumen semanal en su dashboard.

**Acción:** Llamar a este endpoint cada lunes a las 8:00 AM con el rango de la semana anterior.

**Resultado:** Dashboard actualizado automáticamente con:
- 1,547 pesajes realizados
- 46,410 toneladas netas procesadas
- 234 camiones únicos
- 28 transportistas activos

---

# 🏭 V2 — Movimientos Internos (Tickets de Chatarra)

> **Filosofía:** Gestión comercial integral. Ideal para análisis de rentabilidad, eficiencia operativa, evaluación de proveedores y proyecciones financieras.

## Endpoints Disponibles

---

## 1. `/v2/tickets/{ticket}` — Ficha Completa de Ticket (102 Columnas)

### 🎯 Propósito de Negocio

Obtener **toda la información comercial y operativa de un ticket de chatarra**: desde datos del proveedor hasta valorización en CLP/USD, tiempos de ciclo, y trazabilidad completa.

### 💡 Oportunidad de Negocio

- **Auditoría comercial completa:** Cuando hay discrepancias de valorización, este endpoint entrega precio, volumen, fletes, y ajustes en una sola llamada.
- **Perfilamiento de proveedores:** Ver región, zona, clasificación, segmento, y tipo de proveedor para segmentar estrategias de compra.
- **Análisis de rentabilidad por ticket:** Cruzar `valor_total` con `cantidad_material` para obtener precio por kg real pagado.
- **Trazabilidad de órdenes de compra:** Vincular ticket con OC y posición para control de contratos.

### 📊 Ejemplo de Uso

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
    "clasificacion_prov": "Premium",
    "segmento_prov": "Industrial",
    "transportista": "Transportes Rápidos",
    "patente": "ABCD12",
    "material": "Chatarra Pesada",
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
    "centro": "PLANTA_NORTE",
    "comprador": "Pedro Gómez",
    "turno": "Mañana",
    "timestamps": {
      "abierto": "2026-04-01T06:00:00",
      "llegada": "2026-04-01T07:00:00",
      "procesado": "2026-04-01T09:15:00"
    },
    "tiempos": {
      "ciclo_total_min": 195,
      "llegada_min": 60,
      "clasificacion_min": 60
    }
  },
  "meta": {
    "query_time_ms": 145,
    "columns_returned": 102
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** El proveedor "Metales del Sur" reclama que el precio pagado no coincide con el precio de lista.

**Acción:** Consultar el ticket y verificar:
- `pex_precio_clp`: 850 CLP/kg
- `cantidad_material`: 31,500 kg
- `valor_total`: 26,775,000 CLP
- `monto_flete_a_pagar`: 450,000 CLP (¿está incluido o es separado?)

**Resultado:** Se confirma que el precio es correcto. El proveedor no había considerado el descuento por impurezas (500.50 kg). Se explica con datos y se cierra la disputa.

---

## 2. `/v2/tickets` — Listado de Tickets con Filtros Extendidos

### 🎯 Propósito de Negocio

Listar múltiples tickets con filtros comerciales avanzados: proveedor, material, orden de compra, comprador, turno, estado de ticket y estado de chatarra.

### 💡 Oportunidad de Negocio

- **Segmentación por proveedor:** Extraer todos los tickets de un proveedor específico para análisis de volumen y valor.
- **Seguimiento de órdenes de compra:** Filtrar por `orden_compra` para ver el estado de ejecución de una OC.
- **Análisis por material:** Separar tickets por tipo de chatarra para entender mix de compras.
- **Evaluación de compradores:** Filtrar por `comprador` para comparar desempeño entre equipos de compra.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v2/tickets?fecha_desde=2026-04-01&cod_proveedor=PRV-001&limit=50"
```

**Respuesta:**
```json
{
  "data": [
    {
      "ticket": "000000443476",
      "fecha": "2026-04-01",
      "proveedor": "Metales del Sur S.A.",
      "cod_proveedor": "PRV-001",
      "material": "Chatarra Pesada",
      "cantidad_material": "31500.00",
      "valor_total": "26775000.00",
      "estado_ticket": "Procesado"
    }
  ],
  "meta": {
    "total": 45,
    "limit": 50,
    "query_time_ms": 167
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** El gerente de compras quiere evaluar el desempeño del proveedor "Metales del Sur" (PRV-001) en el último mes.

**Acción:** Listar todos los tickets del proveedor, sumar `cantidad_material` y `valor_total`, calcular precio promedio pagado.

**Resultado:** 
- 45 tickets en el mes
- 1,417,500 kg totales
- 1,204,875,000 CLP pagados
- Precio promedio: 850 CLP/kg

Se usa esta data para negociar el contrato del próximo trimestre.

---

## 3. `/v2/comercial/resumen` — Dashboard Ejecutivo con KPIs Financieros

### 🎯 Propósito de Negocio

Obtener **KPIs consolidados de negocio** en una sola llamada: volúmenes totales, valorización en CLP/USD, fletes, tiempos de ciclo, y conteo de proveedores/transportistas activos.

### 💡 Oportunidad de Negocio

- **Reportes ejecutivos instantáneos:** Alimentar dashboards de gerencia con datos en tiempo real.
- **Seguimiento de metas:** Comparar `valor_total_clp` vs. presupuesto mensual.
- **Alertas de desviación:** Si `promedio_tiempo_ciclo_min` sube abruptamente, hay un problema operativo impactando el negocio.
- **Análisis de mix financiero:** Ver `valor_total_usd` para exposición cambiaria.

### 📊 Ejemplo de Uso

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
    "query_time_ms": 95,
    "ttl_seconds": 60
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** El CFO necesita un resumen semanal para el comité de inversiones.

**Acción:** Llamar a este endpoint cada lunes con el rango de la semana anterior.

**Resultado:** Reporte ejecutivo automático:
- **Volumen:** 450,000 toneladas de material procesadas
- **Valor:** 85,000 MM CLP (95 MM USD)
- **Fletes:** 4,200 MM CLP (4.9% del valor total)
- **Eficiencia:** 94.5% de cumplimiento de meta TPV
- **Base de proveedores:** 342 activos

Se usa para proyectar flujo de caja del próximo mes.

---

## 4. `/v2/comercial/tiempos-ciclo` — Análisis de SLA y Eficiencia Operativa

### 🎯 Propósito de Negocio

Analizar **tiempos de ciclo de tickets**: desde apertura hasta procesado, con desglose por etapa (llegada, pesaje, clasificación).

### 💡 Oportunidad de Negocio

- **Identificación de cuellos de botella:** Si `tiempo_clasificacion_min` es consistentemente alto, hay que invertir en más personal o equipos.
- **SLA con proveedores:** Establecer acuerdos de nivel de servicio basados en `tiempo_ciclo_total_min` promedio.
- **Optimización de turnos:** Comparar tiempos por turno para identificar cuál es más eficiente.
- **Penalizaciones contractuales:** Si un transportista excede sistemáticamente el tiempo esperado, aplicar penalizaciones.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v2/comercial/tiempos-ciclo?fecha_desde=2026-04-01&clasificacion_tiempo=Lento&limit=50"
```

**Respuesta:**
```json
{
  "data": [
    {
      "ticket": "TKT-2026-001",
      "fecha": "2026-04-01",
      "estado_ticket": "Procesado",
      "tiempo_ciclo_total_min": 360,
      "tiempo_llegada_min": 120,
      "tiempo_pesaje_min": 45,
      "tiempo_clasificacion_min": 150,
      "clasificacion_tiempo_ciclo": "Lento",
      "centro": "PLANTA_NORTE",
      "patente": "ABCD12",
      "proveedor": "Metales del Sur S.A."
    }
  ],
  "meta": {
    "total": 234,
    "promedios": {
      "tiempo_ciclo_promedio": 180,
      "tiempo_p95": 360,
      "tiempo_p99": 480
    }
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** Operaciones reporta que los tiempos de ciclo han aumentado 20% en el último mes.

**Acción:** Filtrar tickets con `clasificacion_tiempo=Lento` y analizar en qué etapa está el retraso.

**Resultado:** Se descubre que `tiempo_clasificacion_min` subió de 60 a 150 minutos promedio. La causa: falta de personal en turno tarde. Se contrata personal adicional y se reduce el tiempo a 75 minutos.

---

## 5. `/v2/proveedores/analisis` — Rendimiento por Proveedor/Zona/Región

### 🎯 Propósito de Negocio

**Este es el endpoint más poderoso para estrategia de compras.** Analizar proveedores por volumen, valor, eficiencia, ubicación geográfica, y clasificación.

### 💡 Oportunidad de Negocio

- **Análisis de rentabilidad por proveedor:** Cruzar `valor_total_clp` con `cantidad_material_kg` para obtener precio por kg. Comparar entre proveedores para identificar quién ofrece mejores rangos de rentabilidad.
- **Segmentación geográfica:** Filtrar por `region` o `zona` para entender concentración de proveedores y riesgos de abastecimiento.
- **Evaluación de eficiencia:** Usar `eficiencia_pct` y `promedio_tiempo_entrega_min` para rankear proveedores.
- **Estrategia de diversificación:** Si el 80% del volumen viene de una sola región, hay riesgo de concentración.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v2/proveedores/analisis?region=Metropolitana&fecha_desde=2026-04-01&fecha_hasta=2026-04-09&limit=20"
```

**Respuesta:**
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
      "eficiencia_pct": 96.2,
      "precio_promedio_clp_kg": 188.0
    },
    {
      "cod_proveedor": "PRV-002",
      "proveedor": "Reciclajes del Norte",
      "region": "Antofagasta",
      "zona": "Norte",
      "clasificacion_prov": "Estándar",
      "tickets_mes": 32,
      "cantidad_material_kg": 980000,
      "valor_total_clp": 176400000,
      "promedio_tiempo_entrega_min": 195,
      "eficiencia_pct": 91.5,
      "precio_promedio_clp_kg": 180.0
    }
  ],
  "meta": {
    "total": 34,
    "limit": 20,
    "query_time_ms": 178
  }
}
```

### 🧠 Caso de Uso Real — **Oportunidad Gigante de Rentabilidad**

**Situación:** Compras quiere identificar qué proveedores ofrecen mejores rangos de rentabilidad.

**Acción:** 
1. Llamar a `/v2/proveedores/analisis` con filtro de fecha (último trimestre)
2. Calcular `precio_promedio_clp_kg = valor_total_clp / cantidad_material_kg` para cada proveedor
3. Ordenar de menor a mayor precio
4. Cruzar con `clasificacion_prov` y `eficiencia_pct`

**Resultado:**
| Proveedor | Precio/kg CLP | Eficiencia | Clasificación |
|-----------|---------------|------------|---------------|
| Reciclajes del Norte | 180 | 91.5% | Estándar |
| Metales del Sur | 188 | 96.2% | Premium |
| Chatarras Central | 195 | 88.0% | Estándar |

**Decisión de negocio:** 
- "Reciclajes del Norte" ofrece el precio más bajo (180 CLP/kg) pero tiene eficiencia menor.
- "Metales del Sur" es 4.4% más caro pero 5% más eficiente.
- **Acción:** Negociar con "Reciclajes del Norte" para mejorar eficiencia a cambio de volumen comprometido. Si lo logran, migrar 30% del volumen de "Metales del Sur" para ahorrar 2.4 MM CLP/mes.

---

## 6. `/v2/proveedores/ranking` — Top N Proveedores por Valor/Volumen/Eficiencia

### 🎯 Propósito de Negocio

Obtener un **ranking de proveedores** ordenado por métricas clave: valor total, volumen, eficiencia, o combinación de factores.

### 💡 Oportunidad de Negocio

- **Identificación de proveedores estratégicos:** Quiénes son el top 10 que concentran el 80% del valor.
- **Alertas de concentración:** Si el top 3 proveedores representa >60% del volumen, hay riesgo de abastecimiento.
- **Premiación y reconocimiento:** Usar el ranking para programas de "Proveedor del Mes".
- **Negociación de contratos:** El top 10 tiene poder de negociación — ofrecer condiciones preferenciales por volumen comprometido.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v2/proveedores/ranking?fecha_desde=2026-04-01&orden=valor_total&limit=10"
```

**Respuesta:**
```json
{
  "data": [
    {
      "rank": 1,
      "cod_proveedor": "PRV-001",
      "proveedor": "Metales del Sur S.A.",
      "valor_total_clp": 235000000,
      "cantidad_material_kg": 1250000,
      "tickets_mes": 45,
      "eficiencia_pct": 96.2
    },
    {
      "rank": 2,
      "cod_proveedor": "PRV-015",
      "proveedor": "Chatarras Central",
      "valor_total_clp": 195000000,
      "cantidad_material_kg": 1000000,
      "tickets_mes": 38,
      "eficiencia_pct": 88.0
    }
  ],
  "meta": {
    "total": 342,
    "limit": 10,
    "criterio": "valor_total"
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** La gerencia quiere identificar proveedores para un programa piloto de pago anticipado con descuento.

**Acción:** Obtener ranking por `valor_total`, seleccionar top 5, y ofrecer 2% de descuento por pago en 7 días.

**Resultado:** 
- Top 5 proveedores concentran 45% del valor total mensual.
- Si aceptan el descuento, el ahorro financiero es de 85 MM CLP/año.
- 3 de 5 aceptan. Ahorro real: 51 MM CLP/año.

---

## 7. `/v2/materiales/valorizacion` — Precios y Volúmenes por Material

### 🎯 Propósito de Negocio

Analizar **precios, volúmenes y tendencias por tipo de material**. Ideal para entender mix de compras y evolución de precios.

### 💡 Oportunidad de Negocio

- **Estrategia de precios:** Ver `PEX_Precio_CLP` y `PEX_Precio_USD` por material para identificar tendencias.
- **Optimización de mix:** Si un material tiene precio/kg muy alto pero bajo volumen, hay oportunidad de aumentar compras.
- **Cobertura cambiaria:** Comparar precios en CLP vs USD para decidir estrategia de compra según tipo de cambio.
- **Alertas de desviación:** Si el precio de un material sube >10% vs. promedio histórico, investigar causa.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v2/materiales/valorizacion?fecha_desde=2026-04-01&grupo_compra=FERROSOS"
```

**Respuesta:**
```json
{
  "data": [
    {
      "material": "Chatarra Pesada",
      "cod_material": "CPES",
      "tipo_chatarra": "Ferrosa",
      "grupo_compra": "FERROSOS",
      "cantidad_material_kg": 2500000,
      "pex_precio_clp": "850.00",
      "pex_precio_usd": "0.95",
      "valor_total_clp": 2125000000,
      "tickets_asociados": 156
    },
    {
      "material": "Chatarra Liviana",
      "cod_material": "CLIV",
      "tipo_chatarra": "Ferrosa",
      "grupo_compra": "FERROSOS",
      "cantidad_material_kg": 1800000,
      "pex_precio_clp": "620.00",
      "pex_precio_usd": "0.69",
      "valor_total_clp": 1116000000,
      "tickets_asociados": 124
    }
  ],
  "meta": {
    "total": 8,
    "query_time_ms": 145
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** El equipo de trading quiere identificar oportunidades de arbitraje entre materiales.

**Acción:** Listar todos los materiales ferrosos, calcular precio/kg, y comparar con precios de mercado internacional.

**Resultado:** 
- "Chatarra Liviana" está 15% por debajo del precio internacional.
- **Acción:** Aumentar compras de este material en 20% para acumular inventario y vender cuando el precio se normalice.
- **Ganancia proyectada:** 45 MM CLP en 3 meses.

---

## 8. `/v2/ordenes-compra/seguimiento` — Tracking de Órdenes de Compra

### 🎯 Propósito de Negocio

Seguir el **estado de ejecución de órdenes de compra**: qué posición de la OC está completada, qué proveedor, qué material, qué volumen.

### 💡 Oportunidad de Negocio

- **Control de contratos:** Verificar que las OC se estén ejecutando según lo planificado.
- **Alertas de retraso:** Si una OC tiene posiciones abiertas por más de X días, hay un problema de abastecimiento.
- **Conciliación de facturas:** Cruzar OC ejecutada con facturas recibidas para validar pagos.
- **Planificación de flujo de caja:** Saber qué OC están por cerrarse para proyectar desembolsos.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v2/ordenes-compra/seguimiento?orden_compra=12345"
```

**Respuesta:**
```json
{
  "data": [
    {
      "orden_compra": 12345,
      "posicion_orden_compra": 1,
      "cod_contrato_proveedores": 789,
      "proveedor": "Metales del Sur S.A.",
      "material": "Chatarra Pesada",
      "cantidad_comprometida_kg": 100000,
      "cantidad_ejecutada_kg": 31500,
      "porcentaje_ejecucion": 31.5,
      "valor_comprometido_clp": 85000000,
      "valor_ejecutado_clp": 26775000,
      "estado": "En Ejecución"
    }
  ],
  "meta": {
    "total": 3,
    "query_time_ms": 134
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** Compras necesita saber el estado de ejecución de la OC 12345 para reportar a finanzas.

**Acción:** Consultar este endpoint y consolidar por posición.

**Resultado:**
- Posición 1: 31.5% ejecutada (31,500/100,000 kg)
- Posición 2: 78% ejecutada
- Posición 3: 0% (aún no inicia)

Se usa para proyectar que la OC se completará en 3 semanas según ritmo actual.

---

## 9. `/v2/fletes/analisis` — Gestión de Fletes

### 🎯 Propósito de Negocio

Analizar **costos de transporte**: fletes calculados, fletes a pagar, ajustes, planes FOB/CIF.

### 💡 Oportunidad de Negocio

- **Control de costos logísticos:** Los fletes representan ~5% del valor total. Pequeñas optimizaciones generan grandes ahorros.
- **Detección de anomalías:** Si `monto_ajuste_flete` es consistentemente positivo, hay un problema en la fórmula de cálculo.
- **Negociación con transportistas:** Usar datos históricos de `monto_flete_a_pagar` para negociar tarifas.
- **Optimización de rutas:** Cruzar flete con distancia (región del proveedor) para identificar rutas ineficientes.

### 📊 Ejemplo de Uso

```bash
curl "http://localhost:8000/v2/fletes/analisis?fecha_desde=2026-04-01&transportista=TRAN001"
```

**Respuesta:**
```json
{
  "data": [
    {
      "ticket": "000000443476",
      "transportista": "Transportes Rápidos",
      "monto_flete_calcula": "450000.00",
      "monto_flete_a_pagar": "450000.00",
      "monto_ajuste_flete": "0.00",
      "monto_plan_flete_fob": "420000.00",
      "valor_flete_fob": "420000.00",
      "valor_flete_cif": "450000.00",
      "diferencia_flete": "30000.00",
      "porcentaje_sobre_plan": "7.1%"
    }
  ],
  "meta": {
    "total": 45,
    "flete_total_periodo": "20250000.00",
    "ajuste_total_periodo": "1350000.00",
    "query_time_ms": 156
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** Finanzas nota que los ajustes de flete están consumiendo 1.35 MM CLP/mes.

**Acción:** Analizar este endpoint para identificar patrones: ¿qué transportistas tienen más ajustes? ¿qué rutas?

**Resultado:** 
- 80% de los ajustes vienen de la ruta "Norte-Central".
- La fórmula de cálculo no considera peajes nuevos implementados hace 2 meses.
- **Acción:** Renegociar contrato con transportista de esa ruta para incluir peajes en tarifa base.
- **Ahorro:** 1.08 MM CLP/mes (13 MM CLP/año).

---

## 10. `/v2/tickets/{ticket}/timeline` — Línea de Tiempo de Estados

### 🎯 Propósito de Negocio

Ver la **línea de tiempo completa de un ticket**: los 12 timestamps desde apertura hasta liberación del proceso.

### 💡 Oportunidad de Negocio

- **Auditoría de SLA:** Verificar si se cumplieron los tiempos承诺 con el proveedor.
- **Investigación de reclamos:** Cuando un proveedor reclama demora, este endpoint entrega la evidencia timestamp por timestamp.
- **Optimización de procesos:** Identificar en qué etapa se pierden más horas.

### 📊 Ejemplo de Uso

```bash
curl http://localhost:8000/v2/tickets/000000443476/timeline
```

**Respuesta:**
```json
{
  "data": {
    "ticket": "000000443476",
    "timeline": [
      { "estado": "Abierto", "timestamp": "2026-04-01T06:00:00", "duracion_hasta_siguiente": "60 min" },
      { "estado": "En Tránsito", "timestamp": "2026-04-01T07:00:00", "duracion_hasta_siguiente": "15 min" },
      { "estado": "Llegada", "timestamp": "2026-04-01T07:15:00", "duracion_hasta_siguiente": "15 min" },
      { "estado": "Pesaje Inicial", "timestamp": "2026-04-01T07:30:00", "duracion_hasta_siguiente": "60 min" },
      { "estado": "Clasificación Inicio", "timestamp": "2026-04-01T08:30:00", "duracion_hasta_siguiente": "30 min" },
      { "estado": "Clasificación Fin", "timestamp": "2026-04-01T09:00:00", "duracion_hasta_siguiente": "15 min" },
      { "estado": "Pesaje Final", "timestamp": "2026-04-01T09:15:00", "duracion_hasta_siguiente": "0 min" },
      { "estado": "Procesado", "timestamp": "2026-04-01T09:15:00" }
    ],
    "tiempo_total_min": 195
  },
  "meta": {
    "query_time_ms": 112
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** Un proveedor reclama que su camión estuvo retenido 4 horas en planta.

**Acción:** Consultar el timeline y verificar timestamps.

**Resultado:** 
- El camión llegó a las 07:15 y salió procesado a las 09:15.
- Tiempo real: 2 horas, no 4.
- La demora mayor fue en clasificación (60 min), que es esperable para ese material.
- **Acción:** Enviar timeline al proveedor como evidencia. Reclame cerrado.

---

## 11. `/v2/tickets/{ticket}/tiempos` — Métricas de Ciclo Detalladas

### 🎯 Propósito de Negocio

Obtener **métricas detalladas de tiempos** de un ticket: duración de cada etapa, comparación con benchmarks.

### 💡 Oportunidad de Negocio

- **Benchmarking interno:** Comparar tiempos de un ticket vs. promedio del material o proveedor.
- **Identificación de outliers:** Tickets con tiempos >P95 merecen investigación.
- **Mejora continua:** Usar datos de tiempos para establecer metas de reducción de ciclo.

### 📊 Ejemplo de Uso

```bash
curl http://localhost:8000/v2/tickets/000000443476/tiempos
```

**Respuesta:**
```json
{
  "data": {
    "ticket": "000000443476",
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
  },
  "meta": {
    "query_time_ms": 98
  }
}
```

### 🧠 Caso de Uso Real

**Situación:** Operaciones quiere identificar tickets "rápidos" para replicar las mejores prácticas.

**Acción:** Filtrar tickets con `clasificacion_tiempo_ciclo=Rápido` y analizar sus tiempos.

**Resultado:** 
- Los tickets rápidos tienen `clasificacion_duracion_min` < 45 minutos.
- **Acción:** Investigar qué hace diferente el turno mañana (que tiene clasificación más rápida) y estandarizar el proceso.
- **Impacto:** Reducir tiempo promedio de clasificación de 60 a 50 minutos ahorra 1,200 horas/año.

---

# 📈 Resumen de Oportunidades de Negocio por API

## V1 — Movimientos Externos

| Endpoint | Oportunidad Principal | Impacto Potencial |
|----------|----------------------|-------------------|
| `/v1/tickets/{id}` | Auditoría forense de pesos | Resolver disputas en minutos |
| `/v1/tickets` | Reportes de volumen de compras | Visibilidad en tiempo real |
| `/v1/logistica/flota` | Optimización de capacidad de planta | Reducir tiempos de espera 40% |
| `/v1/operacion/estados` | Alertas tempranas de cuellos de botella | Evitar paradas operativas |
| `/v1/auditoria/pesos` | Detección de fraude | Ahorro por casos detectados |
| `/v1/transportistas` | Negociación por volumen | 8% de ahorro en fletes |
| `/v1/resumen` | Dashboards ejecutivos | Automatización de reportes |

## V2 — Movimientos Internos

| Endpoint | Oportunidad Principal | Impacto Potencial |
|----------|----------------------|-------------------|
| `/v2/tickets/{id}` | Auditoría comercial completa | Cierre rápido de disputas |
| `/v2/tickets` | Segmentación por proveedor/material | Estrategia de compras data-driven |
| `/v2/comercial/resumen` | KPIs financieros en tiempo real | Decisiones ejecutivas informadas |
| `/v2/comercial/tiempos-ciclo` | Optimización de SLA | Reducción de 20% en tiempos |
| `/v2/proveedores/analisis` | **Análisis de rentabilidad por proveedor** | **2.4 MM CLP/mes de ahorro** |
| `/v2/proveedores/ranking` | Identificación de proveedores estratégicos | 51 MM CLP/año en descuentos |
| `/v2/materiales/valorizacion` | Arbitraje de precios | 45 MM CLP en 3 meses |
| `/v2/ordenes-compra/seguimiento` | Control de ejecución de contratos | Mejora en proyección de caja |
| `/v2/fletes/analisis` | Optimización de costos logísticos | 13 MM CLP/año de ahorro |
| `/v2/tickets/{id}/timeline` | Auditoría de SLA | Evidencia objetiva de reclamos |
| `/v2/tickets/{id}/tiempos` | Benchmarking de eficiencia | 1,200 horas/año ahorradas |

---

# 🎯 Conclusión

Esta API no es solo una herramienta técnica — es una **plataforma de inteligencia de negocio** que permite:

1. **Transformar datos operativos en decisiones comerciales**
2. **Identificar oportunidades de ahorro y rentabilidad**
3. **Establecer relaciones basadas en datos con proveedores y transportistas**
4. **Automatizar reportes y dashboards ejecutivos**
5. **Detectar anomalías y fraudes antes de que escalen**

**El valor real no está en los datos — está en las preguntas que puedes responder con ellos.**

---

*Documento generado para RH-Engine API — AZA*  
*Última actualización: 2026-04-09*
