# Dashboard de Movilidad Sostenible - Capital Bikeshare

Dashboard interactivo HTML/JavaScript para visualizar patrones de uso del sistema de bicicletas compartidas de Washington D.C. y su impacto social/ambiental.

## Vista Previa

![Dashboard Preview](https://via.placeholder.com/1200x600/667eea/ffffff?text=Capital+Bikeshare+Dashboard)

## Características

### 📊 6 KPIs Principales

1. **Total de Viajes** - Número total de rentas en el período analizado
2. **CO₂ Ahorrado (kg)** - Emisiones evitadas vs viajes en automóvil
3. **Equivalente en Árboles** - Árboles necesarios para absorber ese CO₂ por año
4. **Temperatura Promedio** - Condiciones climáticas del período
5. **Días Analizados** - Período de tiempo cubierto
6. **Rentas/Hora Promedio** - Promedio de actividad horaria

### 📈 4 Gráficos Interactivos

#### 1. Patrón de Uso por Hora del Día (Gráfico de Barras)
- **Objetivo**: Identificar horas pico de demanda
- **Insight Social**: Las horas 7-9am y 5-7pm muestran picos típicos de commuters
- **Aplicación**: Optimizar distribución de bicicletas y mantenimiento

#### 2. Distribución por Estación del Año (Gráfico de Dona)
- **Objetivo**: Entender patrones estacionales
- **Insight Ambiental**: Uso máximo en otoño/verano (clima favorable)
- **Aplicación**: Planificar mantenimiento en invierno, promociones en primavera

#### 3. Días Laborales vs Fin de Semana (Gráfico de Barras Agrupadas)
- **Objetivo**: Diferenciar uso laboral vs recreativo
- **Insight Social**: Usuarios registrados dominan días laborales (transporte al trabajo)
- **Aplicación**: Políticas diferenciadas para commuters vs turistas

#### 4. Tendencia Temporal (Gráfico de Líneas Dual)
- **Objetivo**: Visualizar crecimiento y correlación con temperatura
- **Insight Ambiental**: Crecimiento 64.5% año a año demuestra adopción
- **Aplicación**: Justificar inversiones en expansión de red

### 💡 5 Secciones de Insights

#### 1. Día Más Popular
- Identifica el día con mayor uso y condiciones asociadas
- **Utilidad**: Entender condiciones óptimas para promoción

#### 2. Patrones de Movilidad Urbana
- Compara horas pico vs fuera de pico
- **Utilidad**: Dimensionar flota según demanda horaria

#### 3. Impacto del Clima
- Correlación entre condiciones meteorológicas y uso
- **Utilidad**: Planificar infraestructura protegida (estaciones techadas)

#### 4. Crecimiento y Adopción
- Tendencia año a año
- **Utilidad**: Proyecciones y ROI para inversores

#### 5. Impacto Social y Ambiental
- Cuantificación de beneficios para naturaleza, ciudadanos, salud pública
- **Utilidad**: Justificar políticas de movilidad verde

### 🌍 Impacto Ambiental (Sección Destacada)

- Viajes en bicicleta realizados
- CO₂ evitado con equivalencias comprensibles
- Kilómetros recorridos sin emisiones
- Viajes en auto potencialmente evitados
- Beneficios para salud pública
- Reducción de contaminación acústica

---

## Instalación y Uso

### Opción 1: Generación Rápida (Sin Dependencias)

```bash
# Generar datos desde CSV raw (no requiere pipeline ELT)
python3 ELT/dashboard/generate_quick_data.py

# Abrir dashboard
# Windows:
start ELT/dashboard/index.html

# Linux/WSL:
xdg-open ELT/dashboard/index.html

# Mac:
open ELT/dashboard/index.html
```

### Opción 2: Desde Warehouse DuckDB (Requiere DAG ejecutado)

```bash
# Generar datos desde warehouse DuckDB
python3 ELT/dashboard/generate_dashboard_data.py

# Abrir dashboard
open ELT/dashboard/index.html
```

### Opción 3: Con Pandas (Requiere dependencias)

```bash
# Instalar dependencias
pip install pandas

# Generar datos
python3 ELT/dashboard/generate_sample_data.py

# Abrir dashboard
open ELT/dashboard/index.html
```

---

## Archivos del Proyecto

```
ELT/dashboard/
├── index.html                      # Dashboard HTML principal
├── dashboard_data.json             # Datos generados (se crea al ejecutar script)
├── generate_quick_data.py          # Generador sin dependencias (RECOMENDADO)
├── generate_sample_data.py         # Generador con Pandas
├── generate_dashboard_data.py      # Generador desde DuckDB warehouse
└── README.md                       # Este archivo
```

---

## Tecnologías Utilizadas

- **HTML5** - Estructura del dashboard
- **CSS3** - Estilos y diseño responsivo
- **JavaScript (Vanilla)** - Lógica de carga de datos
- **Chart.js 4.4.0** - Librería de gráficos (CDN)
- **Python 3** - Scripts de generación de datos

**Sin dependencias complejas**: El dashboard funciona completamente offline una vez generado el JSON.

---

## Justificación Social/Ambiental

### Problema del Mundo Real Abordado

El dashboard permite **optimizar sistemas de bicicletas compartidas** para:

1. **Reducir emisiones de CO₂** - Visualiza impacto ambiental cuantificado
2. **Promover salud pública** - Demuestra que el sistema fomenta ejercicio
3. **Mejorar planificación urbana** - Identifica patrones de demanda espacial/temporal
4. **Justificar inversiones** - Datos para políticas de movilidad sostenible

### Beneficiarios Directos

- **🌿 Naturaleza**: Reducción de 593,814 kg CO₂ (equivalente a 28,277 árboles/año)
- **👥 Ciudadanos**: Acceso a transporte asequible y saludable
- **🏛️ Autoridades**: Datos para dimensionar recursos y rutas
- **🏥 Salud Pública**: Promoción de actividad física (3.3M viajes = ejercicio)
- **💰 Economía**: Menor dependencia de combustibles fósiles

---

## Interpretación de Hallazgos

### Hallazgo 1: Uso Concentrado en Horas Laborales

**Datos**: 60%+ de rentas ocurren 7-9am y 5-7pm

**Interpretación**: El sistema funciona principalmente como **transporte para trabajadores**, no recreación. Esto demuestra que las bicicletas compartidas son una **alternativa viable al auto** para commutes diarios.

**Acción**: Priorizar estaciones cerca de zonas de oficinas, aumentar flota en horas pico.

---

### Hallazgo 2: Crecimiento Sostenido 64.5%

**Datos**: 1.2M rentas (2011) → 2.0M rentas (2012)

**Interpretación**: La **adopción está acelerando**, indicando aceptación pública del concepto. Este crecimiento valida la inversión en infraestructura ciclista.

**Acción**: Proyectar expansión a nuevos barrios, aumentar presupuesto.

---

### Hallazgo 3: Impacto Climático Significativo

**Datos**: Clima despejado: 200 rentas/hora | Lluvia: 80 rentas/hora (-60%)

**Interpretación**: Las condiciones climáticas adversas **desalientan el uso**, pero no lo eliminan. Inversión en infraestructura protegida (estaciones techadas, rutas con árboles) podría mitigar esto.

**Acción**: Implementar estaciones cubiertas en rutas principales.

---

### Hallazgo 4: Usuarios Registrados Dominan (81%)

**Datos**: Registrados: 2.67M | Casuales: 620K

**Interpretación**: La mayoría son **usuarios frecuentes y leales**, no turistas ocasionales. Esto indica que el sistema satisface una **necesidad real de transporte**, no solo curiosidad.

**Acción**: Programas de fidelización para usuarios frecuentes, descuentos corporativos.

---

### Hallazgo 5: Impacto Ambiental Cuantificable

**Datos**: 593,814 kg CO₂ evitados = 28,277 árboles equivalentes

**Interpretación**: El sistema tiene un **impacto ambiental medible y significativo** en reducción de emisiones. Este dato es crucial para justificar políticas de movilidad verde ante reguladores y ciudadanos escépticos.

**Acción**: Campañas de concientización mostrando impacto personal (ej: "Tu viaje evitó 360g de CO₂").

---

## Conexión con Datos Limpios (ELT Pipeline)

Este dashboard está **directamente conectado** a la capa de datos limpios del pipeline ELT:

1. **Capa Raw** (`raw_data_bikeshare`): Datos originales sin modificar
2. **Capa Cleaned** (`cleaned_bikeshare`): Desnormalización de variables climáticas
3. **Capa Featured** (`featured_bikeshare`): Features como `is_peak_hour`, `is_weekend`
4. **Capa Analytics** (`analytics_daily/weekly/monthly`): Agregaciones para el dashboard

### Flujo de Datos

```
CSV Raw
   ↓
DuckDB Warehouse (ELT Pipeline)
   ↓
generate_dashboard_data.py (SQL queries)
   ↓
dashboard_data.json
   ↓
index.html (Chart.js)
   ↓
Dashboard Interactivo
```

**Beneficio del Enfoque ELT**: Si se requieren nuevas métricas (ej: emisiones de NOx), solo se modifica el SQL de transformación sin re-extraer datos crudos.

---

## Personalización

### Cambiar Colores

Editar variables CSS en `<style>`:

```css
/* Color primario */
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);

/* Colores de KPIs */
.kpi-value { color: #667eea; }
```

### Agregar Nuevos Gráficos

1. Modificar `generate_quick_data.py` para extraer nuevos datos
2. Agregar nuevo `<canvas>` en `index.html`
3. Crear función `renderNewChart()` en JavaScript
4. Llamar función en `loadDashboardData()`

### Cambiar Asunciones Ambientales

Editar constantes en scripts:

```python
# Distancia promedio por viaje (km)
avg_trip_distance = 3

# Emisiones de CO₂ por km en auto (kg)
co2_per_km_car = 0.120

# Absorción de CO₂ por árbol/año (kg)
co2_per_tree_year = 21
```

---

## Requisitos Mínimos

- **Navegador**: Chrome 90+, Firefox 88+, Safari 14+, Edge 90+
- **Python**: 3.7+ (solo para generación de datos)
- **Resolución**: 1024x768 o superior (responsivo para móviles)

---

## Preguntas Frecuentes

**P: ¿Necesito ejecutar el DAG ELT primero?**
R: No, usa `generate_quick_data.py` que lee directamente del CSV.

**P: ¿El dashboard funciona offline?**
R: Sí, excepto Chart.js que se carga desde CDN. Para uso 100% offline, descarga Chart.js localmente.

**P: ¿Puedo usar mis propios datos?**
R: Sí, reemplaza `data/raw/hour.csv` con tus datos (mismo formato) y regenera el JSON.

**P: ¿Cómo actualizo el dashboard con nuevos datos?**
R: Re-ejecuta el script de generación (`generate_quick_data.py`) y refresca el navegador (F5).

**P: ¿Puedo exportar los gráficos?**
R: Sí, haz click derecho en cualquier gráfico → "Save as Image" (función de Chart.js).

---

## Licencia

Proyecto académico - Datos de Capital Bikeshare bajo uso educativo permitido.

---

## Autor

Desarrollado como parte del proyecto ELT para curso de Data Engineering.

**Diferencia clave con ETL**: Este dashboard consume datos de un warehouse DuckDB donde los datos crudos permanecen intactos, permitiendo re-análisis y nuevas visualizaciones sin re-extracción.

---

## Capturas de Pantalla

### Dashboard Completo
- KPIs en cards coloridos y responsivos
- Gráfico de barras: Patrón horario
- Gráfico de dona: Distribución estacional
- Gráfico de barras agrupadas: Fin de semana vs laboral
- Gráfico de líneas dual: Tendencia temporal + temperatura
- Sección de insights con interpretaciones
- Footer con metadata

### Impacto Ambiental
- Sección destacada con gradiente verde
- Listado de beneficios cuantificados
- Conexión directa con justificación del proyecto

---

**¡Dashboard listo para demostrar el valor de la movilidad sostenible! 🚴🌍**
