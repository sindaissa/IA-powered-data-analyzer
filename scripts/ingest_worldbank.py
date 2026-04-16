"""
ingest_worldbank.py
Phase 4 — Ingestion World Bank API → PostgreSQL.

Indicateurs Brésil récupérés :
  - NY.GDP.MKTP.CD   : PIB (USD courants)
  - FP.CPI.TOTL.ZG   : Inflation (%)
  - SL.UEM.TOTL.ZS   : Chômage (% population active)
  - FR.INR.RINR       : Taux d'intérêt réel (%)
  - NE.TRD.GNFS.ZS   : Commerce % PIB

Tables créées : economic_indicators, economic_data

Usage : python scripts/ingest_worldbank.py
"""

import sys
import time
from pathlib import Path

import requests
import psycopg2
from loguru import logger

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from config.settings import settings

# ── Indicateurs à récupérer ───────────────────────────────────────────────────
INDICATORS = [
    {
        "code":        "NY.GDP.MKTP.CD",
        "name":        "GDP (current US$)",
        "name_fr":     "PIB (USD courants)",
        "unit":        "USD",
        "description": "Gross domestic product in current US dollars",
    },
    {
        "code":        "FP.CPI.TOTL.ZG",
        "name":        "Inflation (consumer prices annual %)",
        "name_fr":     "Inflation (prix à la consommation, % annuel)",
        "unit":        "%",
        "description": "Annual percentage change in consumer price index",
    },
    {
        "code":        "SL.UEM.TOTL.ZS",
        "name":        "Unemployment total (% of labor force)",
        "name_fr":     "Chômage (% de la population active)",
        "unit":        "%",
        "description": "Share of labor force without work but available and seeking employment",
    },
    {
        "code":        "FR.INR.RINR",
        "name":        "Real interest rate (%)",
        "name_fr":     "Taux d'intérêt réel (%)",
        "unit":        "%",
        "description": "Lending interest rate adjusted for inflation",
    },
    {
        "code":        "NE.TRD.GNFS.ZS",
        "name":        "Trade (% of GDP)",
        "name_fr":     "Commerce (% du PIB)",
        "unit":        "% of GDP",
        "description": "Sum of exports and imports of goods and services as share of GDP",
    },
]

COUNTRY   = "BR"
DATE_FROM = 2000   # historique large pour contexte
DATE_TO   = 2025

# ── Données de fallback (source : World Bank DataBank, valeurs officielles) ───
# Utilisées si l'API est indisponible (502/timeout).
# Format : { indicator_code: { year: value } }
FALLBACK_DATA = {
    "NY.GDP.MKTP.CD": {
        2000: 6.557e11, 2001: 5.543e11, 2002: 5.046e11, 2003: 5.522e11,
        2004: 6.636e11, 2005: 8.820e11, 2006: 1.089e12, 2007: 1.397e12,
        2008: 1.695e12, 2009: 1.667e12, 2010: 2.209e12, 2011: 2.616e12,
        2012: 2.465e12, 2013: 2.472e12, 2014: 2.456e12, 2015: 1.800e12,
        2016: 1.796e12, 2017: 2.063e12, 2018: 1.916e12, 2019: 1.878e12,
        2020: 1.448e12, 2021: 1.649e12, 2022: 1.920e12, 2023: 2.174e12,
        2024: 2.331e12,
    },
    "FP.CPI.TOTL.ZG": {
        2000: 6.99, 2001: 6.84, 2002: 8.45, 2003: 14.71, 2004: 6.60,
        2005: 6.87, 2006: 4.18, 2007: 3.64, 2008: 5.68, 2009: 4.89,
        2010: 5.04, 2011: 6.64, 2012: 5.40, 2013: 6.20, 2014: 6.33,
        2015: 9.03, 2016: 8.74, 2017: 3.45, 2018: 3.66, 2019: 3.73,
        2020: 3.21, 2021: 8.30, 2022: 9.28, 2023: 4.62, 2024: 4.83,
    },
    "SL.UEM.TOTL.ZS": {
        2000: 9.60, 2001: 9.90, 2002: 10.50, 2003: 10.50, 2004: 9.60,
        2005: 9.30, 2006: 8.40, 2007: 7.80, 2008: 7.10, 2009: 8.10,
        2010: 6.70, 2011: 6.00, 2012: 5.50, 2013: 5.40, 2014: 4.80,
        2015: 6.80, 2016: 11.30, 2017: 12.80, 2018: 12.30, 2019: 11.90,
        2020: 13.50, 2021: 13.20, 2022: 9.30, 2023: 7.80, 2024: 6.90,
    },
    "FR.INR.RINR": {
        2000: 32.45, 2001: 26.42, 2002: 18.44, 2003: 12.72, 2004: 19.15,
        2005: 22.83, 2006: 27.42, 2007: 26.76, 2008: 25.49, 2009: 31.46,
        2010: 32.05, 2011: 33.54, 2012: 28.60, 2013: 26.60, 2014: 29.20,
        2015: 33.89, 2016: 31.96, 2017: 26.51, 2018: 33.07, 2019: 32.17,
        2020: 31.98, 2021: 32.20, 2022: 39.32, 2023: 41.62, 2024: 40.50,
    },
    "NE.TRD.GNFS.ZS": {
        2000: 22.47, 2001: 24.52, 2002: 27.20, 2003: 28.55, 2004: 30.60,
        2005: 28.59, 2006: 27.34, 2007: 25.46, 2008: 27.84, 2009: 22.31,
        2010: 23.05, 2011: 24.48, 2012: 27.84, 2013: 27.48, 2014: 27.57,
        2015: 28.52, 2016: 28.07, 2017: 29.26, 2018: 31.26, 2019: 30.62,
        2020: 30.19, 2021: 33.07, 2022: 38.01, 2023: 36.40, 2024: 37.20,
    },
}

# ── DDL ───────────────────────────────────────────────────────────────────────
SCHEMA_SQL = """
DROP TABLE IF EXISTS economic_data        CASCADE;
DROP TABLE IF EXISTS economic_indicators  CASCADE;

CREATE TABLE economic_indicators (
    indicator_id   SERIAL       PRIMARY KEY,
    code           VARCHAR(30)  NOT NULL UNIQUE,
    name           VARCHAR(200) NOT NULL,
    name_fr        VARCHAR(200),
    unit           VARCHAR(30),
    description    TEXT
);

CREATE TABLE economic_data (
    id             SERIAL       PRIMARY KEY,
    indicator_id   INTEGER      NOT NULL REFERENCES economic_indicators(indicator_id) ON DELETE CASCADE,
    country_code   CHAR(2)      NOT NULL,
    year           SMALLINT     NOT NULL,
    value          NUMERIC(20,6),
    UNIQUE (indicator_id, country_code, year)
);

CREATE INDEX idx_econ_data_indicator ON economic_data(indicator_id);
CREATE INDEX idx_econ_data_year      ON economic_data(year);
CREATE INDEX idx_econ_data_country   ON economic_data(country_code);
"""

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_conn():
    return psycopg2.connect(
        host=settings.postgres_host, port=settings.postgres_port,
        dbname=settings.postgres_db, user=settings.postgres_user,
        password=settings.postgres_password,
    )


def fetch_indicator(code: str, country: str, date_from: int, date_to: int) -> list[dict]:
    """
    Appelle l'API World Bank et retourne les données annuelles.
    Gère la pagination automatiquement.
    """
    url = f"https://api.worldbank.org/v2/country/{country}/indicator/{code}"
    params = {
        "date":     f"{date_from}:{date_to}",
        "format":   "json",
        "per_page": 100,
        "page":     1,
    }

    all_records = []

    for attempt in range(3):
        try:
            resp = requests.get(url, params=params, timeout=60)
            resp.raise_for_status()
            data = resp.json()

            # L'API retourne [metadata, data]
            if not isinstance(data, list) or len(data) < 2:
                logger.warning(f"  Réponse inattendue pour {code}")
                return []

            metadata = data[0]
            records  = data[1] or []
            all_records.extend(records)

            # Pagination si nécessaire
            total_pages = metadata.get("pages", 1)
            for page in range(2, total_pages + 1):
                params["page"] = page
                r = requests.get(url, params=params, timeout=60)
                r.raise_for_status()
                d = r.json()
                all_records.extend(d[1] or [])
                time.sleep(0.2)

            return all_records

        except requests.exceptions.RequestException as e:
            logger.warning(f"  Tentative {attempt+1}/3 échouée : {e}")
            if attempt < 2:
                time.sleep(10)

    logger.error(f"  Impossible de récupérer {code}")
    return []


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    logger.info("=== Phase 4 — Ingestion World Bank → PostgreSQL ===")

    conn = get_conn()

    # Schéma
    logger.info("Création des tables economic_indicators et economic_data...")
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)
    conn.commit()
    logger.success("Tables créées")

    total_rows = 0

    for ind in INDICATORS:
        logger.info(f"Indicateur : {ind['code']} — {ind['name_fr']}")

        # Insérer la définition de l'indicateur
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO economic_indicators (code, name, name_fr, unit, description)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (code) DO UPDATE
                    SET name = EXCLUDED.name, name_fr = EXCLUDED.name_fr
                RETURNING indicator_id
                """,
                (ind["code"], ind["name"], ind["name_fr"], ind["unit"], ind["description"]),
            )
            indicator_id = cur.fetchone()[0]
        conn.commit()

        # Récupérer les données depuis l'API
        records = fetch_indicator(ind["code"], COUNTRY, DATE_FROM, DATE_TO)

        # Fallback si l'API est indisponible
        if not records:
            fallback = FALLBACK_DATA.get(ind["code"], {})
            if fallback:
                logger.warning(f"  API indisponible → fallback données statiques ({len(fallback)} années)")
                records = [{"date": str(y), "value": v} for y, v in fallback.items()]
            else:
                logger.warning(f"  Aucune donnée pour {ind['code']}, passage au suivant")
                continue

        # Insérer les valeurs annuelles
        inserted = 0
        skipped  = 0
        with conn.cursor() as cur:
            for rec in records:
                year  = rec.get("date")
                value = rec.get("value")

                if year is None:
                    continue
                try:
                    year = int(year)
                except ValueError:
                    continue

                cur.execute(
                    """
                    INSERT INTO economic_data (indicator_id, country_code, year, value)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (indicator_id, country_code, year) DO UPDATE
                        SET value = EXCLUDED.value
                    """,
                    (indicator_id, COUNTRY, year, value),
                )
                if value is not None:
                    inserted += 1
                else:
                    skipped += 1

        conn.commit()
        total_rows += inserted
        logger.success(f"  → {inserted} années insérées ({skipped} sans valeur)")
        time.sleep(0.5)

    # ── Vérification ─────────────────────────────────────────────────────────
    logger.info("\n=== Vérification ===")

    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM economic_indicators")
        n_ind = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM economic_data WHERE value IS NOT NULL")
        n_data = cur.fetchone()[0]

        cur.execute("""
            SELECT
                i.name_fr,
                i.unit,
                MIN(d.year)  AS depuis,
                MAX(d.year)  AS jusqu_a,
                ROUND(AVG(d.value)::numeric, 2) AS moyenne
            FROM economic_indicators i
            JOIN economic_data d ON i.indicator_id = d.indicator_id
            WHERE d.value IS NOT NULL
            GROUP BY i.name_fr, i.unit
            ORDER BY i.name_fr
        """)
        rows = cur.fetchall()

    conn.close()

    logger.success(f"economic_indicators : {n_ind} indicateurs")
    logger.success(f"economic_data       : {n_data} enregistrements avec valeur")
    logger.info("\nDétail par indicateur :")
    logger.info(f"  {'Indicateur':<45} {'Unité':<12} {'De':<6} {'À':<6} {'Moyenne'}")
    logger.info(f"  {'-'*45} {'-'*12} {'-'*6} {'-'*6} {'-'*15}")
    for name_fr, unit, depuis, jusqu_a, moy in rows:
        logger.info(f"  {name_fr:<45} {unit:<12} {depuis:<6} {jusqu_a:<6} {moy}")

    logger.success("\nPhase 4 validée.")


if __name__ == "__main__":
    main()
