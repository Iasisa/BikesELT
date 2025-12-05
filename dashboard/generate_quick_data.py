"""
Script Simplificado para Generar Datos del Dashboard
Solo usa librería estándar de Python (no requiere dependencias)

Uso:
    python3 ELT/dashboard/generate_quick_data.py
"""

import csv
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# Paths
RAW_DATA_PATH = Path('data/raw/hour.csv')
OUTPUT_PATH = Path('ELT/dashboard/dashboard_data.json')


def generate_quick_dashboard_data():
    """Genera datos del dashboard usando solo librería estándar"""

    if not RAW_DATA_PATH.exists():
        print(f"❌ ERROR: CSV no encontrado en {RAW_DATA_PATH}")
        return

    print(f"📊 Generando datos para dashboard desde {RAW_DATA_PATH}")

    # Leer CSV y procesar
    print("  Leyendo datos...")

    hourly_rentals = defaultdict(list)
    season_rentals = defaultdict(lambda: {'total': 0, 'count': 0, 'casual': 0, 'registered': 0})
    weekend_stats = {'weekday': {'total': 0, 'count': 0, 'casual': 0, 'registered': 0},
                     'weekend': {'total': 0, 'count': 0, 'casual': 0, 'registered': 0}}
    monthly_stats = defaultdict(lambda: {'rentals': 0, 'temp_sum': 0, 'count': 0})
    daily_rentals = {}
    weather_stats = defaultdict(lambda: {'total': 0, 'count': 0})
    peak_stats = {'peak': 0, 'off_peak': 0}
    yearly_stats = defaultdict(int)

    total_rentals = 0
    total_temp = 0
    row_count = 0

    season_map = {1: 'Spring', 2: 'Summer', 3: 'Fall', 4: 'Winter'}
    weather_map = {1: 'Clear/Partly Cloudy', 2: 'Mist/Cloudy', 3: 'Light Rain/Snow', 4: 'Heavy Rain/Snow'}
    day_map = {0: 'Sunday', 1: 'Monday', 2: 'Tuesday', 3: 'Wednesday', 4: 'Thursday', 5: 'Friday', 6: 'Saturday'}
    month_map = {1: 'January', 2: 'February', 3: 'March', 4: 'April', 5: 'May', 6: 'June',
                 7: 'July', 8: 'August', 9: 'September', 10: 'October', 11: 'November', 12: 'December'}

    with open(RAW_DATA_PATH, 'r') as f:
        reader = csv.DictReader(f)

        for row in reader:
            row_count += 1

            # Parse values
            hr = int(row['hr'])
            cnt = int(row['cnt'])
            casual = int(row['casual'])
            registered = int(row['registered'])
            temp = float(row['temp']) * 41  # Desnormalizar
            season = int(row['season'])
            weathersit = int(row['weathersit'])
            weekday = int(row['weekday'])
            yr = int(row['yr'])
            mnth = int(row['mnth'])
            dteday = row['dteday']

            # Totales
            total_rentals += cnt
            total_temp += temp

            # Por hora
            hourly_rentals[hr].append(cnt)

            # Por estación
            season_name = season_map[season]
            season_rentals[season_name]['total'] += cnt
            season_rentals[season_name]['count'] += 1
            season_rentals[season_name]['casual'] += casual
            season_rentals[season_name]['registered'] += registered

            # Fin de semana vs laboral
            is_weekend = weekday in [0, 6]
            key = 'weekend' if is_weekend else 'weekday'
            weekend_stats[key]['total'] += cnt
            weekend_stats[key]['count'] += 1
            weekend_stats[key]['casual'] += casual
            weekend_stats[key]['registered'] += registered

            # Por mes
            year = 2011 + yr
            month_key = f"{year}-{mnth:02d}"
            monthly_stats[month_key]['rentals'] += cnt
            monthly_stats[month_key]['temp_sum'] += temp
            monthly_stats[month_key]['count'] += 1
            monthly_stats[month_key]['year'] = year
            monthly_stats[month_key]['month'] = mnth
            monthly_stats[month_key]['month_name'] = month_map[mnth]

            # Por día (para día más popular)
            if dteday not in daily_rentals:
                daily_rentals[dteday] = {'cnt': 0, 'temp_sum': 0, 'count': 0, 'weekday': weekday, 'weathersit': weathersit}
            daily_rentals[dteday]['cnt'] += cnt
            daily_rentals[dteday]['temp_sum'] += temp
            daily_rentals[dteday]['count'] += 1

            # Por clima
            weather_name = weather_map.get(weathersit, 'Unknown')
            weather_stats[weather_name]['total'] += cnt
            weather_stats[weather_name]['count'] += 1

            # Horas pico
            is_peak = (7 <= hr <= 9) or (17 <= hr <= 19)
            if is_peak:
                peak_stats['peak'] += cnt
            else:
                peak_stats['off_peak'] += cnt

            # Por año
            yearly_stats[year] += cnt

    print(f"  Procesados {row_count:,} registros")

    # ========================================================================
    # Construir JSON
    # ========================================================================
    dashboard_data = {}

    # KPIs
    print("  Calculando KPIs...")
    total_days = len(daily_rentals)
    avg_temp = round(total_temp / row_count, 1)
    avg_hourly = round(total_rentals / row_count, 1)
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

    # Gráfico 1: Por hora
    print("  Generando gráfico: Rentas por hora...")
    hours = sorted(hourly_rentals.keys())
    dashboard_data['hourly_pattern'] = {
        'hours': hours,
        'avg_rentals': [round(sum(hourly_rentals[h]) / len(hourly_rentals[h]), 1) for h in hours],
        'total_rentals': [sum(hourly_rentals[h]) for h in hours]
    }

    # Gráfico 2: Por estación
    print("  Generando gráfico: Distribución por estación...")
    season_order = ['Spring', 'Summer', 'Fall', 'Winter']
    dashboard_data['season_distribution'] = {
        'seasons': season_order,
        'total_rentals': [season_rentals[s]['total'] for s in season_order],
        'avg_hourly': [round(season_rentals[s]['total'] / season_rentals[s]['count'], 1) for s in season_order],
        'records': [season_rentals[s]['count'] for s in season_order]
    }

    # Gráfico 3: Fin de semana vs laboral
    print("  Generando gráfico: Fin de semana vs laboral...")
    dashboard_data['weekend_comparison'] = {
        'labels': ['Día Laboral', 'Fin de Semana'],
        'total_rentals': [weekend_stats['weekday']['total'], weekend_stats['weekend']['total']],
        'avg_rentals': [
            round(weekend_stats['weekday']['total'] / weekend_stats['weekday']['count'], 1),
            round(weekend_stats['weekend']['total'] / weekend_stats['weekend']['count'], 1)
        ],
        'casual': [weekend_stats['weekday']['casual'], weekend_stats['weekend']['casual']],
        'registered': [weekend_stats['weekday']['registered'], weekend_stats['weekend']['registered']]
    }

    # Gráfico 4: Tendencia temporal
    print("  Generando gráfico: Tendencia temporal...")
    sorted_months = sorted(monthly_stats.items())
    dashboard_data['temporal_trend'] = {
        'labels': [f"{monthly_stats[k]['month_name']} {monthly_stats[k]['year']}" for k, _ in sorted_months],
        'rentals': [v['rentals'] for _, v in sorted_months],
        'temperature': [round(v['temp_sum'] / v['count'], 1) for _, v in sorted_months]
    }

    # Insights
    print("  Calculando insights...")

    # Día más popular
    most_popular_date = max(daily_rentals.items(), key=lambda x: x[1]['cnt'])
    day_data = most_popular_date[1]

    # Crecimiento anual
    years = sorted(yearly_stats.keys())
    growth_pct = 0
    if len(years) > 1:
        growth_pct = round(((yearly_stats[years[1]] - yearly_stats[years[0]]) / yearly_stats[years[0]]) * 100, 1)

    # Clima ordenado por impacto
    weather_sorted = sorted(weather_stats.items(), key=lambda x: x[1]['total'] / x[1]['count'], reverse=True)

    dashboard_data['insights'] = {
        'most_popular_day': {
            'date': most_popular_date[0],
            'day_name': day_map[day_data['weekday']],
            'rentals': day_data['cnt'],
            'temp': round(day_data['temp_sum'] / day_data['count'], 1),
            'weather': weather_map[day_data['weathersit']]
        },
        'peak_hours': {
            'labels': ['Hora Pico', 'Fuera de Pico'],
            'rentals': [peak_stats['peak'], peak_stats['off_peak']],
            'avg': [round(peak_stats['peak'] / (row_count * 0.25), 1), round(peak_stats['off_peak'] / (row_count * 0.75), 1)]
        },
        'weather_impact': {
            'conditions': [w[0] for w in weather_sorted],
            'avg_rentals': [round(w[1]['total'] / w[1]['count'], 1) for w in weather_sorted],
            'hours': [w[1]['count'] for w in weather_sorted]
        },
        'yearly_growth': {
            'years': years,
            'rentals': [yearly_stats[y] for y in years],
            'growth_pct': growth_pct
        }
    }

    # Metadata
    dashboard_data['metadata'] = {
        'generated_at': datetime.now().isoformat(),
        'data_source': 'Capital Bikeshare 2011-2012',
        'warehouse_path': 'Generated from CSV (no dependencies required)'
    }

    # Guardar JSON
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, 'w') as f:
        json.dump(dashboard_data, f, indent=2)

    print(f"\n✓ Datos generados exitosamente: {OUTPUT_PATH}")
    print(f"  Tamaño: {OUTPUT_PATH.stat().st_size / 1024:.2f} KB")
    print(f"\n🚀 Ahora abre: ELT/dashboard/index.html en tu navegador")


if __name__ == "__main__":
    generate_quick_dashboard_data()
