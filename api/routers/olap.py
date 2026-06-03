"""
api/routers/olap.py
Endpoints para consultas OLAP sobre el warehouse DuckDB.
"""

import duckdb
from fastapi import APIRouter, HTTPException
from pathlib import Path

router  = APIRouter()
DB_PATH = str(Path(__file__).parent.parent.parent / "warehouse.duckdb")

def get_con():
    return duckdb.connect(DB_PATH, read_only=True)

# ── 1. Resumen general ────────────────────────────────────────────────────────
@router.get("/summary")
def summary():
    """Métricas generales del warehouse."""
    con = get_con()
    result = con.execute("""
        SELECT
            COUNT(*)                          AS total_trips,
            ROUND(AVG(fare_amount), 2)        AS avg_fare,
            ROUND(AVG(trip_distance), 2)      AS avg_distance,
            ROUND(AVG(trip_duration_min), 2)  AS avg_duration_min,
            ROUND(SUM(fare_amount), 2)        AS total_revenue,
            ROUND(AVG(tip_generous) * 100, 1) AS pct_generous_tip
        FROM v_trips
    """).df().to_dict(orient='records')[0]
    con.close()
    return result

# ── 2. Roll-up: ventas por borough ────────────────────────────────────────────
@router.get("/rollup/borough")
def rollup_borough():
    """Roll-up: ingresos totales por borough de origen."""
    con = get_con()
    result = con.execute("""
        SELECT
            pickup_borough,
            COUNT(*)                     AS trips,
            ROUND(SUM(fare_amount), 2)   AS total_revenue,
            ROUND(AVG(fare_amount), 2)   AS avg_fare,
            ROUND(AVG(trip_distance), 2) AS avg_distance
        FROM v_trips
        GROUP BY pickup_borough
        ORDER BY total_revenue DESC
    """).df().to_dict(orient='records')
    con.close()
    return result

# ── 3. Drill-down: por borough y hora ─────────────────────────────────────────
@router.get("/drilldown/borough/{borough}")
def drilldown_borough(borough: str):
    """Drill-down: detalle por hora dentro de un borough."""
    con = get_con()
    try:
        result = con.execute("""
            SELECT
                pickup_hour,
                time_of_day,
                COUNT(*)                     AS trips,
                ROUND(AVG(fare_amount), 2)   AS avg_fare,
                ROUND(SUM(fare_amount), 2)   AS total_revenue
            FROM v_trips
            WHERE pickup_borough = ?
            GROUP BY pickup_hour, time_of_day
            ORDER BY pickup_hour
        """, [borough]).df().to_dict(orient='records')
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    con.close()
    return result

# ── 4. Slice: viajes en un horario específico ─────────────────────────────────
@router.get("/slice/time-of-day/{time_of_day}")
def slice_time(time_of_day: str):
    """Slice: análisis fijando una franja horaria."""
    con = get_con()
    result = con.execute("""
        SELECT
            pickup_borough,
            COUNT(*)                     AS trips,
            ROUND(AVG(fare_amount), 2)   AS avg_fare,
            ROUND(AVG(trip_distance), 2) AS avg_distance,
            ROUND(AVG(tip_generous)*100,1) AS pct_generous_tip
        FROM v_trips
        WHERE time_of_day = ?
        GROUP BY pickup_borough
        ORDER BY trips DESC
    """, [time_of_day]).df().to_dict(orient='records')
    con.close()
    return result

# ── 5. Dice: filtro multi-dimensión ───────────────────────────────────────────
@router.get("/dice")
def dice(borough: str = "Manhattan", time_of_day: str = "Morning", payment: str = "Credit card"):
    """Dice: sub-cubo filtrando borough + franja horaria + método de pago."""
    con = get_con()
    result = con.execute("""
        SELECT
            day_of_week,
            COUNT(*)                       AS trips,
            ROUND(AVG(fare_amount), 2)     AS avg_fare,
            ROUND(AVG(trip_distance), 2)   AS avg_distance,
            ROUND(AVG(tip_generous)*100,1) AS pct_generous_tip
        FROM v_trips
        WHERE pickup_borough = ?
          AND time_of_day    = ?
          AND payment_desc   = ?
        GROUP BY day_of_week
        ORDER BY trips DESC
    """, [borough, time_of_day, payment]).df().to_dict(orient='records')
    con.close()
    return result

# ── 6. CUBE: materialización completa ─────────────────────────────────────────
@router.get("/cube")
def cube():
    """CUBE: materialización por borough, time_of_day y day_of_week."""
    con = get_con()
    result = con.execute("""
        SELECT
            COALESCE(pickup_borough, 'ALL') AS borough,
            COALESCE(time_of_day,    'ALL') AS time_of_day,
            COUNT(*)                        AS trips,
            ROUND(SUM(fare_amount),  2)     AS total_revenue,
            ROUND(AVG(fare_amount),  2)     AS avg_fare
        FROM v_trips
        GROUP BY CUBE(pickup_borough, time_of_day)
        ORDER BY total_revenue DESC
        LIMIT 50
    """).df().to_dict(orient='records')
    con.close()
    return result

# ── 7. Pivot: ingresos por borough × franja horaria ───────────────────────────
@router.get("/pivot/revenue")
def pivot_revenue():
    """Pivot: tabla cruzada borough × franja horaria."""
    con = get_con()
    result = con.execute("""
        PIVOT (
            SELECT pickup_borough, time_of_day,
                   ROUND(AVG(fare_amount), 2) AS avg_fare
            FROM v_trips
            GROUP BY pickup_borough, time_of_day
        )
        ON time_of_day
        USING SUM(avg_fare)
        GROUP BY pickup_borough
    """).df().to_dict(orient='records')
    con.close()
    return result

# ── 8. Tendencia por hora ──────────────────────────────────────────────────────
@router.get("/trend/hourly")
def hourly_trend():
    """Tendencia de viajes y tarifa promedio por hora del día."""
    con = get_con()
    result = con.execute("""
        SELECT
            pickup_hour,
            COUNT(*)                   AS trips,
            ROUND(AVG(fare_amount), 2) AS avg_fare,
            ROUND(AVG(trip_distance),2) AS avg_distance
        FROM v_trips
        GROUP BY pickup_hour
        ORDER BY pickup_hour
    """).df().to_dict(orient='records')
    con.close()
    return result
