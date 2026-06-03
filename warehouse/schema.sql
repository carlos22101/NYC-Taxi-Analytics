-- warehouse/schema.sql
-- Esquema estrella para NYC Taxi Trips
-- Ejecutar con: duckdb warehouse.duckdb < schema.sql

-- ── DIMENSIONES ──────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS dim_time (
    time_key     INTEGER PRIMARY KEY,
    pickup_hour  INTEGER,   -- 0-23
    pickup_day   INTEGER,   -- 1-31
    pickup_month INTEGER,   -- 1-12
    pickup_year  INTEGER,
    day_of_week  VARCHAR,   -- Monday, Tuesday...
    time_of_day  VARCHAR    -- Morning, Afternoon, Evening, Night
);

CREATE TABLE IF NOT EXISTS dim_location (
    location_key  INTEGER PRIMARY KEY,
    zone_id       INTEGER,
    zone_name     VARCHAR,
    borough       VARCHAR,   -- Manhattan, Brooklyn, Queens, Bronx, Staten Island
    service_zone  VARCHAR    -- Yellow Zone, Boro Zone, Airports
);

CREATE TABLE IF NOT EXISTS dim_payment (
    payment_key  INTEGER PRIMARY KEY,
    payment_type INTEGER,
    payment_desc VARCHAR    -- Credit card, Cash, No charge, Dispute
);

-- ── TABLA DE HECHOS ───────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS fact_trips (
    trip_key          INTEGER PRIMARY KEY,
    time_key          INTEGER REFERENCES dim_time(time_key),
    pickup_loc_key    INTEGER REFERENCES dim_location(location_key),
    dropoff_loc_key   INTEGER REFERENCES dim_location(location_key),
    payment_key       INTEGER REFERENCES dim_payment(payment_key),
    -- Medidas
    trip_distance     DECIMAL(8,2),
    fare_amount       DECIMAL(8,2),   -- Target regresión
    tip_amount        DECIMAL(8,2),
    total_amount      DECIMAL(8,2),
    passenger_count   INTEGER,
 trip_duration_min DECIMAL(8,2),
    tip_generous      INTEGER,
    high_fare         INTEGER
);

-- ── VISTA LÓGICA (cubo lógico) ────────────────────────────────────────────────

CREATE OR REPLACE VIEW v_trips AS
SELECT
    t.pickup_hour,
    t.pickup_day,
    t.pickup_month,
    t.pickup_year,
    t.day_of_week,
    t.time_of_day,
    pu.zone_name   AS pickup_zone,
    pu.borough     AS pickup_borough,
    do_.zone_name  AS dropoff_zone,
    do_.borough    AS dropoff_borough,
    p.payment_desc,
    f.trip_distance,
    f.fare_amount,
    f.tip_amount,
    f.total_amount,
    f.passenger_count,
    f.trip_duration_min,
f.tip_generous,
    f.high_fare
FROM fact_trips f
JOIN dim_time     t   ON f.time_key       = t.time_key
JOIN dim_location pu  ON f.pickup_loc_key = pu.location_key
JOIN dim_location do_ ON f.dropoff_loc_key= do_.location_key
JOIN dim_payment  p   ON f.payment_key    = p.payment_key;
