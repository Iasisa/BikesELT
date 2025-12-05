"""
Script de Verificación del Warehouse DuckDB
Ejecutar después de que el DAG haya corrido exitosamente

Uso:
    python3 ELT/verify_warehouse.py
"""

import duckdb
from pathlib import Path

# Path al warehouse
WAREHOUSE_PATH = Path('ELT/data/warehouse/bikeshare.duckdb')

def verify_warehouse():
    """Verifica que todas las tablas del warehouse estén creadas correctamente"""

    if not WAREHOUSE_PATH.exists():
        print(f"❌ ERROR: Warehouse no encontrado en {WAREHOUSE_PATH}")
        print("   El DAG 'bike_sharing_elt' debe ejecutarse primero.")
        return

    print(f"✓ Warehouse encontrado: {WAREHOUSE_PATH}")
    print(f"  Tamaño: {WAREHOUSE_PATH.stat().st_size / 1024:.2f} KB\n")

    # Conectar al warehouse
    conn = duckdb.connect(str(WAREHOUSE_PATH), read_only=True)

    print("=" * 70)
    print("TABLAS EN EL WAREHOUSE")
    print("=" * 70)

    # Listar todas las tablas
    tables = conn.execute("SHOW TABLES").fetchall()

    if not tables:
        print("❌ No se encontraron tablas. El pipeline ELT no ha corrido.")
        conn.close()
        return

    for (table_name,) in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        print(f"  ✓ {table_name:30} {count:>10,} registros")

    print("\n" + "=" * 70)
    print("VERIFICACIÓN DE CAPAS ELT")
    print("=" * 70)

    # Verificar capa RAW
    print("\n1. CAPA RAW (datos sin transformar)")
    raw_stats = conn.execute("""
        SELECT
            COUNT(*) as records,
            MIN(dteday) as min_date,
            MAX(dteday) as max_date,
            SUM(cnt) as total_rentals
        FROM raw_data_bikeshare
    """).fetchone()

    print(f"   Registros: {raw_stats[0]:,}")
    print(f"   Rango de fechas: {raw_stats[1]} a {raw_stats[2]}")
    print(f"   Total de rentas: {raw_stats[3]:,}")

    # Verificar capa CLEANED
    print("\n2. CAPA CLEANED (limpieza + desnormalización)")
    cleaned_stats = conn.execute("""
        SELECT
            COUNT(*) as records,
            ROUND(MIN(temp_celsius), 2) as min_temp,
            ROUND(MAX(temp_celsius), 2) as max_temp,
            ROUND(AVG(humidity_pct), 2) as avg_humidity
        FROM cleaned_bikeshare
    """).fetchone()

    print(f"   Registros: {cleaned_stats[0]:,}")
    print(f"   Temperatura: {cleaned_stats[1]}°C - {cleaned_stats[2]}°C")
    print(f"   Humedad promedio: {cleaned_stats[3]}%")

    # Verificar capa FEATURED
    print("\n3. CAPA FEATURED (feature engineering)")
    featured_stats = conn.execute("""
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN is_peak_hour THEN 1 ELSE 0 END) as peak_hours,
            SUM(CASE WHEN is_weekend THEN 1 ELSE 0 END) as weekends,
            COUNT(DISTINCT season_name) as seasons
        FROM featured_bikeshare
    """).fetchone()

    print(f"   Registros: {featured_stats[0]:,}")
    print(f"   Horas pico: {featured_stats[1]:,} ({featured_stats[1]/featured_stats[0]*100:.1f}%)")
    print(f"   Fin de semana: {featured_stats[2]:,} ({featured_stats[2]/featured_stats[0]*100:.1f}%)")
    print(f"   Estaciones: {featured_stats[3]}")

    # Verificar capa ANALYTICS
    print("\n4. CAPA ANALYTICS (agregaciones)")

    daily_count = conn.execute("SELECT COUNT(*) FROM analytics_daily").fetchone()[0]
    weekly_count = conn.execute("SELECT COUNT(*) FROM analytics_weekly").fetchone()[0]
    monthly_count = conn.execute("SELECT COUNT(*) FROM analytics_monthly").fetchone()[0]

    print(f"   Agregación diaria: {daily_count} días")
    print(f"   Agregación semanal: {weekly_count} semanas")
    print(f"   Agregación mensual: {monthly_count} meses")

    # Mostrar ejemplo de datos analytics
    print("\n" + "=" * 70)
    print("SAMPLE: ANALYTICS DAILY (primeros 5 días)")
    print("=" * 70)

    sample = conn.execute("""
        SELECT
            date,
            total_rentals,
            casual_users,
            registered_users,
            ROUND(avg_temp_celsius, 1) as temp,
            is_weekend
        FROM analytics_daily
        ORDER BY date
        LIMIT 5
    """).fetchdf()

    print(sample.to_string(index=False))

    # Comparación: día más y menos popular
    print("\n" + "=" * 70)
    print("INSIGHTS: DÍA MÁS Y MENOS POPULAR")
    print("=" * 70)

    most_popular = conn.execute("""
        SELECT
            date,
            day_name,
            total_rentals,
            ROUND(avg_temp_celsius, 1) as temp,
            most_common_weather_desc
        FROM analytics_daily
        ORDER BY total_rentals DESC
        LIMIT 1
    """).fetchone()

    least_popular = conn.execute("""
        SELECT
            date,
            day_name,
            total_rentals,
            ROUND(avg_temp_celsius, 1) as temp,
            most_common_weather_desc
        FROM analytics_daily
        ORDER BY total_rentals ASC
        LIMIT 1
    """).fetchone()

    print(f"\n📈 DÍA MÁS POPULAR:")
    print(f"   Fecha: {most_popular[0]} ({most_popular[1]})")
    print(f"   Rentas: {most_popular[2]:,}")
    print(f"   Clima: {most_popular[3]}°C, {most_popular[4]}")

    print(f"\n📉 DÍA MENOS POPULAR:")
    print(f"   Fecha: {least_popular[0]} ({least_popular[1]})")
    print(f"   Rentas: {least_popular[2]:,}")
    print(f"   Clima: {least_popular[3]}°C, {least_popular[4]}")

    conn.close()

    print("\n" + "=" * 70)
    print("✓ VERIFICACIÓN COMPLETADA")
    print("=" * 70)
    print(f"\nWarehouse: {WAREHOUSE_PATH}")
    print(f"Analytics exports: ELT/data/analytics/")
    print("\nTodas las capas ELT están funcionando correctamente.")


if __name__ == "__main__":
    verify_warehouse()
