"""
Script para Generar Datos del Dashboard
Extrae datos del warehouse DuckDB y los exporta a JSON para el dashboard HTML

Uso:
    python3 ELT/dashboard/generate_dashboard_data.py
"""

import duckdb
import json
from pathlib import Path
from datetime import datetime

# Paths
WAREHOUSE_PATH = Path('ELT/data/warehouse/bikeshare.duckdb')
OUTPUT_PATH = Path('ELT/dashboard/dashboard_data.json')


def generate_dashboard_data():
    """Extrae datos del warehouse y genera JSON para el dashboard"""

    if not WAREHOUSE_PATH.exists():
        print(f"❌ ERROR: Warehouse no encontrado en {WAREHOUSE_PATH}")
        print("   Ejecuta el DAG 'bike_sharing_elt' primero.")
        return

    print(f"📊 Generando datos para dashboard desde {WAREHOUSE_PATH}")

    # Conectar a warehouse
    conn = duckdb.connect(str(WAREHOUSE_PATH), read_only=True)

    dashboard_data = {}

    # ========================================================================
    # KPIs PRINCIPALES
    # ========================================================================
    print("  Calculando KPIs...")

    kpis = conn.execute("""
        SELECT
            SUM(cnt) as total_rentals,
            COUNT(DISTINCT dteday) as total_days,
            ROUND(AVG(temp_celsius), 1) as avg_temp,
            ROUND(AVG(cnt), 1) as avg_hourly_rentals,
            -- Estimar CO2 ahorrado (asumiendo 3km promedio por viaje, 120g CO2/km en auto)
            ROUND(SUM(cnt) * 3 * 0.120, 0) as kg_co2_saved,
            -- Equivalente en árboles (1 árbol absorbe ~21kg CO2/año)
            ROUND((SUM(cnt) * 3 * 0.120) / 21, 0) as trees_equivalent
        FROM featured_bikeshare
    """).fetchone()

    dashboard_data['kpis'] = {
        'total_rentals': int(kpis[0]),
        'total_days': int(kpis[1]),
        'avg_temp': float(kpis[2]),
        'avg_hourly_rentals': float(kpis[3]),
        'kg_co2_saved': float(kpis[4]),
        'trees_equivalent': int(kpis[5])
    }

    # ========================================================================
    # GRÁFICO 1: RENTAS POR HORA DEL DÍA
    # ========================================================================
    print("  Generando gráfico: Rentas por hora...")

    hourly_data = conn.execute("""
        SELECT
            hr as hour,
            ROUND(AVG(cnt), 1) as avg_rentals,
            SUM(cnt) as total_rentals
        FROM featured_bikeshare
        GROUP BY hr
        ORDER BY hr
    """).fetchall()

    dashboard_data['hourly_pattern'] = {
        'hours': [row[0] for row in hourly_data],
        'avg_rentals': [row[1] for row in hourly_data],
        'total_rentals': [row[2] for row in hourly_data]
    }

    # ========================================================================
    # GRÁFICO 2: DISTRIBUCIÓN POR ESTACIÓN
    # ========================================================================
    print("  Generando gráfico: Distribución por estación...")

    season_data = conn.execute("""
        SELECT
            season_name,
            SUM(cnt) as total_rentals,
            ROUND(AVG(cnt), 1) as avg_hourly_rentals,
            COUNT(*) as records
        FROM featured_bikeshare
        GROUP BY season_name
        ORDER BY season
    """).fetchall()

    dashboard_data['season_distribution'] = {
        'seasons': [row[0] for row in season_data],
        'total_rentals': [row[1] for row in season_data],
        'avg_hourly': [row[2] for row in season_data],
        'records': [row[3] for row in season_data]
    }

    # ========================================================================
    # GRÁFICO 3: FIN DE SEMANA VS DÍA LABORAL
    # ========================================================================
    print("  Generando gráfico: Fin de semana vs laboral...")

    weekend_data = conn.execute("""
        SELECT
            CASE WHEN is_weekend THEN 'Fin de Semana' ELSE 'Día Laboral' END as day_type,
            SUM(cnt) as total_rentals,
            ROUND(AVG(cnt), 1) as avg_rentals,
            SUM(casual) as casual_users,
            SUM(registered) as registered_users
        FROM featured_bikeshare
        GROUP BY is_weekend
        ORDER BY is_weekend
    """).fetchall()

    dashboard_data['weekend_comparison'] = {
        'labels': [row[0] for row in weekend_data],
        'total_rentals': [row[1] for row in weekend_data],
        'avg_rentals': [row[2] for row in weekend_data],
        'casual': [row[3] for row in weekend_data],
        'registered': [row[4] for row in weekend_data]
    }

    # ========================================================================
    # GRÁFICO 4: TENDENCIA TEMPORAL (MENSUAL)
    # ========================================================================
    print("  Generando gráfico: Tendencia temporal...")

    trend_data = conn.execute("""
        SELECT
            year_full as year,
            mnth as month,
            month_name,
            SUM(cnt) as total_rentals,
            ROUND(AVG(temp_celsius), 1) as avg_temp
        FROM featured_bikeshare
        GROUP BY year_full, mnth, month_name
        ORDER BY year_full, mnth
    """).fetchall()

    dashboard_data['temporal_trend'] = {
        'labels': [f"{row[2]} {row[0]}" for row in trend_data],
        'rentals': [row[3] for row in trend_data],
        'temperature': [row[4] for row in trend_data]
    }

    # ========================================================================
    # INSIGHTS ADICIONALES
    # ========================================================================
    print("  Calculando insights...")

    # Día más popular
    most_popular_day = conn.execute("""
        SELECT
            dteday,
            day_name,
            SUM(cnt) as total_rentals,
            ROUND(AVG(temp_celsius), 1) as temp,
            MAX(weather_desc) as weather
        FROM featured_bikeshare
        GROUP BY dteday, day_name
        ORDER BY total_rentals DESC
        LIMIT 1
    """).fetchone()

    # Comparación horas pico vs no pico
    peak_comparison = conn.execute("""
        SELECT
            CASE WHEN is_peak_hour THEN 'Hora Pico' ELSE 'Fuera de Pico' END as period,
            SUM(cnt) as total_rentals,
            ROUND(AVG(cnt), 1) as avg_rentals
        FROM featured_bikeshare
        GROUP BY is_peak_hour
        ORDER BY is_peak_hour DESC
    """).fetchall()

    # Impacto del clima
    weather_impact = conn.execute("""
        SELECT
            weather_desc,
            ROUND(AVG(cnt), 1) as avg_rentals,
            COUNT(*) as hours
        FROM featured_bikeshare
        GROUP BY weather_desc
        ORDER BY avg_rentals DESC
    """).fetchall()

    # Crecimiento año a año
    yearly_growth = conn.execute("""
        SELECT
            year_full as year,
            SUM(cnt) as total_rentals
        FROM featured_bikeshare
        GROUP BY year_full
        ORDER BY year_full
    """).fetchall()

    growth_pct = 0
    if len(yearly_growth) > 1:
        growth_pct = round(((yearly_growth[1][1] - yearly_growth[0][1]) / yearly_growth[0][1]) * 100, 1)

    dashboard_data['insights'] = {
        'most_popular_day': {
            'date': str(most_popular_day[0]),
            'day_name': most_popular_day[1],
            'rentals': int(most_popular_day[2]),
            'temp': float(most_popular_day[3]),
            'weather': most_popular_day[4]
        },
        'peak_hours': {
            'labels': [row[0] for row in peak_comparison],
            'rentals': [row[1] for row in peak_comparison],
            'avg': [row[2] for row in peak_comparison]
        },
        'weather_impact': {
            'conditions': [row[0] for row in weather_impact],
            'avg_rentals': [row[1] for row in weather_impact],
            'hours': [row[2] for row in weather_impact]
        },
        'yearly_growth': {
            'years': [row[0] for row in yearly_growth],
            'rentals': [row[1] for row in yearly_growth],
            'growth_pct': growth_pct
        }
    }

    # ========================================================================
    # METADATA
    # ========================================================================
    dashboard_data['metadata'] = {
        'generated_at': datetime.now().isoformat(),
        'data_source': 'Capital Bikeshare 2011-2012',
        'warehouse_path': str(WAREHOUSE_PATH)
    }

    conn.close()

    # Guardar JSON
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, 'w') as f:
        json.dump(dashboard_data, f, indent=2)

    print(f"✓ Datos generados exitosamente: {OUTPUT_PATH}")
    print(f"  Tamaño: {OUTPUT_PATH.stat().st_size / 1024:.2f} KB")
    print(f"\n🚀 Ahora abre: ELT/dashboard/index.html en tu navegador")


if __name__ == "__main__":
    generate_dashboard_data()
