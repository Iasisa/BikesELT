-- ============================================================================
-- CAPA RAW (Sin Transformaciones)
-- ============================================================================
-- Este script carga los datos EXACTAMENTE como vienen del CSV
-- NO se hacen transformaciones, limpieza, ni conversiones de tipo
-- Los datos raw permanecen INMUTABLES para auditoría y re-análisis

-- Eliminar tabla si existe (solo para desarrollo)
DROP TABLE IF EXISTS raw_data_bikeshare;

-- Crear tabla raw directamente desde CSV
-- DuckDB infiere tipos automáticamente con read_csv_auto()
CREATE TABLE raw_data_bikeshare AS
SELECT * FROM read_csv_auto('{csv_path}');

-- Verificar carga exitosa
SELECT
    COUNT(*) as total_records,
    MIN(dteday) as min_date,
    MAX(dteday) as max_date,
    SUM(cnt) as total_rentals
FROM raw_data_bikeshare;
