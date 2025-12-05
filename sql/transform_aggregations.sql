-- ============================================================================
-- TRANSFORMACIÓN 3: AGREGACIONES PARA ANALYTICS
-- ============================================================================
-- Este script crea la capa final 'analytics' con agregaciones
-- - Agregación DIARIA: totales y promedios por día
-- - Agregación SEMANAL: totales y promedios por semana
-- - Esta es la capa que se exporta a Parquet para BI/dashboards

-- ============================================================================
-- TABLA 1: AGREGACIÓN DIARIA
-- ============================================================================

DROP TABLE IF EXISTS analytics_daily;

CREATE TABLE analytics_daily AS
SELECT
    dteday as date,

    -- Identificadores temporales
    year_full as year,
    mnth as month,
    MAX(month_name) as month_name,
    MAX(weekday) as weekday,
    MAX(day_name) as day_name,
    MAX(season) as season,
    MAX(season_name) as season_name,
    MAX(is_weekend) as is_weekend,

    -- TOTALES DE RENTAS
    SUM(cnt) as total_rentals,
    SUM(casual) as casual_users,
    SUM(registered) as registered_users,

    -- PROMEDIOS CLIMÁTICOS
    ROUND(AVG(temp_celsius), 2) as avg_temp_celsius,
    ROUND(AVG(atemp_celsius), 2) as avg_feels_like_celsius,
    ROUND(AVG(humidity_pct), 2) as avg_humidity_pct,
    ROUND(AVG(windspeed_kmh), 2) as avg_windspeed_kmh,

    -- RANGOS CLIMÁTICOS
    ROUND(MIN(temp_celsius), 2) as min_temp_celsius,
    ROUND(MAX(temp_celsius), 2) as max_temp_celsius,

    -- CLIMA MÁS FRECUENTE DEL DÍA
    MODE(weathersit) as most_common_weather_code,
    MODE(weather_desc) as most_common_weather_desc,

    -- MÉTRICAS DE HORAS PICO
    SUM(CASE WHEN is_peak_hour THEN 1 ELSE 0 END) as peak_hours_count,
    SUM(CASE WHEN is_peak_hour THEN cnt ELSE 0 END) as peak_hour_rentals,

    -- MÉTRICAS HORARIAS
    ROUND(AVG(cnt), 2) as avg_rentals_per_hour,
    MAX(cnt) as max_hourly_rentals,
    MIN(cnt) as min_hourly_rentals

FROM featured_bikeshare
GROUP BY dteday, year_full, mnth
ORDER BY dteday;


-- ============================================================================
-- TABLA 2: AGREGACIÓN SEMANAL
-- ============================================================================

DROP TABLE IF EXISTS analytics_weekly;

CREATE TABLE analytics_weekly AS
SELECT
    year_full as year,
    WEEKOFYEAR(dteday) as week_number,
    MIN(dteday) as week_start_date,
    MAX(dteday) as week_end_date,

    -- TOTALES SEMANALES
    SUM(cnt) as total_rentals,
    SUM(casual) as casual_users,
    SUM(registered) as registered_users,

    -- PROMEDIOS CLIMÁTICOS SEMANALES
    ROUND(AVG(temp_celsius), 2) as avg_temp_celsius,
    ROUND(AVG(humidity_pct), 2) as avg_humidity_pct,
    ROUND(AVG(windspeed_kmh), 2) as avg_windspeed_kmh,

    -- DISTRIBUCIÓN DE ESTACIONES (semanas pueden abarcar 2 estaciones)
    MODE(season_name) as predominant_season,

    -- MÉTRICAS DIARIAS PROMEDIO
    ROUND(AVG(cnt_daily), 2) as avg_daily_rentals,

    -- DÍAS CON CLIMA ADVERSO
    SUM(CASE WHEN weathersit >= 3 THEN 1 ELSE 0 END) as days_with_bad_weather

FROM (
    -- Subconsulta: agregación diaria intermedia
    SELECT
        dteday,
        year_full,
        season_name,
        weathersit,
        temp_celsius,
        humidity_pct,
        windspeed_kmh,
        SUM(cnt) as cnt_daily
    FROM featured_bikeshare
    GROUP BY dteday, year_full, season_name, weathersit, temp_celsius, humidity_pct, windspeed_kmh
) daily_data

GROUP BY year_full, WEEKOFYEAR(dteday)
ORDER BY year_full, week_number;


-- ============================================================================
-- TABLA 3: AGREGACIÓN MENSUAL (Bonus)
-- ============================================================================

DROP TABLE IF EXISTS analytics_monthly;

CREATE TABLE analytics_monthly AS
SELECT
    year_full as year,
    mnth as month,
    MAX(month_name) as month_name,
    MAX(season_name) as season_name,

    -- TOTALES MENSUALES
    SUM(cnt) as total_rentals,
    SUM(casual) as casual_users,
    SUM(registered) as registered_users,

    -- PROMEDIOS
    ROUND(AVG(temp_celsius), 2) as avg_temp_celsius,
    ROUND(AVG(humidity_pct), 2) as avg_humidity_pct,

    -- CONTEOS
    COUNT(DISTINCT dteday) as days_in_month,
    ROUND(SUM(cnt) * 1.0 / COUNT(DISTINCT dteday), 2) as avg_rentals_per_day,

    -- MÉTRICAS DE CRECIMIENTO (comparar con mes anterior)
    LAG(SUM(cnt)) OVER (ORDER BY year_full, mnth) as prev_month_rentals,
    ROUND((SUM(cnt) - LAG(SUM(cnt)) OVER (ORDER BY year_full, mnth)) * 100.0 /
          NULLIF(LAG(SUM(cnt)) OVER (ORDER BY year_full, mnth), 0), 2) as growth_pct

FROM featured_bikeshare
GROUP BY year_full, mnth
ORDER BY year_full, mnth;


-- ============================================================================
-- VISTA CONSOLIDADA PARA EXPORT
-- ============================================================================

DROP VIEW IF EXISTS analytics_bikeshare;

CREATE VIEW analytics_bikeshare AS
SELECT
    'daily' as aggregation_level,
    date as period_date,
    NULL as week_number,
    month,
    year,
    total_rentals,
    casual_users,
    registered_users,
    avg_temp_celsius,
    avg_humidity_pct,
    avg_windspeed_kmh,
    most_common_weather_desc as weather_description,
    is_weekend
FROM analytics_daily

UNION ALL

SELECT
    'weekly' as aggregation_level,
    week_start_date as period_date,
    week_number,
    NULL as month,
    year,
    total_rentals,
    casual_users,
    registered_users,
    avg_temp_celsius,
    avg_humidity_pct,
    avg_windspeed_kmh,
    predominant_season as weather_description,
    NULL as is_weekend
FROM analytics_weekly;


-- ============================================================================
-- VERIFICACIÓN FINAL
-- ============================================================================

SELECT 'analytics_daily' as table_name, COUNT(*) as record_count FROM analytics_daily
UNION ALL
SELECT 'analytics_weekly', COUNT(*) FROM analytics_weekly
UNION ALL
SELECT 'analytics_monthly', COUNT(*) FROM analytics_monthly
UNION ALL
SELECT 'analytics_bikeshare (view)', COUNT(*) FROM analytics_bikeshare;
