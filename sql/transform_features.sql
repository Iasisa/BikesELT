-- ============================================================================
-- TRANSFORMACIÓN 2: FEATURE ENGINEERING
-- ============================================================================
-- Este script crea features analíticas desde la capa 'cleaned'
-- - is_peak_hour: Horas pico de commute (7-9am, 5-7pm)
-- - is_weekend: Fin de semana vs días laborales
-- - season_name: Nombre legible de estación
-- - weather_desc: Descripción del clima
-- - day_name, month_name: Nombres de día y mes

-- Eliminar tabla si existe
DROP TABLE IF EXISTS featured_bikeshare;

-- Crear tabla con features enriquecidas
CREATE TABLE featured_bikeshare AS
SELECT
    -- Todas las columnas de cleaned_bikeshare
    *,

    -- FEATURE 1: Hora Pico (7-9am y 5-7pm)
    CASE
        WHEN hr BETWEEN 7 AND 9 THEN TRUE
        WHEN hr BETWEEN 17 AND 19 THEN TRUE
        ELSE FALSE
    END as is_peak_hour,

    -- FEATURE 2: Fin de Semana
    -- weekday: 0=Sunday, 1=Monday, ..., 6=Saturday
    CASE
        WHEN weekday IN (0, 6) THEN TRUE
        ELSE FALSE
    END as is_weekend,

    -- FEATURE 3: Nombre de Estación
    CASE season
        WHEN 1 THEN 'Spring'
        WHEN 2 THEN 'Summer'
        WHEN 3 THEN 'Fall'
        WHEN 4 THEN 'Winter'
        ELSE 'Unknown'
    END as season_name,

    -- FEATURE 4: Descripción del Clima
    CASE weathersit
        WHEN 1 THEN 'Clear/Partly Cloudy'
        WHEN 2 THEN 'Mist/Cloudy'
        WHEN 3 THEN 'Light Rain/Snow'
        WHEN 4 THEN 'Heavy Rain/Snow'
        ELSE 'Unknown'
    END as weather_desc,

    -- FEATURE 5: Nombre del Día
    CASE weekday
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
        ELSE 'Unknown'
    END as day_name,

    -- FEATURE 6: Nombre del Mes
    CASE mnth
        WHEN 1 THEN 'January'
        WHEN 2 THEN 'February'
        WHEN 3 THEN 'March'
        WHEN 4 THEN 'April'
        WHEN 5 THEN 'May'
        WHEN 6 THEN 'June'
        WHEN 7 THEN 'July'
        WHEN 8 THEN 'August'
        WHEN 9 THEN 'September'
        WHEN 10 THEN 'October'
        WHEN 11 THEN 'November'
        WHEN 12 THEN 'December'
        ELSE 'Unknown'
    END as month_name,

    -- FEATURE 7: Año completo (2011 → 2011, 2012 → 2012)
    2011 + yr as year_full

FROM cleaned_bikeshare;

-- Verificar distribución de features
SELECT
    COUNT(*) as total_records,
    SUM(CASE WHEN is_peak_hour THEN 1 ELSE 0 END) as peak_hour_records,
    SUM(CASE WHEN is_weekend THEN 1 ELSE 0 END) as weekend_records,
    COUNT(DISTINCT season_name) as unique_seasons,
    COUNT(DISTINCT weather_desc) as unique_weather_types
FROM featured_bikeshare;
