"""
Tipos de datos reales del DataLake - Vista Pesaje Camión

Este archivo documenta los tipos de datos REALES según data_types.txt
para usar como referencia en el código.

⚠️ IMPORTANTE: La mayoría de los campos son STRING en el parquet, 
incluso los que parecen numéricos.
"""

# ============== TIPOS DE DATOS - VISTA PESAJE CAMIÓN ==============

# STRINGS (la mayoría de columnas)
STRING_COLUMNS = [
    # Identificadores
    "N_Codigo_Proceso",           # string ← ¡IMPORTANTE! No es entero
    "N_Codigo_Documento",         # string
    "N_Codigo_Tarjeta",           # string
    "N_Lote",                     # string
    "N_Ult_Tag",                  # decimal/float
    "Id_Ticket",                  # string ← ¡IMPORTANTE! No es entero
    
    # Fechas y Horas (todas son strings)
    "Fecha_Proceso",              # string (formato YYYY-MM-DD)
    "Hora_Proceso",               # string (formato HH:MM:SS)
    "Fecha_Peso_Bruto",           # string
    "Hora_Peso_Bruto",            # string
    "Fecha_Peso_Tara",            # string
    "Hora_Peso_Tara",             # string
    "FECHA_CARGA",                # string
    
    # Pesos (¡SON STRINGS! No floats)
    "Q_Peso_Bruto",               # string ← ¡Importante para filtros!
    "Q_Peso_Tara",                # string
    "Q_Peso_Neto",                # string
    "De_Unidad_Peso_Bruto",       # string
    "De_Unidad_Peso_Tara",        # string
    "De_Balanza_Peso_Bruto",      # string
    "De_Balanza_Peso_Tara",       # string
    "N_Codigo_Balanza_Peso_Bruto",# string
    "N_Codigo_Balanza_Peso_Tara", # string
    
    # Vehículo y Categoría
    "De_Codigo_Categoria_Camion", # string
    "De_Categoria_Camion",        # string
    "De_Patente",                 # string
    
    # Operación
    "De_Estado_Proceso",          # string
    "De_Estado_E_Proceso",        # string
    "De_Estado_Tarjeta",          # string
    "De_Tipo_Operacion",          # string
    "De_Estado_Tipo_Operacion",   # string
    "De_Tipo_Origen_Proceso",     # string
    "De_Codigo_Tipo_Origen_Proceso", # string
    "De_Tipo_Origen_Peso_Bruto",  # string
    "De_Codigo_Tipo_Origen_Peso_Bruto", # string
    "De_Tipo_Origen_Peso_Tara",   # string
    "De_Codigo_Tipo_Origen_Peso_Tara", # string
    "De_Procedencia_Proceso",     # string
    "N_Codigo_Estado_Proceso",    # string
    "N_Codigo_Tipo_Operacion",    # string
    "De_Tb_Bt",                   # string
    
    # Transportista
    "De_Codigo_Transportista",    # string
    "De_Nombre_Transportista",    # string
    "De_Ciudad_Transportista",    # string
    "De_Clasificacion_Transportista", # string
    
    # Chofer
    "De_Codigo_Chofer",           # string
    "De_Nombre_Chofer",           # string
    "De_Apellido_Chofer",         # string
    "De_Rut_Chofer",              # string
    "De_Codigo_Tipo_Documento",   # string
    "De_Tipo_Documento",          # string
    
    # Centro / Sociedad
    "De_Codigo_Centro",           # string
    "De_Nombre_Centro",           # string
    "De_Codigo_Sociedad",         # string
    "De_Nombre_Sociedad",         # string
]

# ENTEROS (solo 2 campos)
INTEGER_COLUMNS = [
    "Flg_Radioactivo",            # int32
    "Flg_Es_Compra_Metalica",     # int32
]

# ============== IMPLICACIONES PARA EL CÓDIGO ==============

"""
1. Búsqueda de Tickets:
   - N_Codigo_Proceso es string → buscar como string exacto
   - Ejemplo: "000000000000000007" no es igual a "7"

2. Filtros de Fechas:
   - Fecha_Proceso es string → comparar como string funciona (YYYY-MM-DD)
   - Los operadores >= y <= funcionan correctamente con formato ISO

3. Filtros de Pesos:
   - Q_Peso_Neto es string → DuckDB hace CAST implícito
   - Para filtros numéricos, usar: Q_Peso_Neto >= '25000'
   - O usar TRY_CAST para conversión explícita

4. Filtro Global (Id_Ticket):
   - Id_Ticket es string → no se puede comparar directamente con > 0
   - Usar: Id_Ticket IS NOT NULL AND Id_Ticket != '' AND TRY_CAST(Id_Ticket AS BIGINT) > 0

5. Patentes:
   - De_Patente es string → soporta ILIKE para búsquedas parciales
   - Ejemplo: De_Patente ILIKE '%ABC%' contiene ABC
"""

# ============== EJEMPLOS DE QUERIES CORRECTAS ==============

"""
✅ CORRECTO - Búsqueda de ticket por código:
    WHERE N_Codigo_Proceso = '000000000000000007'

❌ INCORRECTO - Intenta convertir a entero:
    WHERE TRY_CAST(N_Codigo_Proceso AS BIGINT) = 7

✅ CORRECTO - Filtro de fecha:
    WHERE Fecha_Proceso >= '2026-03-28' AND Fecha_Proceso <= '2026-04-09'

✅ CORRECTO - Filtro de peso neto (DuckDB hace CAST implícito):
    WHERE Q_Peso_Neto >= 25000 AND Q_Peso_Neto <= 35000

✅ CORRECTO - Filtro global de Id_Ticket:
    WHERE Id_Ticket IS NOT NULL 
      AND Id_Ticket != '' 
      AND TRY_CAST(Id_Ticket AS BIGINT) > 0

✅ CORRECTO - Búsqueda de patente parcial:
    WHERE De_Patente ILIKE '%ABC%'
"""
