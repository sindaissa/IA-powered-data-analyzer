"""
verify_infrastructure.py
Vérifie que PostgreSQL, Neo4j et Qdrant sont accessibles et fonctionnels.
Usage : python scripts/verify_infrastructure.py
"""

import sys
import os

# Permet d'importer config/ depuis la racine du projet
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loguru import logger
from config.settings import settings


def check_postgres() -> bool:
    """Teste la connexion PostgreSQL."""
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=settings.postgres_host,
            port=settings.postgres_port,
            dbname=settings.postgres_db,
            user=settings.postgres_user,
            password=settings.postgres_password,
            connect_timeout=5,
        )
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        conn.close()
        logger.success(f"[PostgreSQL] OK — {version.split(',')[0]}")
        return True
    except Exception as e:
        logger.error(f"[PostgreSQL] ERREUR — {e}")
        return False


def check_neo4j() -> bool:
    """Teste la connexion Neo4j."""
    try:
        from neo4j import GraphDatabase
        driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
        with driver.session() as session:
            result = session.run("RETURN 'Neo4j OK' AS msg")
            msg = result.single()["msg"]
        driver.close()
        logger.success(f"[Neo4j]     OK — {msg}")
        return True
    except Exception as e:
        logger.error(f"[Neo4j]     ERREUR — {e}")
        return False


def check_qdrant() -> bool:
    """Teste la connexion Qdrant."""
    try:
        from qdrant_client import QdrantClient
        client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port, timeout=5)
        info = client.get_collections()
        logger.success(f"[Qdrant]    OK — {len(info.collections)} collection(s) existante(s)")
        return True
    except Exception as e:
        logger.error(f"[Qdrant]    ERREUR — {e}")
        return False


def main():
    logger.info("=== Vérification de l'infrastructure ===")

    results = {
        "PostgreSQL": check_postgres(),
        "Neo4j":      check_neo4j(),
        "Qdrant":     check_qdrant(),
    }

    print()
    all_ok = all(results.values())
    if all_ok:
        logger.success("Tous les services sont opérationnels. Phase 1 validée.")
    else:
        failed = [k for k, v in results.items() if not v]
        logger.error(f"Services en échec : {', '.join(failed)}")
        logger.info("Conseil : lancez 'docker-compose up -d' puis réessayez dans 30s.")
        sys.exit(1)


if __name__ == "__main__":
    main()
