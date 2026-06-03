"""
warehouse/build_warehouse.py
Carga el parquet de NYC Taxi, limpia, filtra y construye el warehouse en DuckDB.
Uso: python warehouse/build_warehouse.py
"""

import duckdb
import pandas as pd
import numpy as np
from pathlib import Path

DATA_DIR  = Path(__file__).parent.parent / "data"
DB_PATH   = Path(__file__).parent.parent / "warehouse.duckdb"
PARQUET   = DATA_DIR / "yellow_tripdata_2023-01.parquet"
N_ROWS    = 50_000
SEED      = 42

print("=== Construyendo NYC Taxi Warehouse ===")

# ── 1. Leer parquet ───────────────────────────────────────────────────────────
print(f"Cargando {PARQUET.name}...")
df = pd.read_parquet(PARQUET)
print(f"Filas originales: {len(df):,}")

# ── 2. Limpieza ───────────────────────────────────────────────────────────────
# Renombrar columnas a minúsculas
df.columns = df.columns.str.lower()

# Filtrar filas inválidas
df = df[
    (df['fare_amount']    > 0)   &   # tarifas negativas o cero
    (df['fare_amount']    < 500) &   # outliers extremos
    (df['trip_distance']  > 0)   &   # distancia cero
    (df['trip_distance']  < 100) &   # distancias imposibles
    (df['passenger_count'].between(1, 6)) &
    (df['tpep_pickup_datetime'].notna()) &
    (df['tpep_dropoff_datetime'].notna()) &
    (df['pulocationid'].notna()) &
    (df['dolocationid'].notna())
]
print(f"Filas después de limpieza: {len(df):,}")

# Muestra reproducible
df = df.sample(n=min(N_ROWS, len(df)), random_state=SEED).reset_index(drop=True)
df['trip_key'] = range(1, len(df) + 1)
print(f"Filas en warehouse: {len(df):,}")

# ── 3. Derivar columnas ───────────────────────────────────────────────────────
df['pickup_dt']        = pd.to_datetime(df['tpep_pickup_datetime'])
df['dropoff_dt']       = pd.to_datetime(df['tpep_dropoff_datetime'])
df['trip_duration_min']= (df['dropoff_dt'] - df['pickup_dt']).dt.total_seconds() / 60
df['tip_pct']          = df['tip_amount'] / df['fare_amount']
df['tip_generous']     = (df['tip_pct'] >= 0.20).astype(int)  # propina generosa
df['high_fare']        = (df['fare_amount'] >= 15).astype(int) # target clasificación

# Filtrar duraciones inválidas
df = df[(df['trip_duration_min'] > 0) & (df['trip_duration_min'] < 180)]

# ── 4. dim_time ───────────────────────────────────────────────────────────────
def time_of_day(hour):
    if   0  <= hour < 6:  return "Night"
    elif 6  <= hour < 12: return "Morning"
    elif 12 <= hour < 18: return "Afternoon"
    else:                  return "Evening"

time_data = pd.DataFrame({
    'pickup_hour' : df['pickup_dt'].dt.hour,
    'pickup_day'  : df['pickup_dt'].dt.day,
    'pickup_month': df['pickup_dt'].dt.month,
    'pickup_year' : df['pickup_dt'].dt.year,
    'day_of_week' : df['pickup_dt'].dt.day_name(),
}).drop_duplicates()
time_data['time_of_day'] = time_data['pickup_hour'].apply(time_of_day)
time_data = time_data.reset_index(drop=True)
time_data.insert(0, 'time_key', range(1, len(time_data) + 1))

# Mapear time_key de regreso al df principal
time_merge_cols = ['pickup_hour','pickup_day','pickup_month','pickup_year','day_of_week']
df['pickup_hour']  = df['pickup_dt'].dt.hour
df['pickup_day']   = df['pickup_dt'].dt.day
df['pickup_month'] = df['pickup_dt'].dt.month
df['pickup_year']  = df['pickup_dt'].dt.year
df['day_of_week']  = df['pickup_dt'].dt.day_name()
df = df.merge(time_data[['time_key'] + time_merge_cols], on=time_merge_cols, how='left')

# ── 5. dim_location ───────────────────────────────────────────────────────────
# Tabla de zonas de NYC (simplificada — las más comunes)
zone_map = {
    1:  ("Newark Airport",        "EWR",       "Airports"),
    4:  ("Alphabet City",         "Manhattan", "Yellow Zone"),
    7:  ("Astoria",               "Queens",    "Boro Zone"),
    13: ("Battery Park",          "Manhattan", "Yellow Zone"),
    17: ("Boerum Hill",           "Brooklyn",  "Boro Zone"),
    24: ("Brookhaven",            "Staten Island","Boro Zone"),
    33: ("Canarsie",              "Brooklyn",  "Boro Zone"),
    36: ("Central Park",          "Manhattan", "Yellow Zone"),
    37: ("Chinatown",             "Manhattan", "Yellow Zone"),
    41: ("Co-Op City",            "Bronx",     "Boro Zone"),
    42: ("College Point",         "Queens",    "Boro Zone"),
    43: ("Columbia Street",       "Brooklyn",  "Boro Zone"),
    45: ("Coney Island",          "Brooklyn",  "Boro Zone"),
    48: ("Crown Heights North",   "Brooklyn",  "Boro Zone"),
    50: ("Crown Heights South",   "Brooklyn",  "Boro Zone"),
    68: ("East Chelsea",          "Manhattan", "Yellow Zone"),
    79: ("East Village",          "Manhattan", "Yellow Zone"),
    87: ("Financial District North","Manhattan","Yellow Zone"),
    88: ("Financial District South","Manhattan","Yellow Zone"),
    90: ("Flatbush/Ditmas Park",  "Brooklyn",  "Boro Zone"),
    100:("Garment District",      "Manhattan", "Yellow Zone"),
    107:("Gramercy",              "Manhattan", "Yellow Zone"),
    113:("Greenwich Village North","Manhattan","Yellow Zone"),
    114:("Greenwich Village South","Manhattan","Yellow Zone"),
    116:("Hamilton Heights",      "Manhattan", "Yellow Zone"),
    120:("Harlem North",          "Manhattan", "Yellow Zone"),
    125:("Hell's Kitchen North",  "Manhattan", "Yellow Zone"),
    126:("Hell's Kitchen South",  "Manhattan", "Yellow Zone"),
    132:("JFK Airport",           "Queens",    "Airports"),
    138:("LaGuardia Airport",     "Queens",    "Airports"),
    140:("Lenox Hill East",       "Manhattan", "Yellow Zone"),
    141:("Lenox Hill West",       "Manhattan", "Yellow Zone"),
    142:("Lincoln Square East",   "Manhattan", "Yellow Zone"),
    143:("Lincoln Square West",   "Manhattan", "Yellow Zone"),
    144:("Little Italy/NoLiTa",   "Manhattan", "Yellow Zone"),
    148:("Lower East Side",       "Manhattan", "Yellow Zone"),
    151:("Manhattan Beach",       "Brooklyn",  "Boro Zone"),
    158:("Meatpacking/West Village West","Manhattan","Yellow Zone"),
    161:("Midtown Center",        "Manhattan", "Yellow Zone"),
    162:("Midtown East",          "Manhattan", "Yellow Zone"),
    163:("Midtown North",         "Manhattan", "Yellow Zone"),
    164:("Midtown South",         "Manhattan", "Yellow Zone"),
    166:("Morningside Heights",   "Manhattan", "Yellow Zone"),
    170:("Murray Hill",           "Manhattan", "Yellow Zone"),
    186:("Penn Station/Madison Sq West","Manhattan","Yellow Zone"),
    194:("Riverdale/North Riverdale/Fieldston","Bronx","Boro Zone"),
    202:("Sheepshead Bay",        "Brooklyn",  "Boro Zone"),
    209:("Stuyvesant Heights",    "Brooklyn",  "Boro Zone"),
    211:("Sunnyside",             "Queens",    "Boro Zone"),
    224:("Upper East Side North", "Manhattan", "Yellow Zone"),
    229:("Upper West Side North", "Manhattan", "Yellow Zone"),
    230:("Upper West Side South", "Manhattan", "Yellow Zone"),
    231:("Van Cortlandt Park",    "Bronx",     "Boro Zone"),
    234:("Union Sq",              "Manhattan", "Yellow Zone"),
    236:("Upper East Side South", "Manhattan", "Yellow Zone"),
    237:("Upper West Side North", "Manhattan", "Yellow Zone"),
    238:("Upper West Side South", "Manhattan", "Yellow Zone"),
    239:("Van Nest/Morris Park",  "Bronx",     "Boro Zone"),
    243:("Washington Heights North","Manhattan","Yellow Zone"),
    244:("Washington Heights South","Manhattan","Yellow Zone"),
    246:("West Chelsea/Hudson Yards","Manhattan","Yellow Zone"),
    249:("West Village",          "Manhattan", "Yellow Zone"),
    261:("World Trade Center",    "Manhattan", "Yellow Zone"),
    262:("Yorkville East",        "Manhattan", "Yellow Zone"),
    263:("Yorkville West",        "Manhattan", "Yellow Zone"),
}

all_zone_ids = set(df['pulocationid'].tolist() + df['dolocationid'].tolist())
loc_rows = []
for zid in sorted(all_zone_ids):
    if zid in zone_map:
        name, borough, service = zone_map[zid]
    else:
        name, borough, service = f"Zone {zid}", "Unknown", "Unknown"
    loc_rows.append({'zone_id': zid, 'zone_name': name,
                     'borough': borough, 'service_zone': service})

dim_location = pd.DataFrame(loc_rows)
dim_location.insert(0, 'location_key', range(1, len(dim_location) + 1))
zone_to_key = dict(zip(dim_location['zone_id'], dim_location['location_key']))

df['pickup_loc_key']  = df['pulocationid'].map(zone_to_key)
df['dropoff_loc_key'] = df['dolocationid'].map(zone_to_key)

# ── 6. dim_payment ────────────────────────────────────────────────────────────
payment_map = {1: "Credit card", 2: "Cash", 3: "No charge", 4: "Dispute",
               5: "Unknown", 6: "Voided trip"}
dim_payment = pd.DataFrame([
    {'payment_key': k, 'payment_type': k, 'payment_desc': v}
    for k, v in payment_map.items()
])
df['payment_key'] = df['payment_type'].map({k: k for k in payment_map})
df['payment_key'] = df['payment_key'].fillna(5).astype(int)

# ── 7. fact_trips ─────────────────────────────────────────────────────────────
fact_cols = ['trip_key','time_key','pickup_loc_key','dropoff_loc_key',
             'payment_key','trip_distance','fare_amount','tip_amount',
             'total_amount','passenger_count','trip_duration_min','tip_generous','high_fare']

fact_trips = df[fact_cols].dropna().copy()
fact_trips['passenger_count'] = fact_trips['passenger_count'].astype(int)
fact_trips['tip_generous']    = fact_trips['tip_generous'].astype(int)

print(f"\ndim_time:     {len(time_data)} filas")
print(f"dim_location: {len(dim_location)} filas")
print(f"dim_payment:  {len(dim_payment)} filas")
print(f"fact_trips:   {len(fact_trips)} filas")

# ── 8. Guardar en DuckDB ──────────────────────────────────────────────────────
if DB_PATH.exists():
    DB_PATH.unlink()

con = duckdb.connect(str(DB_PATH))
con.execute(open(Path(__file__).parent / "schema.sql").read())

con.register("time_data_view",     time_data)
con.register("dim_location_view",  dim_location)
con.register("dim_payment_view",   dim_payment)
con.register("fact_trips_view",    fact_trips)

con.execute("INSERT INTO dim_time     SELECT * FROM time_data_view")
con.execute("INSERT INTO dim_location SELECT * FROM dim_location_view")
con.execute("INSERT INTO dim_payment  SELECT * FROM dim_payment_view")
con.execute("INSERT INTO fact_trips   SELECT * FROM fact_trips_view")
# Verificar
for t in ['dim_time','dim_location','dim_payment','fact_trips']:
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t}: {n} filas en DuckDB ✅")

con.close()
print(f"\nWarehouse guardado en: {DB_PATH}")
print("=== Warehouse listo ===")
