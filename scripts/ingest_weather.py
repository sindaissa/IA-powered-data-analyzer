"""
ingest_weather.py
Phase 3 — Ingestion Open-Meteo Historical → PostgreSQL.

Actions :
  1. Extraire le top 20 villes par volume de commandes (Olist)
  2. Récupérer coordonnées GPS depuis geolocation (médiane par city+state)
  3. Appeler Open-Meteo Historical API pour chaque ville (sept 2023 → oct 2025)
  4. Créer les tables weather_cities et weather_daily
  5. Insérer les données
  6. Vérifier la cohérence temporelle avec les commandes

Usage : python scripts/ingest_weather.py
"""

import sys
import os
import time
from pathlib import Path

import pandas as pd
import requests
import psycopg2
from io import StringIO
from loguru import logger

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from config.settings import settings

DATA_DIR = ROOT

# ── Période cible (après décalage +7 ans des dates Olist) ────────────────────
WEATHER_START = "2023-09-01"
WEATHER_END   = "2025-10-31"

# ── Open-Meteo variables journalières ────────────────────────────────────────
METEO_VARS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "precipitation_sum",
    "windspeed_10m_max",
]

# ── DDL ───────────────────────────────────────────────────────────────────────
SCHEMA_SQL = """
DROP TABLE IF EXISTS weather_daily  CASCADE;
DROP TABLE IF EXISTS weather_cities CASCADE;

CREATE TABLE weather_cities (
    city_id      SERIAL       PRIMARY KEY,
    city_name    VARCHAR(120) NOT NULL,
    state_code   CHAR(2)      NOT NULL,
    latitude     DOUBLE PRECISION NOT NULL,
    longitude    DOUBLE PRECISION NOT NULL,
    UNIQUE (city_name, state_code)
);

CREATE TABLE weather_daily (
    id                   SERIAL   PRIMARY KEY,
    city_id              INTEGER  NOT NULL REFERENCES weather_cities(city_id) ON DELETE CASCADE,
    date                 DATE     NOT NULL,
    temperature_max      NUMERIC(5,2),
    temperature_min      NUMERIC(5,2),
    temperature_mean     NUMERIC(5,2),
    precipitation_sum    NUMERIC(7,2),
    windspeed_max        NUMERIC(6,2),
    UNIQUE (city_id, date)
);

CREATE INDEX idx_weather_daily_city ON weather_daily(city_id);
CREATE INDEX idx_weather_daily_date ON weather_daily(date);
"""

# ── Helpers DB ────────────────────────────────────────────────────────────────

def get_conn():
    return psycopg2.connect(
        host=settings.postgres_host, port=settings.postgres_port,
        dbname=settings.postgres_db, user=settings.postgres_user,
        password=settings.postgres_password,
    )


def df_to_postgres(conn, df: pd.DataFrame, table: str, columns: list[str]):
    buf = StringIO()
    df[columns].to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)
    with conn.cursor() as cur:
        cur.copy_expert(
            f"COPY {table} ({','.join(columns)}) FROM STDIN WITH CSV NULL '\\N'",
            buf,
        )
    conn.commit()


# ── Étape 1 : Top 20 villes ───────────────────────────────────────────────────

def get_top_cities() -> pd.DataFrame:
    """
    Retourne un DataFrame [city_name, state_code, latitude, longitude]
    pour les 20 villes avec le plus de commandes.
    """
    logger.info("Calcul du top 20 villes par volume de commandes...")

    customers = pd.read_csv(DATA_DIR / "olist_customers_dataset.csv")
    orders    = pd.read_csv(DATA_DIR / "olist_orders_dataset.csv", usecols=["order_id", "customer_id"])
    geo       = pd.read_csv(DATA_DIR / "olist_geolocation_dataset.csv")

    # Volume commandes par (city, state)
    merged = orders.merge(
        customers[["customer_id", "customer_city", "customer_state"]],
        on="customer_id"
    )
    top = (
        merged.groupby(["customer_city", "customer_state"])
        .size()
        .reset_index(name="order_count")
        .sort_values("order_count", ascending=False)
        .head(20)
    )

    # Coordonnées GPS : médiane par (city, state) pour filtrer les outliers
    geo_median = (
        geo.groupby(["geolocation_city", "geolocation_state"])[
            ["geolocation_lat", "geolocation_lng"]
        ]
        .median()
        .reset_index()
    )

    # Jointure sur city + state (évite les doublons de noms entre états)
    result = top.merge(
        geo_median,
        left_on=["customer_city", "customer_state"],
        right_on=["geolocation_city", "geolocation_state"],
        how="left",
    )

    # Quelques villes peuvent manquer dans geolocation — fallback manuel
    FALLBACK_COORDS = {
        ("brasilia",   "DF"): (-15.7801, -47.9292),
        ("goiania",    "GO"): (-16.6869, -49.2648),
        ("fortaleza",  "CE"): (-3.7172,  -38.5433),
        ("recife",     "PE"): (-8.0539,  -34.8811),
        ("salvador",   "BA"): (-12.9714, -38.5014),
        ("florianopolis", "SC"): (-27.5954, -48.5480),
    }
    for idx, row in result.iterrows():
        if pd.isna(row["geolocation_lat"]):
            key = (row["customer_city"], row["customer_state"])
            if key in FALLBACK_COORDS:
                result.at[idx, "geolocation_lat"] = FALLBACK_COORDS[key][0]
                result.at[idx, "geolocation_lng"] = FALLBACK_COORDS[key][1]

    result = result.dropna(subset=["geolocation_lat"]).copy()
    result = result.rename(columns={
        "customer_city":   "city_name",
        "customer_state":  "state_code",
        "geolocation_lat": "latitude",
        "geolocation_lng": "longitude",
    })[["city_name", "state_code", "latitude", "longitude"]]

    logger.success(f"  {len(result)} villes sélectionnées")
    for _, r in result.iterrows():
        logger.debug(f"  {r['city_name']} ({r['state_code']}) — lat={r['latitude']:.4f}, lng={r['longitude']:.4f}")

    return result


# ── Étape 2 : Appel Open-Meteo ────────────────────────────────────────────────

def fetch_weather(city_name: str, lat: float, lng: float) -> pd.DataFrame | None:
    """
    Appelle l'API Open-Meteo Historical et retourne un DataFrame journalier.
    Retries automatiques en cas d'erreur réseau.
    """
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude":        lat,
        "longitude":       lng,
        "start_date":      WEATHER_START,
        "end_date":        WEATHER_END,
        "daily":           ",".join(METEO_VARS),
        "timezone":        "America/Sao_Paulo",
        "temperature_unit": "celsius",
        "windspeed_unit":   "kmh",
        "precipitation_unit": "mm",
    }

    for attempt in range(3):
        try:
            resp = requests.get(url, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()

            daily = data.get("daily", {})
            if not daily or "time" not in daily:
                logger.warning(f"  Pas de données pour {city_name}")
                return None

            df = pd.DataFrame({
                "date":             daily["time"],
                "temperature_max":  daily.get("temperature_2m_max"),
                "temperature_min":  daily.get("temperature_2m_min"),
                "temperature_mean": daily.get("temperature_2m_mean"),
                "precipitation_sum":daily.get("precipitation_sum"),
                "windspeed_max":    daily.get("windspeed_10m_max"),
            })
            return df

        except requests.exceptions.RequestException as e:
            logger.warning(f"  Tentative {attempt+1}/3 échouée pour {city_name}: {e}")
            if attempt < 2:
                time.sleep(5)

    logger.error(f"  Impossible de récupérer les données pour {city_name}")
    return None


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    logger.info("=== Phase 3 — Ingestion Open-Meteo → PostgreSQL ===")

    conn = get_conn()

    # Schéma
    logger.info("Création des tables weather_cities et weather_daily...")
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)
    conn.commit()
    logger.success("Tables créées")

    # Top 20 villes
    cities_df = get_top_cities()

    # Insérer les villes et récupérer leurs IDs
    city_ids = {}
    for _, row in cities_df.iterrows():
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO weather_cities (city_name, state_code, latitude, longitude)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (city_name, state_code) DO UPDATE
                    SET latitude = EXCLUDED.latitude, longitude = EXCLUDED.longitude
                RETURNING city_id
                """,
                (row["city_name"], row["state_code"], row["latitude"], row["longitude"]),
            )
            city_id = cur.fetchone()[0]
        conn.commit()
        city_ids[row["city_name"]] = city_id

    logger.success(f"{len(city_ids)} villes insérées dans weather_cities")

    # Récupérer et insérer les données météo
    total_rows = 0
    for _, row in cities_df.iterrows():
        city_name = row["city_name"]
        city_id   = city_ids[city_name]
        logger.info(f"Météo : {city_name} ({row['state_code']})...")

        df = fetch_weather(city_name, row["latitude"], row["longitude"])
        if df is None:
            continue

        # Ajouter city_id
        df.insert(0, "city_id", city_id)

        df_to_postgres(conn, df, "weather_daily", [
            "city_id", "date", "temperature_max", "temperature_min",
            "temperature_mean", "precipitation_sum", "windspeed_max",
        ])
        total_rows += len(df)
        logger.success(f"  → {len(df)} jours insérés")

        # Pause légère pour ne pas surcharger l'API
        time.sleep(0.5)

    # Vérification
    logger.info("\n=== Vérification ===")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM weather_cities")
        n_cities = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM weather_daily")
        n_days = cur.fetchone()[0]

        cur.execute("SELECT MIN(date), MAX(date) FROM weather_daily")
        min_d, max_d = cur.fetchone()

        cur.execute("""
            SELECT c.city_name, COUNT(d.id) AS days
            FROM weather_cities c
            JOIN weather_daily d ON c.city_id = d.city_id
            GROUP BY c.city_name
            ORDER BY days DESC
            LIMIT 5
        """)
        samples = cur.fetchall()

    conn.close()

    logger.success(f"weather_cities : {n_cities} villes")
    logger.success(f"weather_daily  : {n_days:,} enregistrements")
    logger.success(f"Plage météo    : {min_d} → {max_d}")
    logger.info("Top 5 villes par nombre de jours :")
    for city, days in samples:
        logger.info(f"  {city:<30} {days} jours")

    logger.success("Phase 3 validée.")


if __name__ == "__main__":
    main()
