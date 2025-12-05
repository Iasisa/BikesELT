# Inicio Rápido - Pipeline ELT

Esta guía te ayudará a ejecutar el pipeline ELT en menos de 5 minutos.

## Prerequisitos

- Docker y Docker Compose ya instalados (del proyecto ETL principal)
- Airflow corriendo en `http://localhost:8080`

## Paso 1: Instalar DuckDB

### Opción A: Modificar .env (Recomendado)

Edita el archivo `.env` en la raíz del proyecto:

```bash
_PIP_ADDITIONAL_REQUIREMENTS=pandas>=2.1.0 pyarrow>=14.0.0 duckdb>=0.9.0
```

Luego reinicia Airflow:

```bash
docker-compose down
docker-compose up -d
```

### Opción B: Instalación Manual

```bash
docker-compose exec airflow-webserver pip install duckdb
```

## Paso 2: Copiar DAG a Airflow

El DAG ya está en `ELT/dags/bike_sharing_elt.py`. Cópialo a la carpeta `dags/` principal:

```bash
cp ELT/dags/bike_sharing_elt.py dags/
```

O crea un symlink:

```bash
ln -s $PWD/ELT/dags/bike_sharing_elt.py dags/bike_sharing_elt.py
```

## Paso 3: Verificar que el DAG Aparece en Airflow

1. Abre http://localhost:8080
2. Login: `airflow` / `airflow`
3. Busca el DAG `bike_sharing_elt` en la lista
4. Si no aparece, espera 1-2 minutos y refresca

## Paso 4: Ejecutar el DAG

### Ejecución Manual (Recomendado para primera vez)

1. Click en el DAG `bike_sharing_elt`
2. Activa el toggle (switch ON)
3. Click en "Trigger DAG" (botón ▶️)
4. Espera 1-2 minutos

### Ver Progreso

1. Click en "Graph View"
2. Las tareas cambiarán de color:
   - ⚪ Gris: No ejecutado
   - 🔵 Azul: En ejecución
   - 🟢 Verde: Completado
   - 🔴 Rojo: Error

## Paso 5: Verificar Resultados

### Verificar Warehouse DuckDB

```bash
ls -lh ELT/data/warehouse/
# Deberías ver: bikeshare.duckdb
```

### Verificar Exports Parquet

```bash
ls -lh ELT/data/analytics/
# Deberías ver:
# - daily_summary.parquet
# - weekly_summary.parquet
# - monthly_summary.parquet
```

### Ejecutar Script de Verificación

```bash
python3 ELT/verify_warehouse.py
```

Este script mostrará:
- Todas las tablas creadas
- Estadísticas de cada capa (raw, cleaned, featured, analytics)
- Ejemplos de datos
- Insights (día más popular, etc.)

## Paso 6: Explorar el Warehouse (Opcional)

### Desde Python

```python
import duckdb

conn = duckdb.connect('ELT/data/warehouse/bikeshare.duckdb', read_only=True)

# Ver todas las tablas
conn.execute("SHOW TABLES").show()

# Consultar datos raw
conn.execute("SELECT * FROM raw_data_bikeshare LIMIT 10").show()

# Consultar analytics
conn.execute("SELECT * FROM analytics_daily ORDER BY total_rentals DESC LIMIT 10").show()

conn.close()
```

### Desde CLI de DuckDB

```bash
# Instalar DuckDB CLI (si no lo tienes)
wget https://github.com/duckdb/duckdb/releases/download/v0.9.0/duckdb_cli-linux-amd64.zip
unzip duckdb_cli-linux-amd64.zip
./duckdb ELT/data/warehouse/bikeshare.duckdb

# Dentro del CLI
D SHOW TABLES;
D SELECT * FROM analytics_daily LIMIT 5;
D .quit
```

## Troubleshooting

### Error: "No module named 'duckdb'"

```bash
# Verificar instalación
docker-compose exec airflow-webserver pip list | grep duckdb

# Re-instalar
docker-compose exec airflow-webserver pip install duckdb
```

### DAG no aparece en UI

1. Verificar que el archivo está en `dags/`
2. Revisar logs:
   ```bash
   docker-compose logs airflow-scheduler | grep bike_sharing_elt
   ```
3. Refrescar UI (botón circular)
4. Esperar 1-2 minutos

### Tarea falla

1. Click en la tarea (cuadro en Graph View)
2. Click en "Log"
3. Buscar línea con "ERROR"
4. Verificar que `data/raw/hour.csv` existe

### Warehouse no se crea

1. Verificar permisos:
   ```bash
   chmod 755 ELT/data/warehouse/
   ```
2. Verificar que DuckDB está instalado
3. Ver logs de la tarea `load_raw_to_duckdb`

## Próximos Pasos

1. **Leer README.md completo** → Entender arquitectura ELT
2. **Leer ETL_vs_ELT.md** → Comparación con proyecto anterior
3. **Explorar SQL/** → Ver transformaciones SQL
4. **Modificar queries** → Crear tus propias vistas

## Programación Automática

El DAG está configurado para ejecutarse `@daily` a las 00:00.

Para cambiar el schedule, edita `bike_sharing_elt.py`:

```python
schedule_interval='@daily',  # Cambiar a '@hourly', '@weekly', etc.
```

## Datos de Ejemplo

Una vez ejecutado el DAG, tendrás acceso a:

- **raw_data_bikeshare**: 17,379 registros horarios (2011-2012)
- **cleaned_bikeshare**: Datos limpios y desnormalizados
- **featured_bikeshare**: Con features (is_peak_hour, is_weekend, etc.)
- **analytics_daily**: 731 días de datos agregados
- **analytics_weekly**: ~104 semanas
- **analytics_monthly**: 24 meses

## Comandos Útiles

```bash
# Ver estado de Airflow
docker-compose ps

# Ver logs en tiempo real
docker-compose logs -f airflow-scheduler

# Reiniciar scheduler
docker-compose restart airflow-scheduler

# Ejecutar tarea específica (testing)
docker-compose exec airflow-webserver airflow tasks test bike_sharing_elt extract_data 2025-12-05

# Pausar DAG
docker-compose exec airflow-webserver airflow dags pause bike_sharing_elt
```

## Preguntas Frecuentes

**P: ¿Cuánto tarda en ejecutarse?**
R: ~1-2 minutos para el dataset completo (17K registros)

**P: ¿Puedo ejecutar ETL y ELT al mismo tiempo?**
R: Sí, son DAGs independientes

**P: ¿Los datos raw se modifican?**
R: NO. La tabla `raw_data_bikeshare` es inmutable.

**P: ¿Puedo agregar nuevas transformaciones?**
R: Sí, crea nuevos archivos SQL en `ELT/sql/` y agrégalos como tareas en el DAG

**P: ¿Cómo exporto a CSV?**
R: ```sql
   COPY analytics_daily TO 'output.csv' (FORMAT CSV, HEADER)
   ```

## Recursos

- [README.md completo](README.md)
- [Comparación ETL vs ELT](ETL_vs_ELT.md)
- [Documentación DuckDB](https://duckdb.org/docs/)
- [Documentación Airflow](https://airflow.apache.org/docs/)

---

¡Listo! Tu pipeline ELT está funcionando. 🚀
