-- ============================================================================
-- TRANSFORMACIÓN 1: LIMPIEZA Y DESNORMALIZACIÓN
-- ============================================================================
-- Este script crea la capa 'cleaned' desde la capa 'raw'
-- - Elimina duplicados
-- - Convierte tipos de datos
-- - Desnormaliza variables climáticas (temp, humedad, viento)
-- - NO modifica raw_data_bikeshare (permanece intacta)

-- Eliminar tabla si existe
DROP TABLE IF EXISTS cleaned_bikeshare;

-- Crear tabla limpia y desnormalizada
CREATE TABLE cleaned_bikeshare AS
SELECT
    -- Columnas originales (IDs y fechas)
    instant,
    CAST(dteday AS DATE) as dteday,

    -- Variables temporales (asegurar tipos correctos)
    CAST(season AS INTEGER) as season,
    CAST(yr AS INTEGER) as yr,
    CAST(mnth AS INTEGER) as mnth,
    CAST(hr AS INTEGER) as hr,
    CAST(holiday AS INTEGER) as holiday,
    CAST(weekday AS INTEGER) as weekday,
    CAST(workingday AS INTEGER) as workingday,
    CAST(weathersit AS INTEGER) as weathersit,

    -- Variables climáticas NORMALIZADAS (mantener originales)
    temp,
    atemp,
    hum,
    windspeed,

    -- DESNORMALIZACIÓN DE VARIABLES CLIMÁTICAS
    -- Temperatura real: temp está normalizada por 41°C
    ROUND(temp * 41, 2) as temp_celsius,

    -- Sensación térmica: atemp normalizada por 50°C
    ROUND(atemp * 50, 2) as atemp_celsius,

    -- Humedad: hum normalizada (0-1) → porcentaje (0-100)
    ROUND(hum * 100, 2) as humidity_pct,

    -- Velocidad del viento: windspeed normalizada por 67 km/h
    ROUND(windspeed * 67, 2) as windspeed_kmh,

    -- Contadores de usuarios (mantener)
    casual,
    registered,
    cnt

FROM raw_data_bikeshare

-- Eliminar duplicados basado en fecha + hora (si existen)
QUALIFY ROW_NUMBER() OVER (PARTITION BY dteday, hr ORDER BY instant) = 1;

-- Verificar resultado
SELECT
    COUNT(*) as cleaned_records,
    COUNT(DISTINCT dteday || '-' || hr) as unique_date_hours,
    MIN(temp_celsius) as min_temp,
    MAX(temp_celsius) as max_temp,
    AVG(humidity_pct) as avg_humidity
FROM cleaned_bikeshare;
