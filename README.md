# 🚕 NYC Taxi Analytics
**Alumno:** Solis Aguilar Carlos Daniel | **Matrícula:** 233429  
**Curso:** Minería de Datos — UPCh 2026A | Proyecto Corte 1

Pipeline completo: datos crudos → warehouse DuckDB → modelos ML → API FastAPI → React frontend.

---

## Dataset

**NYC Yellow Taxi Trip Data — Enero 2023**  
Fuente: [TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)  
Descarga: `yellow_tripdata_2023-01.parquet` (~50MB)

**Preguntas que responde:**
1. **Regresión:** ¿Cuánto costará este viaje? (`fare_amount`)
2. **Clasificación:** ¿Dejará propina generosa (≥20%)? (`tip_generous`)

---

## Requisitos

- Python 3.11+
- Node.js 18+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

---

## Instalación y ejecución

### Paso 1 — Clonar e instalar dependencias Python
```bash
git clone <repo-url>
cd nyc-taxi-analytics
uv sync
```

### Paso 2 — Descargar el dataset
```bash
mkdir -p data
curl -L "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2023-01.parquet" \
     -o data/yellow_tripdata_2023-01.parquet
```

### Paso 3 — Construir el warehouse
```bash
uv run python warehouse/build_warehouse.py
```
Genera `warehouse.duckdb` con esquema estrella: `dim_time`, `dim_location`, `dim_payment`, `fact_trips`.

### Paso 4 — Entrenar los modelos
```bash
uv run python models/train.py
```
Genera `models/saved/regression_model.pkl` y `models/saved/classification_model.pkl`.

### Paso 5 — Arrancar la API
```bash
uv run uvicorn api.main:app --reload
```
API disponible en `http://localhost:8000` | Docs en `http://localhost:8000/docs`

### Paso 6 — Arrancar el frontend
```bash
cd frontend
npm install
npm run dev
```
App disponible en `http://localhost:5173`

---

## Estructura del proyecto

```
nyc-taxi-analytics/
├── README.md
├── AI_USAGE.md
├── pyproject.toml
├── warehouse.duckdb          ← generado en paso 3
├── data/
│   └── yellow_tripdata_2023-01.parquet
├── warehouse/
│   ├── schema.sql            ← CREATE TABLE esquema estrella
│   └── build_warehouse.py   ← limpieza + carga DuckDB
├── models/
│   ├── train.py              ← entrena Ridge + Árbol + Logística
│   └── saved/                ← modelos .pkl serializados
├── api/
│   ├── main.py               ← FastAPI app
│   └── routers/
│       ├── olap.py           ← endpoints OLAP
│       └── predict.py        ← endpoints ML
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── pages/
    │   │   ├── Dashboard.jsx
    │   │   ├── OLAPExplorer.jsx
    │   │   ├── Predictor.jsx
    │   │   └── ModelMetrics.jsx
    │   └── services/api.js
    └── package.json
```

---

## Endpoints de la API

### OLAP
| Endpoint | Descripción |
|---|---|
| `GET /olap/summary` | Métricas generales del warehouse |
| `GET /olap/rollup/borough` | Roll-up: ingresos por borough |
| `GET /olap/drilldown/borough/{borough}` | Drill-down: por hora dentro de un borough |
| `GET /olap/slice/time-of-day/{tod}` | Slice: fija franja horaria |
| `GET /olap/dice?borough=&time_of_day=&payment=` | Dice: sub-cubo multi-dimensión |
| `GET /olap/cube` | CUBE materializado |
| `GET /olap/pivot/revenue` | PIVOT borough × franja horaria |
| `GET /olap/trend/hourly` | Tendencia por hora |

### ML
| Endpoint | Descripción |
|---|---|
| `GET /predict/status` | Estado de los modelos |
| `GET /predict/metrics` | Métricas completas |
| `POST /predict/fare` | Predice fare_amount (Ridge) |
| `POST /predict/tip` | Predice propina generosa (Árbol + Logística) |

---

## Decisiones de diseño

**¿Por qué NYC Taxi?**  
Datos reales con imperfecciones reales (tarifas negativas, distancias cero, coordenadas fuera de NYC). Permite dos preguntas naturales: predecir el costo del viaje (regresión) y si el pasajero dejará buena propina (clasificación).

**¿Por qué Ridge y no Lineal simple?**  
`trip_distance` y `trip_duration_min` tienen alta correlación. Ridge estabiliza los coeficientes ante multicolinealidad con penalización L2.

**¿Por qué solo viajes con tarjeta para clasificación?**  
Los viajes en efectivo siempre tienen `tip_amount=0` en el dataset (la propina no se registra). Incluirlos haría la clasificación trivialmente perfecta — eso sería trampa.

**¿Por qué no accuracy sola?**  
Si el dataset tiene desbalance entre generosos y no-generosos, accuracy engaña. Se usa ROC-AUC como métrica principal.
