"""
ELT Pipeline para Capital Bikeshare Dataset
Procesa datos de uso de bicicletas compartidas en Washington D.C. (2011-2012)

Dataset: hour.csv (17,379 registros horarios)
Objetivo: Analizar patrones de uso para optimizar distribución de bicicletas
          y promover movilidad sostenible urbana

DIFERENCIA CLAVE CON ETL:
- ETL: Extract → Transform → Load (transformaciones en Python)
- ELT: Extract → Load (raw) → Transform (transformaciones en SQL dentro de DuckDB)

Ventajas de ELT:
1. Datos crudos preservados para auditoría
2. Transformaciones SQL push-down (más eficientes)
3. Re-análisis sin re-extracción
4. Analistas pueden crear nuevas vistas sin tocar el pipeline
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
import duckdb
import logging
from pathlib import Path

# Configuración de paths
BASE_DIR = Path('/opt/airflow')
ELT_DIR = BASE_DIR / 'ELT'
RAW_DATA_PATH = BASE_DIR / 'data' / 'raw' / 'hour.csv'  # Del proyecto principal
WAREHOUSE_PATH = ELT_DIR / 'data' / 'warehouse' / 'bikeshare.duckdb'
SQL_DIR = ELT_DIR / 'sql'
ANALYTICS_DIR = ELT_DIR / 'data' / 'analytics'

# Configuración de logging
logger = logging.getLogger(__name__)


# ============================================================================
# TAREA 1: EXTRACT DATA
# ============================================================================

def extract_data(**context):
    """
    Extrae datos del CSV sin hacer transformaciones
    - Verifica que el archivo existe
    - Lee metadata (filas, columnas)
    - NO transforma, NO limpia, NO convierte tipos
    - Solo pasa el path al siguiente paso
    """
    try:
        logger.info(f"Verificando existencia de dataset en {RAW_DATA_PATH}")

        # Verificar que el archivo existe
        if not RAW_DATA_PATH.exists():
            raise FileNotFoundError(f"Dataset no encontrado: {RAW_DATA_PATH}")

        # Leer solo metadata (primeras filas) para validación
        conn = duckdb.connect(':memory:')
        metadata = conn.execute(f"""
            SELECT
                COUNT(*) as total_rows,
                COUNT(*) as total_columns
            FROM read_csv_auto('{RAW_DATA_PATH}')
        """).fetchone()

        total_rows = metadata[0]

        logger.info(f"✓ Dataset encontrado y legible")
        logger.info(f"  Path: {RAW_DATA_PATH}")
        logger.info(f"  Registros estimados: {total_rows:,}")

        conn.close()

        # Pasar path al siguiente step (no datos, solo metadata)
        context['task_instance'].xcom_push(key='csv_path', value=str(RAW_DATA_PATH))

        return {
            'status': 'success',
            'csv_path': str(RAW_DATA_PATH),
            'estimated_rows': total_rows
        }

    except Exception as e:
        logger.error(f"Error en extract_data: {str(e)}")
        raise


# ============================================================================
# TAREA 2: LOAD RAW TO DUCKDB (L de ELT)
# ============================================================================

def load_raw_to_duckdb(**context):
    """
    Carga datos CRUDOS a DuckDB sin ninguna transformación
    CRÍTICO: Esta es la diferencia fundamental con ETL

    - Crea warehouse DuckDB si no existe
    - Carga CSV EXACTAMENTE como viene a tabla raw_data_bikeshare
    - NO limpia, NO convierte tipos, NO agrega columnas
    - Los datos raw quedan INMUTABLES
    """
    try:
        # Crear directorio warehouse si no existe
        WAREHOUSE_PATH.parent.mkdir(parents=True, exist_ok=True)

        # Recuperar path del CSV
        csv_path = context['task_instance'].xcom_pull(key='csv_path', task_ids='extract_data')

        logger.info(f"Cargando datos RAW a DuckDB warehouse")
        logger.info(f"  Source: {csv_path}")
        logger.info(f"  Warehouse: {WAREHOUSE_PATH}")

        # Conectar a DuckDB warehouse
        conn = duckdb.connect(str(WAREHOUSE_PATH))

        # Leer y ejecutar SQL de creación de tabla raw
        sql_path = SQL_DIR / 'create_raw_table.sql'
        with open(sql_path, 'r') as f:
            sql_script = f.read()

        # Reemplazar placeholder con path real
        sql_script = sql_script.replace('{csv_path}', csv_path)

        # Ejecutar script (crea tabla raw_data_bikeshare)
        logger.info("  Ejecutando: create_raw_table.sql")
        conn.execute(sql_script)

        # Verificar carga
        stats = conn.execute("""
            SELECT
                COUNT(*) as total_records,
                MIN(dteday) as min_date,
                MAX(dteday) as max_date,
                SUM(cnt) as total_rentals
            FROM raw_data_bikeshare
        """).fetchone()

        logger.info(f"✓ Carga RAW completada")
        logger.info(f"  Registros: {stats[0]:,}")
        logger.info(f"  Rango de fechas: {stats[1]} a {stats[2]}")
        logger.info(f"  Total de rentas: {stats[3]:,}")
        logger.info(f"  IMPORTANTE: Datos raw NO modificados, listos para transformación SQL")

        conn.close()

        return {
            'status': 'success',
            'records_loaded': stats[0],
            'date_range': f"{stats[1]} to {stats[2]}",
            'warehouse_path': str(WAREHOUSE_PATH)
        }

    except Exception as e:
        logger.error(f"Error en load_raw_to_duckdb: {str(e)}")
        raise


# ============================================================================
# TAREA 3: TRANSFORM - CLEAN (T de ELT)
# ============================================================================

def transform_clean(**context):
    """
    Transformación SQL dentro de DuckDB
    - Crea tabla cleaned_bikeshare desde raw_data_bikeshare
    - Desnormaliza variables climáticas
    - Elimina duplicados
    - Convierte tipos
    - raw_data_bikeshare NO se modifica
    """
    try:
        logger.info("Ejecutando transformación 1: Limpieza y Desnormalización (SQL)")

        # Conectar a warehouse
        conn = duckdb.connect(str(WAREHOUSE_PATH))

        # Leer y ejecutar SQL de limpieza
        sql_path = SQL_DIR / 'transform_clean.sql'
        with open(sql_path, 'r') as f:
            sql_script = f.read()

        logger.info(f"  Ejecutando: {sql_path.name}")
        conn.execute(sql_script)

        # Verificar resultado
        stats = conn.execute("""
            SELECT
                COUNT(*) as cleaned_records,
                ROUND(MIN(temp_celsius), 2) as min_temp,
                ROUND(MAX(temp_celsius), 2) as max_temp,
                ROUND(AVG(humidity_pct), 2) as avg_humidity
            FROM cleaned_bikeshare
        """).fetchone()

        logger.info(f"✓ Transformación 1 completada")
        logger.info(f"  Registros limpios: {stats[0]:,}")
        logger.info(f"  Temperatura: {stats[1]}°C - {stats[2]}°C")
        logger.info(f"  Humedad promedio: {stats[3]}%")

        conn.close()

        return {
            'status': 'success',
            'cleaned_records': stats[0],
            'temp_range': f"{stats[1]} to {stats[2]} °C"
        }

    except Exception as e:
        logger.error(f"Error en transform_clean: {str(e)}")
        raise


# ============================================================================
# TAREA 4: TRANSFORM - FEATURES (T de ELT)
# ============================================================================

def transform_features(**context):
    """
    Feature engineering con SQL
    - Crea tabla featured_bikeshare desde cleaned_bikeshare
    - Agrega columnas: is_peak_hour, is_weekend, season_name, etc.
    - Todo en SQL (push-down optimization)
    """
    try:
        logger.info("Ejecutando transformación 2: Feature Engineering (SQL)")

        # Conectar a warehouse
        conn = duckdb.connect(str(WAREHOUSE_PATH))

        # Leer y ejecutar SQL de features
        sql_path = SQL_DIR / 'transform_features.sql'
        with open(sql_path, 'r') as f:
            sql_script = f.read()

        logger.info(f"  Ejecutando: {sql_path.name}")
        conn.execute(sql_script)

        # Verificar resultado
        stats = conn.execute("""
            SELECT
                COUNT(*) as total_records,
                SUM(CASE WHEN is_peak_hour THEN 1 ELSE 0 END) as peak_hour_records,
                SUM(CASE WHEN is_weekend THEN 1 ELSE 0 END) as weekend_records,
                COUNT(DISTINCT season_name) as unique_seasons
            FROM featured_bikeshare
        """).fetchone()

        logger.info(f"✓ Transformación 2 completada")
        logger.info(f"  Registros con features: {stats[0]:,}")
        logger.info(f"  Registros en hora pico: {stats[1]:,}")
        logger.info(f"  Registros de fin de semana: {stats[2]:,}")
        logger.info(f"  Estaciones únicas: {stats[3]}")

        conn.close()

        return {
            'status': 'success',
            'featured_records': stats[0],
            'peak_hours': stats[1],
            'weekend_records': stats[2]
        }

    except Exception as e:
        logger.error(f"Error en transform_features: {str(e)}")
        raise


# ============================================================================
# TAREA 5: TRANSFORM - AGGREGATIONS (T de ELT)
# ============================================================================

def transform_aggregations(**context):
    """
    Agregaciones SQL para capa analytics
    - Crea tablas: analytics_daily, analytics_weekly, analytics_monthly
    - Crea vista: analytics_bikeshare (para export)
    - Agregaciones push-down en DuckDB (muy eficiente)
    """
    try:
        logger.info("Ejecutando transformación 3: Agregaciones (SQL)")

        # Conectar a warehouse
        conn = duckdb.connect(str(WAREHOUSE_PATH))

        # Leer y ejecutar SQL de agregaciones
        sql_path = SQL_DIR / 'transform_aggregations.sql'
        with open(sql_path, 'r') as f:
            sql_script = f.read()

        logger.info(f"  Ejecutando: {sql_path.name}")
        conn.execute(sql_script)

        # Verificar resultados
        stats = conn.execute("""
            SELECT 'analytics_daily' as table_name, COUNT(*) as record_count FROM analytics_daily
            UNION ALL
            SELECT 'analytics_weekly', COUNT(*) FROM analytics_weekly
            UNION ALL
            SELECT 'analytics_monthly', COUNT(*) FROM analytics_monthly
        """).fetchall()

        logger.info(f"✓ Transformación 3 completada")
        for table_name, count in stats:
            logger.info(f"  {table_name}: {count:,} registros")

        conn.close()

        return {
            'status': 'success',
            'daily_records': stats[0][1],
            'weekly_records': stats[1][1],
            'monthly_records': stats[2][1]
        }

    except Exception as e:
        logger.error(f"Error en transform_aggregations: {str(e)}")
        raise


# ============================================================================
# TAREA 6: EXPORT TO PARQUET
# ============================================================================

def export_to_parquet(**context):
    """
    Exporta tablas analytics a formato Parquet
    - analytics_daily.parquet
    - analytics_weekly.parquet
    - analytics_monthly.parquet
    - Compresión snappy (eficiente)
    - NO reemplaza warehouse, solo export para BI
    """
    try:
        # Crear directorio analytics si no existe
        ANALYTICS_DIR.mkdir(parents=True, exist_ok=True)

        logger.info(f"Exportando analytics a Parquet")
        logger.info(f"  Destino: {ANALYTICS_DIR}")

        # Conectar a warehouse
        conn = duckdb.connect(str(WAREHOUSE_PATH))

        # Exportar cada tabla
        tables = {
            'analytics_daily': 'daily_summary.parquet',
            'analytics_weekly': 'weekly_summary.parquet',
            'analytics_monthly': 'monthly_summary.parquet'
        }

        export_sizes = {}

        for table_name, filename in tables.items():
            output_path = ANALYTICS_DIR / filename

            # Exportar a Parquet con compresión
            conn.execute(f"""
                COPY {table_name}
                TO '{output_path}'
                (FORMAT PARQUET, COMPRESSION SNAPPY)
            """)

            # Obtener tamaño del archivo
            file_size_kb = output_path.stat().st_size / 1024
            export_sizes[filename] = file_size_kb

            logger.info(f"  ✓ {filename}: {file_size_kb:.2f} KB")

        conn.close()

        total_size = sum(export_sizes.values())
        logger.info(f"✓ Export completado - Tamaño total: {total_size:.2f} KB")

        return {
            'status': 'success',
            'files_exported': len(tables),
            'total_size_kb': total_size,
            'exports': export_sizes
        }

    except Exception as e:
        logger.error(f"Error en export_to_parquet: {str(e)}")
        raise


# ============================================================================
# DEFINICIÓN DEL DAG
# ============================================================================

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    dag_id='bike_sharing_elt',
    default_args=default_args,
    description='ELT pipeline (Extract-Load-Transform) para Capital Bikeshare - DuckDB warehouse',
    schedule_interval='@daily',
    start_date=datetime(2025, 12, 1),
    catchup=False,
    tags=['elt', 'bike-sharing', 'duckdb', 'sustainability'],
) as dag:

    # Tarea 1: Extract Data
    task_extract = PythonOperator(
        task_id='extract_data',
        python_callable=extract_data,
        provide_context=True,
    )

    # Tarea 2: Load Raw to DuckDB (L de ELT)
    task_load_raw = PythonOperator(
        task_id='load_raw_to_duckdb',
        python_callable=load_raw_to_duckdb,
        provide_context=True,
    )

    # Tarea 3: Transform - Clean (T de ELT)
    task_transform_clean = PythonOperator(
        task_id='transform_clean',
        python_callable=transform_clean,
        provide_context=True,
    )

    # Tarea 4: Transform - Features (T de ELT)
    task_transform_features = PythonOperator(
        task_id='transform_features',
        python_callable=transform_features,
        provide_context=True,
    )

    # Tarea 5: Transform - Aggregations (T de ELT)
    task_transform_agg = PythonOperator(
        task_id='transform_aggregations',
        python_callable=transform_aggregations,
        provide_context=True,
    )

    # Tarea 6: Export to Parquet
    task_export = PythonOperator(
        task_id='export_to_parquet',
        python_callable=export_to_parquet,
        provide_context=True,
    )

    # Dependencias: Flujo ELT
    # E → L (raw) → T (clean) → T (features) → T (agg) → Export
    task_extract >> task_load_raw >> task_transform_clean >> task_transform_features >> task_transform_agg >> task_export
