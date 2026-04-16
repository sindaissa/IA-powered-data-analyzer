"""
ingest_olist.py
Phase 2 — Ingestion des 9 CSV Olist dans PostgreSQL.

Actions :
  1. Créer le schéma SQL (DROP + CREATE pour idempotence)
  2. Lire chaque CSV
  3. Décaler toutes les dates +7 ans
  4. Insérer dans PostgreSQL (COPY via psycopg2 pour la performance)
  5. Vérifier (COUNT + sample par table)

Usage : python scripts/ingest_olist.py
"""

import sys
import os
from pathlib import Path
from io import StringIO
from datetime import timedelta

import pandas as pd
import psycopg2
from psycopg2 import sql
from loguru import logger

# ── Chemin racine du projet ──────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from config.settings import settings

# ── Dossier contenant les CSV ────────────────────────────────────────────────
DATA_DIR = ROOT / "data" / "csv"

# ── Décalage temporel ────────────────────────────────────────────────────────
DATE_SHIFT = timedelta(days=7 * 365 + 2)  # +7 ans (avec 2 jours pour les années bissextiles)

# ── Colonnes datetime par fichier ────────────────────────────────────────────
DATE_COLUMNS = {
    "olist_orders_dataset.csv": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "olist_order_items_dataset.csv": ["shipping_limit_date"],
    "olist_order_reviews_dataset.csv": [
        "review_creation_date",
        "review_answer_timestamp",
    ],
}

# ── DDL — schéma SQL ─────────────────────────────────────────────────────────
SCHEMA_SQL = """
-- Nettoyage (idempotent)
DROP TABLE IF EXISTS order_reviews      CASCADE;
DROP TABLE IF EXISTS order_payments     CASCADE;
DROP TABLE IF EXISTS order_items        CASCADE;
DROP TABLE IF EXISTS orders             CASCADE;
DROP TABLE IF EXISTS products           CASCADE;
DROP TABLE IF EXISTS category_translation CASCADE;
DROP TABLE IF EXISTS sellers            CASCADE;
DROP TABLE IF EXISTS customers          CASCADE;
DROP TABLE IF EXISTS geolocation        CASCADE;

-- Géolocalisation (table de référence, pas de FK entrante)
CREATE TABLE geolocation (
    geolocation_zip_code_prefix  VARCHAR(10)   NOT NULL,
    geolocation_lat              DOUBLE PRECISION,
    geolocation_lng              DOUBLE PRECISION,
    geolocation_city             VARCHAR(120),
    geolocation_state            CHAR(2)
);
CREATE INDEX idx_geo_zip ON geolocation(geolocation_zip_code_prefix);

-- Traductions catégories
CREATE TABLE category_translation (
    product_category_name         VARCHAR(120) PRIMARY KEY,
    product_category_name_english VARCHAR(120)
);

-- Vendeurs
CREATE TABLE sellers (
    seller_id               VARCHAR(40)  PRIMARY KEY,
    seller_zip_code_prefix  VARCHAR(10),
    seller_city             VARCHAR(120),
    seller_state            CHAR(2)
);

-- Clients
CREATE TABLE customers (
    customer_id              VARCHAR(40)  PRIMARY KEY,
    customer_unique_id       VARCHAR(40),
    customer_zip_code_prefix VARCHAR(10),
    customer_city            VARCHAR(120),
    customer_state           CHAR(2)
);
CREATE INDEX idx_customers_unique ON customers(customer_unique_id);

-- Produits
CREATE TABLE products (
    product_id                   VARCHAR(40)  PRIMARY KEY,
    product_category_name        VARCHAR(120),
    product_name_lenght          INTEGER,
    product_description_lenght   INTEGER,
    product_photos_qty           INTEGER,
    product_weight_g             NUMERIC(10,2),
    product_length_cm            NUMERIC(8,2),
    product_height_cm            NUMERIC(8,2),
    product_width_cm             NUMERIC(8,2),
    FOREIGN KEY (product_category_name)
        REFERENCES category_translation(product_category_name)
        ON DELETE SET NULL
);

-- Commandes
CREATE TABLE orders (
    order_id                        VARCHAR(40)  PRIMARY KEY,
    customer_id                     VARCHAR(40)  NOT NULL,
    order_status                    VARCHAR(20),
    order_purchase_timestamp        TIMESTAMP,
    order_approved_at               TIMESTAMP,
    order_delivered_carrier_date    TIMESTAMP,
    order_delivered_customer_date   TIMESTAMP,
    order_estimated_delivery_date   TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
);
CREATE INDEX idx_orders_customer  ON orders(customer_id);
CREATE INDEX idx_orders_status    ON orders(order_status);
CREATE INDEX idx_orders_purchase  ON orders(order_purchase_timestamp);

-- Items de commande
CREATE TABLE order_items (
    order_id             VARCHAR(40)   NOT NULL,
    order_item_id        INTEGER       NOT NULL,
    product_id           VARCHAR(40),
    seller_id            VARCHAR(40),
    shipping_limit_date  TIMESTAMP,
    price                NUMERIC(10,2),
    freight_value        NUMERIC(10,2),
    PRIMARY KEY (order_id, order_item_id),
    FOREIGN KEY (order_id)   REFERENCES orders(order_id)   ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE SET NULL,
    FOREIGN KEY (seller_id)  REFERENCES sellers(seller_id)  ON DELETE SET NULL
);
CREATE INDEX idx_items_product ON order_items(product_id);
CREATE INDEX idx_items_seller  ON order_items(seller_id);

-- Paiements
CREATE TABLE order_payments (
    order_id              VARCHAR(40)  NOT NULL,
    payment_sequential    INTEGER      NOT NULL,
    payment_type          VARCHAR(30),
    payment_installments  INTEGER,
    payment_value         NUMERIC(10,2),
    PRIMARY KEY (order_id, payment_sequential),
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
);

-- Reviews
CREATE TABLE order_reviews (
    review_id               VARCHAR(40)  NOT NULL,
    order_id                VARCHAR(40)  NOT NULL,
    review_score            SMALLINT,
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    TIMESTAMP,
    review_answer_timestamp TIMESTAMP,
    PRIMARY KEY (review_id, order_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
);
CREATE INDEX idx_reviews_score ON order_reviews(review_score);
CREATE INDEX idx_reviews_date  ON order_reviews(review_creation_date);
"""

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_connection():
    return psycopg2.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password,
    )


def shift_dates(df: pd.DataFrame, date_cols: list[str]) -> pd.DataFrame:
    """Décale les colonnes datetime de DATE_SHIFT (+7 ans)."""
    for col in date_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce") + DATE_SHIFT
    return df


def df_to_postgres(conn, df: pd.DataFrame, table: str):
    """
    Insère un DataFrame dans PostgreSQL via COPY (beaucoup plus rapide que INSERT).
    Remplace NaN par NULL.
    """
    buffer = StringIO()
    df.to_csv(buffer, index=False, header=False, na_rep="\\N")
    buffer.seek(0)

    with conn.cursor() as cur:
        cur.copy_expert(
            f"COPY {table} FROM STDIN WITH CSV NULL '\\N'",
            buffer,
        )
    conn.commit()
    logger.debug(f"  → {len(df)} lignes copiées dans '{table}'")


def verify_table(conn, table: str) -> int:
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        count = cur.fetchone()[0]
    return count


# ── Tables dans l'ordre d'insertion (respect des FK) ─────────────────────────
INGESTION_ORDER = [
    {
        "file": "olist_geolocation_dataset.csv",
        "table": "geolocation",
    },
    {
        "file": "product_category_name_translation.csv",
        "table": "category_translation",
    },
    {
        "file": "olist_sellers_dataset.csv",
        "table": "sellers",
    },
    {
        "file": "olist_customers_dataset.csv",
        "table": "customers",
    },
    {
        "file": "olist_products_dataset.csv",
        "table": "products",
        "pre_process": "clean_products",
    },
    {
        "file": "olist_orders_dataset.csv",
        "table": "orders",
    },
    {
        "file": "olist_order_items_dataset.csv",
        "table": "order_items",
    },
    {
        "file": "olist_order_payments_dataset.csv",
        "table": "order_payments",
    },
    {
        "file": "olist_order_reviews_dataset.csv",
        "table": "order_reviews",
    },
]


def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    """
    - Catégories inconnues → NULL (respect de la FK)
    - Colonnes entières avec NaN (stockées comme float) → Int64 nullable
    """
    # FK catégories
    cat_file = DATA_DIR / "product_category_name_translation.csv"
    valid_cats = set(pd.read_csv(cat_file)["product_category_name"].dropna())
    df["product_category_name"] = df["product_category_name"].apply(
        lambda x: x if x in valid_cats else None
    )

    # Colonnes int avec valeurs manquantes — Pandas les lit en float (ex: 40.0)
    int_cols = [
        "product_name_lenght",
        "product_description_lenght",
        "product_photos_qty",
    ]
    for col in int_cols:
        if col in df.columns:
            df[col] = pd.array(
                df[col].where(df[col].notna(), other=pd.NA),
                dtype=pd.Int64Dtype(),
            )
    return df


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    logger.info("=== Phase 2 — Ingestion Olist → PostgreSQL ===")

    conn = get_connection()
    logger.success("Connexion PostgreSQL OK")

    # 1. Créer le schéma
    logger.info("Création du schéma SQL...")
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)
    conn.commit()
    logger.success("Schéma créé (9 tables)")

    # 2. Insérer les données
    for item in INGESTION_ORDER:
        csv_file = DATA_DIR / item["file"]
        table    = item["table"]
        logger.info(f"Ingestion : {item['file']} → '{table}'")

        try:
            df = pd.read_csv(csv_file, low_memory=False)

            # Décalage des dates si applicable
            date_cols = DATE_COLUMNS.get(item["file"], [])
            if date_cols:
                df = shift_dates(df, date_cols)
                logger.debug(f"  Dates décalées +7 ans : {date_cols}")

            # Pré-traitements spécifiques
            if item.get("pre_process") == "clean_products":
                df = clean_products(df)

            df_to_postgres(conn, df, table)
            count = verify_table(conn, table)
            logger.success(f"  '{table}' : {count:,} lignes insérées")

        except Exception as e:
            conn.rollback()
            logger.error(f"  ERREUR sur '{table}' : {e}")
            raise

    conn.close()

    # 3. Vérification finale
    logger.info("\n=== Vérification finale ===")
    conn = get_connection()
    tables = [t["table"] for t in INGESTION_ORDER]
    total = 0
    for t in tables:
        c = verify_table(conn, t)
        total += c
        logger.info(f"  {t:<25} {c:>10,} lignes")

    # Vérif cohérence temporelle : min/max des commandes
    with conn.cursor() as cur:
        cur.execute("""
            SELECT
                MIN(order_purchase_timestamp)::date AS min_date,
                MAX(order_purchase_timestamp)::date AS max_date
            FROM orders
            WHERE order_purchase_timestamp IS NOT NULL
        """)
        min_d, max_d = cur.fetchone()

    conn.close()
    logger.success(f"\nTotal : {total:,} lignes insérées dans 9 tables")
    logger.success(f"Plage temporelle des commandes : {min_d} → {max_d}")
    logger.success("Phase 2 validée.")


if __name__ == "__main__":
    main()
