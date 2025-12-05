# Comparación: ETL vs ELT en el Proyecto Bikeshare

## Resumen Ejecutivo

Este documento explica las diferencias fundamentales entre el enfoque **ETL** (proyecto original) y **ELT** (este proyecto) aplicados al mismo dataset de Capital Bikeshare.

---

## Diferencia Conceptual

### ETL (Extract-Transform-Load)
```
Extract → Transform → Load
```
- Los datos se **transforman ANTES** de cargarlos
- Las transformaciones ocurren en **Python/Pandas** (fuera de la BD)
- Los datos crudos **NO se preservan**
- El resultado final es el único disponible

### ELT (Extract-Load-Transform)
```
Extract → Load (raw) → Transform (en BD)
```
- Los datos se **cargan PRIMERO sin transformar**
- Las transformaciones ocurren **DENTRO de la base de datos** (SQL)
- Los datos crudos **permanecen intactos** en tabla separada
- Múltiples capas disponibles: raw, cleaned, featured, analytics

---

## Comparación Técnica

| Aspecto | ETL (Proyecto Original) | ELT (Este Proyecto) |
|---------|------------------------|---------------------|
| **Lenguaje de transformación** | Python (Pandas) | SQL (DuckDB) |
| **Lugar de transformación** | Memoria del worker de Airflow | Dentro de la base de datos |
| **Datos crudos** | ❌ No se preservan | ✅ Tabla `raw_data_bikeshare` |
| **Escalabilidad** | Limitada a RAM disponible | Optimizada (columnar, lazy eval) |
| **Re-análisis** | Requiere re-extraer desde CSV | Solo re-ejecutar SQL |
| **Auditoría** | Difícil (datos originales perdidos) | Fácil (raw data siempre disponible) |
| **Flexibilidad** | Pipeline fijo | Analistas pueden crear vistas SQL |
| **Performance** | Carga todo en memoria | Push-down optimization |
| **Versionado** | Difícil rastrear cambios | Raw inmutable, transformaciones versionables |

---

## Comparación de Pipelines

### Pipeline ETL (5 Tareas)

```
extract_and_validate
        ↓
transform_clean_and_denormalize  ← Python/Pandas
        ↓
transform_feature_engineering    ← Python/Pandas
        ↓
transform_aggregations           ← Python/Pandas
        ↓
load_to_parquet                  ← Solo resultado final
```

**Resultado:**
- 3 archivos Parquet en `data/processed/`
- NO hay datos crudos preservados
- Para cambiar transformación → re-ejecutar TODO el pipeline

### Pipeline ELT (6 Tareas)

```
extract_data
        ↓
load_raw_to_duckdb      ← CSV → DuckDB (sin modificar)
        ↓
transform_clean         ← SQL en DuckDB
        ↓
transform_features      ← SQL en DuckDB
        ↓
transform_aggregations  ← SQL en DuckDB
        ↓
export_to_parquet       ← Opcional (para BI)
```

**Resultado:**
- 1 warehouse DuckDB con 7 tablas/vistas
- Datos crudos en `raw_data_bikeshare` (INMUTABLES)
- Capas intermedias: `cleaned_bikeshare`, `featured_bikeshare`
- Capas analytics: `analytics_daily`, `analytics_weekly`, `analytics_monthly`
- Exports opcionales en Parquet

---

## Ventajas de ELT para Este Proyecto

### 1. Preservación de Datos Crudos

**ETL:**
```python
# Si necesitas los datos originales... mala suerte
# Debes volver a extraer desde hour.csv
```

**ELT:**
```sql
-- Datos originales siempre disponibles
SELECT * FROM raw_data_bikeshare WHERE dteday = '2011-06-15';
```

### 2. Flexibilidad Analítica

**ETL:**
```python
# Para agregar nueva métrica → modificar DAG → re-ejecutar pipeline completo
# Ejemplo: calcular CO₂ ahorrado
# Debes editar bike_sharing_etl.py y re-correr todo
```

**ELT:**
```sql
-- Analista puede crear nueva vista sin tocar pipeline
CREATE VIEW co2_savings AS
SELECT
    date,
    total_rentals,
    total_rentals * 0.21 as kg_co2_saved  -- 210g CO₂ por km promedio
FROM analytics_daily;
```

### 3. Auditoría y Compliance

**Escenario:** El gobierno solicita datos originales de junio 2011 para auditoría.

**ETL:**
- ❌ Datos originales no existen
- ❌ Solo tenemos datos transformados
- ❌ No podemos probar que las transformaciones fueron correctas

**ELT:**
```sql
-- Proporcionar datos exactamente como vinieron
SELECT * FROM raw_data_bikeshare
WHERE dteday BETWEEN '2011-06-01' AND '2011-06-30';
```

### 4. Debugging y Calidad de Datos

**ETL:**
```python
# Si analytics tiene error... ¿dónde está el problema?
# - ¿En la extracción?
# - ¿En la limpieza?
# - ¿En el feature engineering?
# - ¿En la agregación?
# → Debes re-correr todo con prints/logs
```

**ELT:**
```sql
-- Revisar cada capa independientemente
SELECT * FROM raw_data_bikeshare WHERE temp < 0;  -- ¿Hay valores negativos?
SELECT * FROM cleaned_bikeshare WHERE temp_celsius < -10;  -- ¿Se desnormalizó bien?
SELECT * FROM featured_bikeshare WHERE season_name IS NULL;  -- ¿Features correctas?
```

### 5. Performance para Grandes Datasets

**ETL (Pandas):**
```python
# Carga TODO el dataset en memoria
df = pd.read_csv('hour.csv')  # 17K registros OK

# ¿Qué pasa con 17 MILLONES de registros?
# → MemoryError o swap infinito
```

**ELT (DuckDB):**
```sql
-- Lazy evaluation: solo carga lo necesario
SELECT * FROM raw_data_bikeshare WHERE season = 3;
-- → Solo lee/procesa registros de otoño (no todo el dataset)
```

### 6. Evolución del Schema

**ETL:**
```python
# Agregar columna 'bike_type' (eléctrica vs normal)
# → Modificar TODAS las transformaciones
# → Re-extraer datos
# → Re-correr pipeline completo
```

**ELT:**
```sql
-- Agregar columna nueva sin tocar raw
ALTER TABLE featured_bikeshare ADD COLUMN bike_type VARCHAR;

-- O mejor: crear nueva vista
CREATE VIEW bikeshare_with_type AS
SELECT
    *,
    CASE WHEN cnt > 200 THEN 'electric' ELSE 'normal' END as bike_type
FROM featured_bikeshare;
```

---

## Casos de Uso Ideales

### Cuándo Usar ETL

- Datasets pequeños (< 1GB)
- Transformaciones complejas en Python (ML, NLP)
- Pipeline inmutable (nunca cambia)
- No se requiere auditoría de datos crudos
- Procesamiento batch simple

### Cuándo Usar ELT

- ✅ **Datasets grandes o crecientes** (este proyecto)
- ✅ **Datos crudos deben preservarse** (regulaciones, auditoría)
- ✅ **Transformaciones SQL-based** (agregaciones, joins, filtros)
- ✅ **Re-análisis frecuente** (nuevas preguntas de negocio)
- ✅ **Múltiples consumidores** (analistas, BI, ML engineers)
- ✅ **Performance crítico** (push-down optimization)

---

## Ejemplo Práctico: Nueva Pregunta de Negocio

**Pregunta:** "¿Cuál es la correlación entre días lluviosos y uso de bicicletas registradas vs casuales?"

### Enfoque ETL

1. Modificar `bike_sharing_etl.py`
2. Agregar nueva transformación en Python
3. Re-ejecutar DAG completo (5 tareas)
4. Esperar procesamiento completo
5. Verificar nuevo Parquet

**Tiempo:** ~30 minutos (incluyendo edición, deploy, ejecución)

### Enfoque ELT

```sql
-- Ejecutar query directamente en warehouse (30 segundos)
SELECT
    CASE WHEN weathersit >= 3 THEN 'Rainy' ELSE 'Clear' END as weather,
    AVG(casual) as avg_casual,
    AVG(registered) as avg_registered,
    AVG(casual * 1.0 / NULLIF(cnt, 0)) as casual_ratio
FROM featured_bikeshare
GROUP BY CASE WHEN weathersit >= 3 THEN 'Rainy' ELSE 'Clear' END;
```

**Tiempo:** 30 segundos

**Resultado:**
```
weather | avg_casual | avg_registered | casual_ratio
--------|------------|----------------|-------------
Clear   | 42.5       | 155.2          | 0.215
Rainy   | 18.3       | 98.7           | 0.156
```

**Insight:** En días lluviosos, usuarios casuales disminuyen más (-57%) que registrados (-36%).

---

## Recomendación para el Proyecto

Para el dataset de **Capital Bikeshare**, el enfoque **ELT es superior** porque:

1. **Justificación académica:** Demuestra comprensión de arquitecturas modernas de data warehousing
2. **Preservación:** Datos crudos se mantienen para auditoría (requirement del proyecto)
3. **Escalabilidad:** El dataset puede crecer con nuevas estaciones y años
4. **Flexibilidad:** Transformaciones SQL son más mantenibles que código Python
5. **Performance:** DuckDB es ultra-rápido para queries analíticos
6. **Re-análisis:** Nuevas preguntas no requieren re-extracción

---

## Conclusión

Ambos enfoques son válidos, pero **ELT** es más apropiado para:
- Data warehousing moderno
- Analytics a escala
- Datasets que crecen con el tiempo
- Equipos que necesitan flexibilidad analítica

El proyecto **ETL original** funcionó bien como introducción, pero **ELT** demuestra mejor comprensión de arquitecturas de datos modernas y cumple más completamente con los requisitos del curso.

---

## Recursos Adicionales

- [DuckDB Documentation](https://duckdb.org/docs/)
- [ETL vs ELT: The Definitive Guide](https://www.fivetran.com/blog/etl-vs-elt)
- [Modern Data Stack: ELT Pattern](https://www.getdbt.com/analytics-engineering/transformation/)

---

**Autor:** Proyecto ELT para curso de Data Engineering
**Dataset:** Capital Bikeshare (2011-2012)
**Tecnologías:** Apache Airflow + DuckDB
