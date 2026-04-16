"""
ingest_neo4j.py
Phase 5 — Construction du Knowledge Graph dans Neo4j.

Nœuds   : Customer, Order, Product, Category, Seller, City, State,
           WeatherRecord, EconomicIndicator
Relations: PLACED, CONTAINS, SOLD_BY, BELONGS_TO, LOCATED_IN,
           IN_STATE, HAS_WEATHER, HAS_INDICATOR

Stratégie : lecture depuis PostgreSQL → insertion par batch dans Neo4j
            via UNWIND pour la performance.

Usage : python scripts/ingest_neo4j.py
"""

import sys
from pathlib import Path

import psycopg2
import psycopg2.extras
from neo4j import GraphDatabase
from loguru import logger

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from config.settings import settings

BATCH_SIZE = 500

# ── Connexions ────────────────────────────────────────────────────────────────

def get_pg():
    return psycopg2.connect(
        host=settings.postgres_host, port=settings.postgres_port,
        dbname=settings.postgres_db, user=settings.postgres_user,
        password=settings.postgres_password,
    )

def get_neo4j():
    return GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )

# ── Helper batch ──────────────────────────────────────────────────────────────

def run_batch(session, query: str, rows: list[dict], label: str):
    """Exécute une requête Cypher UNWIND par batch."""
    total = len(rows)
    for i in range(0, total, BATCH_SIZE):
        chunk = rows[i:i + BATCH_SIZE]
        session.run(query, rows=chunk)
    logger.success(f"  {label} : {total:,} éléments traités")

# ── Contraintes d'unicité ─────────────────────────────────────────────────────

CONSTRAINTS = [
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:Customer)          REQUIRE n.customer_id      IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:Order)             REQUIRE n.order_id          IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:Product)           REQUIRE n.product_id        IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:Category)          REQUIRE n.name              IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:Seller)            REQUIRE n.seller_id         IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:City)              REQUIRE n.city_key          IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:State)             REQUIRE n.code              IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:WeatherRecord)     REQUIRE n.weather_key       IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:EconomicIndicator) REQUIRE n.code              IS UNIQUE",
    "CREATE CONSTRAINT IF NOT EXISTS FOR (n:Country)           REQUIRE n.code              IS UNIQUE",
]

# ══════════════════════════════════════════════════════════════════════════════
#  NŒUDS
# ══════════════════════════════════════════════════════════════════════════════

def create_states(session, pg_cur):
    pg_cur.execute("""
        SELECT DISTINCT customer_state AS code FROM customers
        UNION
        SELECT DISTINCT seller_state   AS code FROM sellers
    """)
    rows = [{"code": r[0]} for r in pg_cur.fetchall() if r[0]]
    run_batch(session,
        "UNWIND $rows AS r MERGE (:State {code: r.code})",
        rows, "State")

def create_cities(session, pg_cur):
    pg_cur.execute("""
        SELECT DISTINCT
            customer_city || '|' || customer_state AS city_key,
            customer_city AS name,
            customer_state AS state_code
        FROM customers
        UNION
        SELECT DISTINCT
            seller_city || '|' || seller_state,
            seller_city,
            seller_state
        FROM sellers
    """)
    rows = [{"city_key": r[0], "name": r[1], "state_code": r[2]}
            for r in pg_cur.fetchall() if r[0]]
    run_batch(session,
        """UNWIND $rows AS r
           MERGE (c:City {city_key: r.city_key})
           SET c.name = r.name, c.state_code = r.state_code""",
        rows, "City")

def create_categories(session, pg_cur):
    pg_cur.execute("""
        SELECT product_category_name, product_category_name_english
        FROM category_translation
    """)
    rows = [{"name": r[0], "name_en": r[1]} for r in pg_cur.fetchall() if r[0]]
    run_batch(session,
        """UNWIND $rows AS r
           MERGE (c:Category {name: r.name})
           SET c.name_en = r.name_en""",
        rows, "Category")

def create_sellers(session, pg_cur):
    pg_cur.execute("""
        SELECT seller_id, seller_zip_code_prefix, seller_city, seller_state
        FROM sellers
    """)
    rows = [{"seller_id": r[0], "zip": r[1],
             "city": r[2], "state": r[3],
             "city_key": f"{r[2]}|{r[3]}"} for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MERGE (s:Seller {seller_id: r.seller_id})
           SET s.zip_code = r.zip, s.city = r.city, s.state = r.state""",
        rows, "Seller")

def create_products(session, pg_cur):
    pg_cur.execute("""
        SELECT product_id, product_category_name,
               product_weight_g, product_length_cm,
               product_height_cm, product_width_cm
        FROM products
    """)
    rows = [{"product_id": r[0], "category": r[1],
             "weight_g": float(r[2]) if r[2] else None,
             "length_cm": float(r[3]) if r[3] else None,
             "height_cm": float(r[4]) if r[4] else None,
             "width_cm": float(r[5]) if r[5] else None}
            for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MERGE (p:Product {product_id: r.product_id})
           SET p.category = r.category,
               p.weight_g = r.weight_g""",
        rows, "Product")

def create_customers(session, pg_cur):
    pg_cur.execute("""
        SELECT customer_id, customer_unique_id,
               customer_city, customer_state, customer_zip_code_prefix
        FROM customers
    """)
    rows = [{"customer_id": r[0], "unique_id": r[1],
             "city": r[2], "state": r[3], "zip": r[4],
             "city_key": f"{r[2]}|{r[3]}"}
            for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MERGE (c:Customer {customer_id: r.customer_id})
           SET c.unique_id = r.unique_id,
               c.city = r.city, c.state = r.state, c.zip = r.zip""",
        rows, "Customer")

def create_orders(session, pg_cur):
    pg_cur.execute("""
        SELECT order_id, customer_id, order_status,
               order_purchase_timestamp::text,
               order_estimated_delivery_date::text
        FROM orders
    """)
    rows = [{"order_id": r[0], "customer_id": r[1],
             "status": r[2], "purchase_ts": r[3], "estimated_delivery": r[4]}
            for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MERGE (o:Order {order_id: r.order_id})
           SET o.status = r.status,
               o.purchase_timestamp = r.purchase_ts,
               o.estimated_delivery = r.estimated_delivery""",
        rows, "Order")

def create_weather_records(session, pg_cur):
    pg_cur.execute("""
        SELECT wc.city_name, wc.state_code,
               wd.date::text,
               wd.temperature_max, wd.temperature_min, wd.temperature_mean,
               wd.precipitation_sum, wd.windspeed_max
        FROM weather_daily wd
        JOIN weather_cities wc ON wc.city_id = wd.city_id
    """)
    rows = [{
        "weather_key":   f"{r[0]}|{r[1]}|{r[2]}",
        "city_name":     r[0], "state_code": r[1], "date": r[2],
        "temp_max":      float(r[3]) if r[3] else None,
        "temp_min":      float(r[4]) if r[4] else None,
        "temp_mean":     float(r[5]) if r[5] else None,
        "precipitation": float(r[6]) if r[6] else None,
        "windspeed":     float(r[7]) if r[7] else None,
    } for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MERGE (w:WeatherRecord {weather_key: r.weather_key})
           SET w.city_name = r.city_name, w.state_code = r.state_code,
               w.date = r.date,
               w.temp_max = r.temp_max, w.temp_min = r.temp_min,
               w.temp_mean = r.temp_mean,
               w.precipitation = r.precipitation,
               w.windspeed = r.windspeed""",
        rows, "WeatherRecord")

def create_economic_nodes(session, pg_cur):
    # Nœud Country Brésil
    session.run("""
        MERGE (:Country {code: 'BR', name: 'Brazil', name_fr: 'Brésil'})
    """)

    pg_cur.execute("""
        SELECT code, name, name_fr, unit, description
        FROM economic_indicators
    """)
    rows = [{"code": r[0], "name": r[1], "name_fr": r[2],
             "unit": r[3], "description": r[4]}
            for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MERGE (e:EconomicIndicator {code: r.code})
           SET e.name = r.name, e.name_fr = r.name_fr,
               e.unit = r.unit, e.description = r.description""",
        rows, "EconomicIndicator")

# ══════════════════════════════════════════════════════════════════════════════
#  RELATIONS
# ══════════════════════════════════════════════════════════════════════════════

def rel_city_in_state(session, pg_cur):
    pg_cur.execute("""
        SELECT DISTINCT
            customer_city || '|' || customer_state AS city_key,
            customer_state AS state_code
        FROM customers
        UNION
        SELECT DISTINCT
            seller_city || '|' || seller_state,
            seller_state
        FROM sellers
    """)
    rows = [{"city_key": r[0], "state_code": r[1]}
            for r in pg_cur.fetchall() if r[0]]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (c:City {city_key: r.city_key})
           MATCH (s:State {code: r.state_code})
           MERGE (c)-[:IN_STATE]->(s)""",
        rows, "City-IN_STATE->State")

def rel_customer_located_in(session, pg_cur):
    pg_cur.execute("""
        SELECT DISTINCT customer_city || '|' || customer_state AS city_key,
               customer_id
        FROM customers
    """)
    rows = [{"customer_id": r[1], "city_key": r[0]}
            for r in pg_cur.fetchall() if r[0]]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (cu:Customer {customer_id: r.customer_id})
           MATCH (ci:City {city_key: r.city_key})
           MERGE (cu)-[:LOCATED_IN]->(ci)""",
        rows, "Customer-LOCATED_IN->City")

def rel_seller_located_in(session, pg_cur):
    pg_cur.execute("""
        SELECT seller_id, seller_city || '|' || seller_state AS city_key
        FROM sellers
    """)
    rows = [{"seller_id": r[0], "city_key": r[1]} for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (s:Seller {seller_id: r.seller_id})
           MATCH (c:City {city_key: r.city_key})
           MERGE (s)-[:LOCATED_IN]->(c)""",
        rows, "Seller-LOCATED_IN->City")

def rel_customer_placed_order(session, pg_cur):
    pg_cur.execute("SELECT order_id, customer_id FROM orders")
    rows = [{"order_id": r[0], "customer_id": r[1]} for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (c:Customer {customer_id: r.customer_id})
           MATCH (o:Order {order_id: r.order_id})
           MERGE (c)-[:PLACED]->(o)""",
        rows, "Customer-PLACED->Order")

def rel_order_contains_product(session, pg_cur):
    pg_cur.execute("""
        SELECT order_id, product_id, order_item_id, price, freight_value
        FROM order_items WHERE product_id IS NOT NULL
    """)
    rows = [{"order_id": r[0], "product_id": r[1],
             "item_id": r[2],
             "price": float(r[3]) if r[3] else None,
             "freight": float(r[4]) if r[4] else None}
            for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (o:Order {order_id: r.order_id})
           MATCH (p:Product {product_id: r.product_id})
           MERGE (o)-[rel:CONTAINS {item_id: r.item_id}]->(p)
           SET rel.price = r.price, rel.freight = r.freight""",
        rows, "Order-CONTAINS->Product")

def rel_product_sold_by(session, pg_cur):
    pg_cur.execute("""
        SELECT DISTINCT product_id, seller_id
        FROM order_items
        WHERE product_id IS NOT NULL AND seller_id IS NOT NULL
    """)
    rows = [{"product_id": r[0], "seller_id": r[1]} for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (p:Product {product_id: r.product_id})
           MATCH (s:Seller {seller_id: r.seller_id})
           MERGE (p)-[:SOLD_BY]->(s)""",
        rows, "Product-SOLD_BY->Seller")

def rel_product_belongs_to(session, pg_cur):
    pg_cur.execute("""
        SELECT product_id, product_category_name
        FROM products WHERE product_category_name IS NOT NULL
    """)
    rows = [{"product_id": r[0], "category": r[1]} for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (p:Product {product_id: r.product_id})
           MATCH (c:Category {name: r.category})
           MERGE (p)-[:BELONGS_TO]->(c)""",
        rows, "Product-BELONGS_TO->Category")

def rel_city_has_weather(session, pg_cur):
    pg_cur.execute("""
        SELECT wc.city_name || '|' || wc.state_code AS city_key,
               wc.city_name || '|' || wc.state_code || '|' || wd.date::text AS weather_key
        FROM weather_daily wd
        JOIN weather_cities wc ON wc.city_id = wd.city_id
    """)
    rows = [{"city_key": r[0], "weather_key": r[1]} for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (c:City {city_key: r.city_key})
           MATCH (w:WeatherRecord {weather_key: r.weather_key})
           MERGE (c)-[:HAS_WEATHER]->(w)""",
        rows, "City-HAS_WEATHER->WeatherRecord")

def rel_country_has_indicator(session, pg_cur):
    pg_cur.execute("""
        SELECT ei.code, ed.year, ed.value
        FROM economic_data ed
        JOIN economic_indicators ei ON ei.indicator_id = ed.indicator_id
        WHERE ed.value IS NOT NULL
    """)
    rows = [{"code": r[0], "year": r[1], "value": float(r[2])}
            for r in pg_cur.fetchall()]
    run_batch(session,
        """UNWIND $rows AS r
           MATCH (country:Country {code: 'BR'})
           MATCH (ind:EconomicIndicator {code: r.code})
           MERGE (country)-[rel:HAS_INDICATOR {year: r.year}]->(ind)
           SET rel.value = r.value""",
        rows, "Country-HAS_INDICATOR->EconomicIndicator")

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    logger.info("=== Phase 5 — Construction Knowledge Graph Neo4j ===")

    pg   = get_pg()
    cur  = pg.cursor()
    neo  = get_neo4j()

    with neo.session() as session:

        # 1. Contraintes d'unicité
        logger.info("Création des contraintes d'unicité...")
        for c in CONSTRAINTS:
            session.run(c)
        logger.success("Contraintes créées")

        # 2. Nœuds (ordre : entités de base d'abord)
        logger.info("\n── Création des nœuds ──")
        create_states(session, cur)
        create_cities(session, cur)
        create_categories(session, cur)
        create_sellers(session, cur)
        create_products(session, cur)
        create_customers(session, cur)
        create_orders(session, cur)
        create_weather_records(session, cur)
        create_economic_nodes(session, cur)

        # 3. Relations
        logger.info("\n── Création des relations ──")
        rel_city_in_state(session, cur)
        rel_customer_located_in(session, cur)
        rel_seller_located_in(session, cur)
        rel_customer_placed_order(session, cur)
        rel_order_contains_product(session, cur)
        rel_product_sold_by(session, cur)
        rel_product_belongs_to(session, cur)
        rel_city_has_weather(session, cur)
        rel_country_has_indicator(session, cur)

        # 4. Vérification
        logger.info("\n── Vérification ──")
        counts = session.run("""
            CALL apoc.meta.stats()
            YIELD labels, relTypesCount
            RETURN labels, relTypesCount
        """).single()

        if counts:
            logger.info("Nœuds par label :")
            for label, count in sorted(counts["labels"].items()):
                logger.info(f"  {label:<25} {count:>10,}")
            logger.info("Relations par type :")
            for rel, count in sorted(counts["relTypesCount"].items()):
                if count > 0:
                    logger.info(f"  {rel:<35} {count:>10,}")
        else:
            # Fallback si APOC non disponible
            for label in ["Customer","Order","Product","Category",
                          "Seller","City","State","WeatherRecord",
                          "EconomicIndicator","Country"]:
                r = session.run(f"MATCH (n:{label}) RETURN count(n) AS c").single()
                logger.info(f"  {label:<25} {r['c']:>10,}")

    cur.close()
    pg.close()
    neo.close()
    logger.success("\nPhase 5 validée — Knowledge Graph construit.")


if __name__ == "__main__":
    main()
