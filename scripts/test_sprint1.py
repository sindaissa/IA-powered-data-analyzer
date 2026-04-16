"""
test_sprint1.py — Validation rapide de toutes les briques Sprint 1.
Usage : .venv/Scripts/python scripts/test_sprint1.py
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger

def test_postgres():
    """Test 1 : Connexion PostgreSQL"""
    from config.settings import settings
    import psycopg2
    conn = psycopg2.connect(
        host=settings.postgres_host, port=settings.postgres_port,
        dbname=settings.postgres_db, user=settings.postgres_user,
        password=settings.postgres_password,
    )
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public'")
    count = cur.fetchone()[0]
    conn.close()
    logger.success(f"  PostgreSQL OK — {count} tables")
    return count > 0

def test_neo4j():
    """Test 2 : Neo4j Knowledge Graph"""
    from config.settings import settings
    from neo4j import GraphDatabase
    driver = GraphDatabase.driver(settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))
    with driver.session() as session:
        result = session.run("MATCH (t:Table) RETURN count(t) AS tables").single()
        tables = result["tables"]
        result2 = session.run("MATCH ()-[r:RELATES_TO]->() RETURN count(r) AS rels").single()
        rels = result2["rels"]
    driver.close()
    logger.success(f"  Neo4j OK — {tables} tables, {rels} relations FK")
    return tables > 0

def test_qdrant_schema():
    """Test 3 : Qdrant collection schema_metadata"""
    from config.settings import settings
    from qdrant_client import QdrantClient
    client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
    collections = [c.name for c in client.get_collections().collections]

    if "schema_metadata" not in collections:
        logger.error("  Qdrant: collection 'schema_metadata' absente")
        return False

    info = client.get_collection("schema_metadata")
    count = info.points_count
    logger.success(f"  Qdrant schema_metadata OK — {count} embeddings")
    return count > 0

def test_qdrant_docs():
    """Test 4 : Qdrant collection business_docs"""
    from config.settings import settings
    from qdrant_client import QdrantClient
    client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
    collections = [c.name for c in client.get_collections().collections]

    if "business_docs" not in collections:
        logger.warning("  Qdrant: collection 'business_docs' absente (doc metier non uploadee)")
        return False

    info = client.get_collection("business_docs")
    count = info.points_count
    logger.success(f"  Qdrant business_docs OK — {count} embeddings")
    return count > 0

def test_semantic_search():
    """Test 5 : Recherche semantique dans le schema"""
    from config.settings import settings
    from qdrant_client import QdrantClient
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)

    questions = [
        "Quelles tables contiennent des commandes ?",
        "Comment trouver le chiffre d'affaires ?",
        "Quelles sont les relations entre clients et commandes ?",
    ]

    for q in questions:
        vec = model.encode(q).tolist()
        results = client.search(collection_name="schema_metadata", query_vector=vec, limit=2)
        top = results[0]
        logger.info(f"  Q: '{q}'")
        logger.info(f"     -> {top.payload.get('text', '')[:100]}... (score: {top.score:.3f})")

    logger.success("  Recherche semantique OK")
    return True

def test_api():
    """Test 6 : API backend"""
    import requests
    try:
        r = requests.get("http://localhost:8001/api/health", timeout=5)
        health = r.json()
        all_ok = all(v == "ok" for v in health.values())
        logger.success(f"  API OK — {health}")
        return all_ok
    except Exception as e:
        logger.error(f"  API indisponible : {e}")
        return False


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("  VALIDATION SPRINT 1 — AI-Powered Data Analyzer")
    logger.info("=" * 60)

    tests = [
        ("PostgreSQL", test_postgres),
        ("Neo4j Knowledge Graph", test_neo4j),
        ("Qdrant schema_metadata", test_qdrant_schema),
        ("Qdrant business_docs", test_qdrant_docs),
        ("Recherche semantique", test_semantic_search),
        ("API Backend", test_api),
    ]

    results = []
    for name, fn in tests:
        logger.info(f"\nTest: {name}")
        try:
            ok = fn()
            results.append((name, ok))
        except Exception as e:
            logger.error(f"  ECHEC : {e}")
            results.append((name, False))

    logger.info("\n" + "=" * 60)
    logger.info("  RESULTATS")
    logger.info("=" * 60)
    for name, ok in results:
        status = "PASS" if ok else "FAIL"
        icon = "[OK]" if ok else "[KO]"
        logger.info(f"  {icon} {name}")

    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    logger.info(f"\n  {passed}/{total} tests passes")
