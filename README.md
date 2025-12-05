# Pipeline ELT - Capital Bikeshare Dataset

Pipeline ELT construido con Apache Airflow y DuckDB para analizar patrones de uso de bicicletas compartidas en Washington D.C. (2011-2012).

## Fase 1: Justificación del Dataset y Enfoque ELT

### Problema del Mundo Real

Los sistemas de bicicletas compartidas son una solución de movilidad urbana sostenible que enfrenta desafíos de optimización operativa. Capital Bikeshare en Washington D.C. necesita:

- **Optimizar la distribución de bicicletas** según patrones de demanda horarios y estacionales
- **Reducir costos operativos** mediante mantenimiento predictivo en períodos de baja demanda
- **Mejorar la experiencia del usuario** garantizando disponibilidad en horas pico
- **Promover políticas de movilidad verde** con datos que justifiquen inversiones en infraestructura ciclista

### Beneficiarios del Análisis

1. **Autoridades de Transporte Urbano**: Planificación de recursos basada en patrones de uso reales
2. **Ciudadanos**: Acceso confiable a transporte limpio y asequible
3. **Municipios**: Reducción de huella de carbono mediante políticas basadas en datos
4. **Naturaleza**: Disminución de emisiones de CO₂ por menor uso de vehículos motorizados
5. **Salud Pública**: Promoción del ejercicio y reducción de contaminación acústica/atmosférica

### ¿Por Qué ELT es Apropiado?

Este dataset justifica un enfoque **ELT (Extract-Load-Transform)** por las siguientes razones:

#### 1. El Dataset Crece con el Tiempo
- Datos horarios que se actualizan continuamente (17,379+ registros)
- Nuevas estaciones y rutas se agregan conforme la red se expande
- Cargar datos crudos primero permite análisis históricos sin re-procesar

#### 2. Los Datos Crudos Deben Preservarse
- **Auditoría**: Reguladores pueden requerir datos originales sin modificar
- **Re-análisis**: Nuevas preguntas de negocio requieren volver a datos sin transformar
- **Calidad**: Detectar errores de sensor comparando raw vs transformed

#### 3. Las Transformaciones Pueden Evolucionar
- **Nuevas métricas**: Agregar cálculos de sostenibilidad (CO₂ ahorrado) sin re-extraer
- **Cambios en reglas de negocio**: Redefinir "hora pico" según patrones emergentes
- **Optimizaciones SQL**: Mejorar performance de agregaciones sin afectar raw layer

#### 4. Beneficios de ELT en este Contexto
- **Escalabilidad**: DuckDB ejecuta transformaciones SQL columnar muy rápido
- **Flexibilidad**: Científicos de datos pueden crear nuevas vistas sin pipeline engineering
- **Costo**: No hay ETL servers costosos, transformaciones ocurren in-database
- **Versionado**: Raw data es inmutable, analytics layer es reproducible

---

## Fase 2: Arquitectura del Pipeline ELT

### Estructura del Proyecto

```
ELT/
├── dags/
│   └── bike_sharing_elt.py           # DAG de Airflow (6 tareas)
├── data/
│   ├── raw/                          # Datos crudos originales (CSV)
│   │   ├── hour.csv                  # Dataset completo
│   │   └── day.csv                   # Agregación diaria (opcional)
│   ├── warehouse/                    # Base de datos DuckDB
│   │   └── bikeshare.duckdb          # Warehouse con todas las capas
│   └── analytics/                    # Exports finales (Parquet)
│       ├── analytics_bikeshare.parquet
│       ├── daily_summary.parquet
│       └── weekly_summary.parquet
├── sql/                              # Transformaciones SQL
│   ├── create_raw_table.sql          # DDL para tabla raw
│   ├── transform_clean.sql           # Limpieza y desnormalización
│   ├── transform_features.sql        # Feature engineering
│   └── transform_aggregations.sql    # Agregaciones diarias/semanales
├── README.md                         # Este archivo
└── requirements.txt                  # Dependencias Python
```

### Flujo del DAG (6 Tareas)

```
extract_data
     ↓
load_raw_to_duckdb  ← LOAD sin transformar
     ↓
transform_clean     ← SQL push-down
     ↓
transform_features  ← SQL push-down
     ↓
transform_aggregations ← SQL push-down
     ↓
export_to_parquet
```

### Diferencia Clave: ETL vs ELT

| Aspecto | ETL (anterior) | ELT (este proyecto) |
|---------|----------------|---------------------|
| **Orden** | Extract → Transform → Load | Extract → Load → Transform |
| **Raw Data** | ❌ No se preserva | ✅ Tabla `raw_data_bikeshare` intacta |
| **Transformaciones** | Python (Pandas) | SQL (DuckDB) |
| **Escalabilidad** | Limitada a memoria | Optimizada (columnar storage) |
| **Re-análisis** | Requiere re-extracción | Solo re-correr SQL |
| **Auditoría** | Difícil | Datos originales siempre disponibles |

---

## Tareas del Pipeline

### 1️⃣ Extract Data
- Lee `hour.csv` desde `/data/raw/`
- **NO hace transformaciones**
- Valida que el archivo existe y es legible
- Registra metadata (filas, columnas, rango de fechas)

### 2️⃣ Load Raw to DuckDB (L de ELT)
**CRÍTICO**: Esta es la diferencia fundamental con ETL
- Crea base de datos DuckDB si no existe
- Carga CSV **EXACTAMENTE como viene** a tabla `raw_data_bikeshare`
- **NO limpia, NO convierte tipos, NO agrega columnas**
- Los datos raw quedan INMUTABLES
- Usa SQL: `CREATE TABLE raw_data_bikeshare AS SELECT * FROM read_csv_auto('hour.csv')`

### 3️⃣ Transform - Clean (T de ELT)
**Transformación SQL dentro de DuckDB**
- Crea tabla `cleaned_bikeshare` desde `raw_data_bikeshare`
- Desnormalización de variables climáticas:
  - `temp_celsius = temp * 41`
  - `atemp_celsius = atemp * 50`
  - `humidity_pct = hum * 100`
  - `windspeed_kmh = windspeed * 67`
- Conversión de tipos de datos
- Eliminación de duplicados
- **raw_data_bikeshare NO se modifica**

### 4️⃣ Transform - Features (T de ELT)
**Feature engineering con SQL**
- Crea tabla `featured_bikeshare` desde `cleaned_bikeshare`
- Nuevas columnas:
  ```sql
  - is_peak_hour: CASE WHEN hr BETWEEN 7 AND 9 OR hr BETWEEN 17 AND 19 THEN 1 ELSE 0 END
  - is_weekend: CASE WHEN weekday IN (0, 6) THEN 1 ELSE 0 END
  - season_name: CASE season WHEN 1 THEN 'Spring' ... END
  - weather_desc: Descripción del clima
  - day_name, month_name
  ```

### 5️⃣ Transform - Aggregations (T de ELT)
**Agregaciones SQL push-down**
- Crea tabla `analytics_bikeshare` con agregaciones:
  - **Diaria**: Total rentas, usuarios casuales/registrados, promedios climáticos
  - **Semanal**: Totales y promedios por semana
- Usa `GROUP BY` y funciones de ventana
- Resultados quedan en DuckDB warehouse

### 6️⃣ Export to Parquet
- Exporta `analytics_bikeshare` a formato Parquet (compresión snappy)
- Opcional: Exportar también agregaciones diarias/semanales
- Parquet permite uso en herramientas BI externas
- **NO reemplaza el warehouse, es solo export**

---

## Cumplimiento de Requisitos

### Componentes Obligatorios

| Requisito | Implementación | Ubicación |
|-----------|----------------|-----------|
| **E - Extract** | ✅ Lectura de CSV con validación | Tarea 1: `extract_data` |
| **L - Load Raw** | ✅ Carga sin transformar a DuckDB | Tarea 2: `load_raw_to_duckdb` |
| | ✅ Tabla `raw_data_bikeshare` INTACTA | `/data/warehouse/bikeshare.duckdb` |
| **T - Transform** | ✅ SQL push-down (3 transformaciones) | Tareas 3-5: SQL en DuckDB |
| | ✅ Resultados en `analytics_bikeshare` | Tabla en warehouse |
| **Scheduling** | ✅ `@daily` a las 00:00 | DAG config |
| **Error Handling** | ✅ Retries=2, try/except, logging | Todas las tareas |
| **Escalabilidad** | ✅ Parquet columnar comprimido | Export final |
| | ✅ SQL push-down (no carga en memoria) | DuckDB |
| | ✅ Soporte para cargas incrementales | `APPEND` mode opcional |

### Opciones de Escalabilidad Implementadas

1. **Parquet para Analytics** ✅
   - Formato columnar eficiente
   - Compresión snappy
   - 10x más rápido que CSV

2. **SQL Push-Down** ✅
   - Transformaciones ejecutadas en DuckDB (no Python)
   - No carga datasets completos en memoria
   - Aprovecha índices y optimizador de queries

3. **Cargas Incrementales** ✅ (opcional)
   - Detectar nuevos registros por fecha
   - `INSERT INTO raw_data_bikeshare SELECT * FROM new_data WHERE date > max_date`

4. **Particionamiento** (implementable)
   - Particionar raw data por año/mes
   - `CREATE TABLE raw_data_bikeshare PARTITION BY YEAR(dteday)`

---

## Instalación y Ejecución

### Prerequisitos

- Docker y Docker Compose (del proyecto principal)
- Python 3.8+
- Airflow ya configurado

### Paso 1: Instalar Dependencias Adicionales

```bash
# Dentro del contenedor de Airflow
docker-compose exec airflow-webserver pip install duckdb==0.9.0
```

O agregar a `.env`:
```bash
_PIP_ADDITIONAL_REQUIREMENTS=pandas>=2.1.0 pyarrow>=14.0.0 duckdb>=0.9.0
```

### Paso 2: Copiar Datos Crudos

Los datos raw ya existen en `data/raw/hour.csv` del proyecto principal. El DAG los leerá directamente.

### Paso 3: Activar el DAG

1. Abrir Airflow UI: http://localhost:8080
2. Buscar DAG: `bike_sharing_elt`
3. Activar toggle
4. Trigger manualmente o esperar ejecución programada

### Paso 4: Verificar Capas de Datos

```bash
# Ver archivo DuckDB creado
ls -lh ELT/data/warehouse/bikeshare.duckdb

# Ver exports Parquet
ls -lh ELT/data/analytics/
```

### Paso 5: Consultar el Warehouse (Opcional)

```python
import duckdb

# Conectar a warehouse
conn = duckdb.connect('ELT/data/warehouse/bikeshare.duckdb')

# Ver tablas disponibles
conn.execute("SHOW TABLES").fetchall()
# Resultado: [('raw_data_bikeshare',), ('cleaned_bikeshare',), ('featured_bikeshare',), ('analytics_bikeshare',)]

# Verificar que raw data está intacta
conn.execute("SELECT COUNT(*) FROM raw_data_bikeshare").fetchone()

# Ver analytics
conn.execute("SELECT * FROM analytics_bikeshare LIMIT 10").fetchdf()

conn.close()
```

---

## Comandos Útiles

### Inspeccionar DuckDB Warehouse

```bash
# Entrar al CLI de DuckDB
docker-compose exec airflow-webserver python3 -c "
import duckdb
conn = duckdb.connect('ELT/data/warehouse/bikeshare.duckdb')
conn.execute('SHOW TABLES').show()
conn.execute('SELECT * FROM raw_data_bikeshare LIMIT 5').show()
"
```

### Ver Logs del DAG

```bash
# Logs del scheduler
docker-compose logs -f airflow-scheduler | grep bike_sharing_elt

# Logs de una tarea específica (en UI)
# Click en tarea → Log button
```

### Limpiar y Re-ejecutar

```bash
# Eliminar warehouse (para empezar de cero)
rm ELT/data/warehouse/bikeshare.duckdb

# Eliminar exports
rm -rf ELT/data/analytics/*

# Re-ejecutar DAG desde UI
```

---

## Ventajas de Este Enfoque ELT

### 1. Auditoría y Compliance
- Datos originales siempre disponibles en `raw_data_bikeshare`
- Cualquier transformación es reproducible desde raw

### 2. Flexibilidad Analítica
```sql
-- Científico de datos puede crear nuevas vistas sin tocar pipeline
CREATE VIEW peak_vs_offpeak AS
SELECT
  is_peak_hour,
  AVG(cnt) as avg_rentals,
  AVG(temp_celsius) as avg_temp
FROM featured_bikeshare
GROUP BY is_peak_hour;
```

### 3. Performance
- DuckDB es ultra-rápido para queries analíticos
- No carga todo en memoria (lazy evaluation)
- Aprovecha CPU multi-core automáticamente

### 4. Evolución del Schema
- Agregar columnas nuevas no requiere re-extraer
- Solo modificar SQL de transformación

### 5. Debugging
- Si analytics tiene error, revisar cleaned → revisar raw
- Cada capa es inspeccionable

---

## Información del Dataset

- **Fuente**: Capital Bikeshare, Washington D.C.
- **Período**: Enero 2011 - Diciembre 2012
- **Granularidad**: Horaria (17,379 registros)
- **Variables**: 17 columnas (clima, tiempo, conteos)
- **URL**: https://www.kaggle.com/datasets/lakshmi25npathi/bike-sharing-dataset
- **Licencia**: Open Data (uso académico permitido)

---

## Autor

Proyecto ELT desarrollado para la asignatura de Data Engineering.
Dataset utilizado bajo licencia académica.

**Diferencia clave con ETL**: Este pipeline preserva datos crudos y ejecuta transformaciones in-database, permitiendo análisis evolutivo y auditoría completa.
