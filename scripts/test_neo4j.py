"""
test_neo4j.py — Test du Knowledge Graph Neo4j.

Vérifie :
  1. Connexion à Neo4j
  2. Noeuds existants (Customer, Order, Product, Seller, Category, City, State...)
  3. Relations existantes (PLACED, CONTAINS, SOLD_BY, BELONGS_TO, LOCATED_IN...)
  4. Traversée du graphe (requêtes métier)

Usage : .venv\Scripts\python scripts\test_neo4j.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from neo4j import GraphDatabase
from config.settings import settings


def get_driver():
    return GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )


# ══════════════════════════════════════════════════════════════════════════════
#  TEST 1 : Connexion
# ══════════════════════════════════════════════════════════════════════════════

def test_connection(driver) -> bool:
    logger.info("\n" + "=" * 60)
    logger.info("  TEST 1 : Connexion à Neo4j")
    logger.info("=" * 60)

    try:
        with driver.session() as session:
            result = session.run("RETURN 1 AS ok").single()
            if result["ok"] == 1:
                logger.success(f"  [OK] Connecté à {settings.neo4j_uri}")
                return True
    except Exception as e:
        logger.error(f"  [KO] Connexion échouée : {e}")
        return False


# ══════════════════════════════════════════════════════════════════════════════
#  TEST 2 : Noeuds
# ══════════════════════════════════════════════════════════════════════════════

EXPECTED_LABELS = [
    "Customer", "Order", "Product", "Category",
    "Seller", "City", "State",
    "WeatherRecord", "EconomicIndicator", "Country",
]


def test_nodes(driver) -> list[dict]:
    logger.info("\n" + "=" * 60)
    logger.info("  TEST 2 : Noeuds du Knowledge Graph")
    logger.info("=" * 60)

    results = []

    with driver.session() as session:
        for label in EXPECTED_LABELS:
            r = session.run(f"MATCH (n:{label}) RETURN count(n) AS c").single()
            count = r["c"]

            if count > 0:
                status = "PASS"
                logger.success(f"  [OK] {label:<25} {count:>8,} noeuds")
            else:
                status = "FAIL"
                logger.error(f"  [KO] {label:<25} 0 noeuds")

            results.append({"label": label, "count": count, "status": status})

    return results


# ══════════════════════════════════════════════════════════════════════════════
#  TEST 3 : Relations
# ══════════════════════════════════════════════════════════════════════════════

EXPECTED_RELATIONS = [
    {"type": "PLACED",        "from": "Customer", "to": "Order",             "description": "Client a passé une commande"},
    {"type": "CONTAINS",      "from": "Order",    "to": "Product",           "description": "Commande contient un produit"},
    {"type": "SOLD_BY",       "from": "Product",  "to": "Seller",            "description": "Produit vendu par un vendeur"},
    {"type": "BELONGS_TO",    "from": "Product",  "to": "Category",          "description": "Produit appartient à une catégorie"},
    {"type": "LOCATED_IN",    "from": "Customer", "to": "City",              "description": "Client localisé dans une ville"},
    {"type": "LOCATED_IN",    "from": "Seller",   "to": "City",              "description": "Vendeur localisé dans une ville"},
    {"type": "IN_STATE",      "from": "City",     "to": "State",             "description": "Ville dans un état"},
    {"type": "HAS_WEATHER",   "from": "City",     "to": "WeatherRecord",     "description": "Ville a des données météo"},
    {"type": "HAS_INDICATOR", "from": "Country",  "to": "EconomicIndicator", "description": "Pays a des indicateurs économiques"},
]


def test_relations(driver) -> list[dict]:
    logger.info("\n" + "=" * 60)
    logger.info("  TEST 3 : Relations du Knowledge Graph")
    logger.info("=" * 60)

    results = []

    with driver.session() as session:
        for rel in EXPECTED_RELATIONS:
            r = session.run(
                f"MATCH (:{rel['from']})-[r:{rel['type']}]->(:{rel['to']}) RETURN count(r) AS c"
            ).single()
            count = r["c"]

            if count > 0:
                status = "PASS"
                logger.success(
                    f"  [OK] ({rel['from']})-[{rel['type']}]->({rel['to']})"
                    f"  {count:>8,}  — {rel['description']}"
                )
            else:
                status = "FAIL"
                logger.error(
                    f"  [KO] ({rel['from']})-[{rel['type']}]->({rel['to']})"
                    f"       0  — {rel['description']}"
                )

            results.append({"relation": rel["type"], "count": count, "status": status})

    return results


# ══════════════════════════════════════════════════════════════════════════════
#  TEST 4 : Traversée du graphe (requêtes métier)
# ══════════════════════════════════════════════════════════════════════════════

GRAPH_QUERIES = [
    {
        "description": "Top 5 catégories par nombre de produits",
        "cypher": """
            MATCH (p:Product)-[:BELONGS_TO]->(c:Category)
            RETURN c.name_en AS categorie, count(p) AS nb_produits
            ORDER BY nb_produits DESC LIMIT 5
        """,
        "expected_columns": ["categorie", "nb_produits"],
    },
    {
        "description": "Top 5 états par nombre de clients",
        "cypher": """
            MATCH (c:Customer)-[:LOCATED_IN]->(city:City)-[:IN_STATE]->(s:State)
            RETURN s.code AS etat, count(c) AS nb_clients
            ORDER BY nb_clients DESC LIMIT 5
        """,
        "expected_columns": ["etat", "nb_clients"],
    },
    {
        "description": "Chemin complet : Client → Commande → Produit → Vendeur (sample)",
        "cypher": """
            MATCH (c:Customer)-[:PLACED]->(o:Order)-[:CONTAINS]->(p:Product)-[:SOLD_BY]->(s:Seller)
            RETURN c.customer_id AS client, o.order_id AS commande,
                   p.product_id AS produit, s.seller_id AS vendeur
            LIMIT 3
        """,
        "expected_columns": ["client", "commande", "produit", "vendeur"],
    },
    {
        "description": "Villes avec données météo",
        "cypher": """
            MATCH (city:City)-[:HAS_WEATHER]->(w:WeatherRecord)
            RETURN city.name AS ville, count(w) AS nb_jours
            ORDER BY nb_jours DESC LIMIT 5
        """,
        "expected_columns": ["ville", "nb_jours"],
    },
    {
        "description": "Indicateurs économiques du Brésil",
        "cypher": """
            MATCH (country:Country {code: 'BR'})-[r:HAS_INDICATOR]->(ind:EconomicIndicator)
            RETURN ind.name_fr AS indicateur, r.year AS annee, r.value AS valeur
            ORDER BY ind.name_fr, r.year DESC
            LIMIT 5
        """,
        "expected_columns": ["indicateur", "annee", "valeur"],
    },
]


def test_graph_traversal(driver) -> list[dict]:
    logger.info("\n" + "=" * 60)
    logger.info("  TEST 4 : Traversée du graphe (requêtes métier)")
    logger.info("=" * 60)

    results = []

    with driver.session() as session:
        for q in GRAPH_QUERIES:
            logger.info(f"\n  {q['description']}")

            try:
                records = list(session.run(q["cypher"]))

                if records:
                    status = "PASS"
                    logger.success(f"  [OK] {len(records)} résultat(s)")

                    # Afficher les résultats sous forme de tableau
                    cols = q["expected_columns"]
                    header = " | ".join(f"{c:<20}" for c in cols)
                    logger.info(f"     {header}")
                    logger.info(f"     {'-' * len(header)}")

                    for rec in records:
                        row = " | ".join(f"{str(rec[c]):<20}" for c in cols)
                        logger.info(f"     {row}")
                else:
                    status = "FAIL"
                    logger.error(f"  [KO] Aucun résultat")

            except Exception as e:
                status = "FAIL"
                logger.error(f"  [KO] Erreur : {e}")

            results.append({"description": q["description"], "status": status})

    return results


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    logger.info("=" * 60)
    logger.info("  TEST COMPLET — Knowledge Graph Neo4j")
    logger.info("=" * 60)

    driver = get_driver()

    # Test 1 : Connexion
    if not test_connection(driver):
        logger.error("\n  Impossible de se connecter à Neo4j — arrêt")
        driver.close()
        return

    # Test 2 : Noeuds
    node_results = test_nodes(driver)

    # Test 3 : Relations
    rel_results = test_relations(driver)

    # Test 4 : Traversée
    traversal_results = test_graph_traversal(driver)

    driver.close()

    # ── Résumé ───────────────────────────────────────────────────────────────
    logger.info("\n" + "=" * 60)
    logger.info("  RÉSUMÉ")
    logger.info("=" * 60)

    all_results = node_results + rel_results + traversal_results
    pass_count = sum(1 for r in all_results if r["status"] == "PASS")
    fail_count = sum(1 for r in all_results if r["status"] == "FAIL")
    total = len(all_results)

    logger.info(f"  Noeuds     : {sum(1 for r in node_results if r['status']=='PASS')}/{len(node_results)}")
    logger.info(f"  Relations  : {sum(1 for r in rel_results if r['status']=='PASS')}/{len(rel_results)}")
    logger.info(f"  Traversée  : {sum(1 for r in traversal_results if r['status']=='PASS')}/{len(traversal_results)}")
    logger.info(f"  Total      : {pass_count}/{total}")

    if fail_count == 0:
        logger.success(f"\n  TOUS LES TESTS PASSENT ({pass_count}/{total})")
    else:
        logger.error(f"\n  {fail_count} test(s) en échec sur {total}")


if __name__ == "__main__":
    main()
