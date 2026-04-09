## Apéndice B: Columnas Disponibles (102)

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
