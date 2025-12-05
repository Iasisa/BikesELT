"""
Script para Generar Datos de Muestra para el Dashboard
Usa directamente los CSV raw (no requiere que el DAG haya corrido)

Uso:
    python3 ELT/dashboard/generate_sample_data.py
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime

# Paths
RAW_DATA_PATH = Path('data/raw/hour.csv')
OUTPUT_PATH = Path('ELT/dashboard/dashboard_data.json')


def generate_sample_dashboard_data():
    """Genera datos del dashboard directamente desde CSV raw"""

    if not RAW_DATA_PATH.exists():
        print(f"❌ ERROR: CSV no encontrado en {RAW_DATA_PATH}")
        return

    print(f"📊 Generando datos de muestra para dashboard desde {RAW_DATA_PATH}")

    # Leer CSV
    df = pd.read_csv(RAW_DATA_PATH)
    df['dteday'] = pd.to_datetime(df['dteday'])

    # Desnormalizar variables (misma lógica que en SQL)
    df['temp_celsius'] = df['temp'] * 41
    df['atemp_celsius'] = df['atemp'] * 50
    df['humidity_pct'] = df['hum'] * 100
    df['windspeed_kmh'] = df['windspeed'] * 67

    # Features
    df['is_peak_hour'] = df['hr'].apply(lambda x: (7 <= x <= 9) or (17 <= x <= 19))
    df['is_weekend'] = df['weekday'].apply(lambda x: x in [0, 6])

    season_map = {1: 'Spring', 2: 'Summer', 3: 'Fall', 4: 'Winter'}
    df['season_name'] = df['season'].map(season_map)

    weather_map = {
        1: 'Clear/Partly Cloudy',
        2: 'Mist/Cloudy',
        3: 'Light Rain/Snow',
        4: 'Heavy Rain/Snow'
    }
    df['weather_desc'] = df['weathersit'].map(weather_map)

    day_map = {0: 'Sunday', 1: 'Monday', 2: 'Tuesday', 3: 'Wednesday',
               4: 'Thursday', 5: 'Friday', 6: 'Saturday'}
    df['day_name'] = df['weekday'].map(day_map)

    month_map = {1: 'January', 2: 'February', 3: 'March', 4: 'April',
                 5: 'May', 6: 'June', 7: 'July', 8: 'August',
                 9: 'September', 10: 'October', 11: 'November', 12: 'December'}
    df['month_name'] = df['mnth'].map(month_map)

    df['year_full'] = 2011 + df['yr']

    dashboard_data = {}

    # ========================================================================
    # KPIs
    # ========================================================================
    print("  Calculando KPIs...")

    total_rentals = int(df['cnt'].sum())
    total_days = int(df['dteday'].nunique())
    avg_temp = round(df['temp_celsius'].mean(), 1)
    avg_hourly = round(df['cnt'].mean(), 1)
    kg_co2_saved = round(total_rentals * 3 * 0.120, 0)
    trees_equivalent = int(kg_co2_saved / 21)

    dashboard_data['kpis'] = {
        'total_rentals': total_rentals,
        'total_days': total_days,
        'avg_temp': avg_temp,
        'avg_hourly_rentals': avg_hourly,
        'kg_co2_saved': kg_co2_saved,
        'trees_equivalent': trees_equivalent
    }

    # ========================================================================
    # GRÁFICO 1: Rentas por Hora
    # ========================================================================
    print("  Generando gráfico: Rentas por hora...")

    hourly = df.groupby('hr').agg({
        'cnt': ['mean', 'sum']
    }).round(1)

    dashboard_data['hourly_pattern'] = {
        'hours': hourly.index.tolist(),
        'avg_rentals': hourly[('cnt', 'mean')].tolist(),
        'total_rentals': hourly[('cnt', 'sum')].tolist()
    }

    # ========================================================================
    # GRÁFICO 2: Distribución por Estación
    # ========================================================================
    print("  Generando gráfico: Distribución por estación...")

    season = df.groupby('season_name').agg({
        'cnt': ['sum', 'mean', 'count']
    }).round(1)

    # Ordenar por estación
    season_order = ['Spring', 'Summer', 'Fall', 'Winter']
    season = season.reindex(season_order)

    dashboard_data['season_distribution'] = {
        'seasons': season.index.tolist(),
        'total_rentals': season[('cnt', 'sum')].tolist(),
        'avg_hourly': season[('cnt', 'mean')].tolist(),
        'records': season[('cnt', 'count')].tolist()
    }

    # ========================================================================
    # GRÁFICO 3: Fin de Semana vs Laboral
    # ========================================================================
    print("  Generando gráfico: Fin de semana vs laboral...")

    weekend = df.groupby('is_weekend').agg({
        'cnt': ['sum', 'mean'],
        'casual': 'sum',
        'registered': 'sum'
    }).round(1)

    labels = ['Día Laboral', 'Fin de Semana']

    dashboard_data['weekend_comparison'] = {
        'labels': labels,
        'total_rentals': weekend[('cnt', 'sum')].tolist(),
        'avg_rentals': weekend[('cnt', 'mean')].tolist(),
        'casual': weekend[('casual', 'sum')].tolist(),
        'registered': weekend[('registered', 'sum')].tolist()
    }

    # ========================================================================
    # GRÁFICO 4: Tendencia Temporal
    # ========================================================================
    print("  Generando gráfico: Tendencia temporal...")

    monthly = df.groupby(['year_full', 'mnth', 'month_name']).agg({
        'cnt': 'sum',
        'temp_celsius': 'mean'
    }).round(1).reset_index()

    dashboard_data['temporal_trend'] = {
        'labels': [f"{row['month_name']} {int(row['year_full'])}" for _, row in monthly.iterrows()],
        'rentals': monthly['cnt'].tolist(),
        'temperature': monthly['temp_celsius'].tolist()
    }

    # ========================================================================
    # INSIGHTS
    # ========================================================================
    print("  Calculando insights...")

    # Día más popular
    daily = df.groupby('dteday').agg({
        'cnt': 'sum',
        'day_name': 'first',
        'temp_celsius': 'mean',
        'weather_desc': 'first'
    }).round(1)

    most_popular_idx = daily['cnt'].idxmax()
    most_popular = daily.loc[most_popular_idx]

    # Horas pico
    peak = df.groupby('is_peak_hour').agg({
        'cnt': ['sum', 'mean']
    }).round(1)

    # Clima
    weather = df.groupby('weather_desc').agg({
        'cnt': ['mean', 'count']
    }).round(1).sort_values(('cnt', 'mean'), ascending=False)

    # Crecimiento anual
    yearly = df.groupby('year_full')['cnt'].sum()

    growth_pct = 0
    if len(yearly) > 1:
        growth_pct = round(((yearly.iloc[1] - yearly.iloc[0]) / yearly.iloc[0]) * 100, 1)

    dashboard_data['insights'] = {
        'most_popular_day': {
            'date': str(most_popular_idx.date()),
            'day_name': most_popular['day_name'],
            'rentals': int(most_popular['cnt']),
            'temp': float(most_popular['temp_celsius']),
            'weather': most_popular['weather_desc']
        },
        'peak_hours': {
            'labels': ['Hora Pico', 'Fuera de Pico'],
            'rentals': peak[('cnt', 'sum')].tolist(),
            'avg': peak[('cnt', 'mean')].tolist()
        },
        'weather_impact': {
            'conditions': weather.index.tolist(),
            'avg_rentals': weather[('cnt', 'mean')].tolist(),
            'hours': weather[('cnt', 'count')].tolist()
        },
        'yearly_growth': {
            'years': yearly.index.tolist(),
            'rentals': yearly.tolist(),
            'growth_pct': growth_pct
        }
    }

    # ========================================================================
    # METADATA
    # ========================================================================
    dashboard_data['metadata'] = {
        'generated_at': datetime.now().isoformat(),
        'data_source': 'Capital Bikeshare 2011-2012 (from CSV)',
        'warehouse_path': 'Generated from raw CSV (warehouse not required)'
    }

    # Guardar JSON
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, 'w') as f:
        json.dump(dashboard_data, f, indent=2)

    print(f"✓ Datos generados exitosamente: {OUTPUT_PATH}")
    print(f"  Tamaño: {OUTPUT_PATH.stat().st_size / 1024:.2f} KB")
    print(f"\n🚀 Ahora abre: ELT/dashboard/index.html en tu navegador")


if __name__ == "__main__":
    generate_sample_dashboard_data()
