"""
pipeline.py — Pipeline automatique de bout en bout.

Orchestre toutes les étapes quand un utilisateur connecte ses données :
  1. Connexion à la base (ou ingestion de fichiers)
  2. Détection du schéma
  3. Construction du Knowledge Graph (Neo4j)
  4. Vectorisation du schéma (Qdrant)
  5. Vectorisation de la documentation métier (optionnelle)

Usage :
    from db.pipeline import run_pipeline

    # Connexion à une base existante
    result = run_pipeline(db_type="postgresql", host="...", database="...", ...)

    # Upload de fichiers
    result = run_pipeline(files=["data.csv", "orders.xlsx"])
"""

import sys
from pathlib import Path

from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db.connector import connect_database, get_internal_engine
from db.schema_detector import detect_schema, schema_to_text_descriptions
from db.file_ingester import ingest_multiple_files
from db.neo4j_builder import build_graph_from_schema
from db.qdrant_builder import vectorize_schema, vectorize_business_docs
from db.doc_processor import process_document


def run_pipeline(
    # Connexion directe à une DB
    db_type: str | None = None,
    host: str = "localhost",
    port: int | None = None,
    database: str = "",
    user: str = "",
    password: str = "",
    # Upload de fichiers (alternative)
    files: list[str] | None = None,
    # Documentation métier (optionnel)
    doc_files: list[str] | None = None,
) -> dict:
    """
    Pipeline automatique complet.

    Soit db_type + credentials (connexion à une base existante),
    soit files (upload de fichiers → ingestion dans PostgreSQL interne).

    Returns:
        {
            "status": "success",
            "schema": {...},
            "neo4j": {"tables": N, "columns": N, "relations": N},
            "qdrant": {"schema_count": N, "docs_count": N},
            "tables": ["table1", "table2", ...],
        }
    """
    result = {
        "status": "error",
        "schema": None,
        "neo4j": None,
        "qdrant": {"schema_count": 0, "docs_count": 0},
        "tables": [],
        "files_ingested": [],
    }

    try:
        # ── Étape 1 : Connexion ou ingestion ─────────────────────────────
        if files:
            logger.info("=== Pipeline : Mode Upload Fichiers ===")
            engine = get_internal_engine()

            file_results = ingest_multiple_files(
                [Path(f) for f in files],
                engine,
            )
            result["files_ingested"] = file_results
            logger.success(f"  {len(file_results)} fichiers ingérés dans PostgreSQL interne")

        elif db_type:
            logger.info(f"=== Pipeline : Connexion {db_type.upper()} ===")
            engine = connect_database(
                db_type=db_type, host=host, port=port,
                database=database, user=user, password=password,
            )

        else:
            raise ValueError("Fournir soit db_type + credentials, soit files")

        # ── Étape 2 : Détection du schéma ────────────────────────────────
        logger.info("\nÉtape 2 : Détection du schéma...")
        schema = detect_schema(engine)
        result["schema"] = schema
        result["tables"] = list(schema["tables"].keys())
        result["engine"] = engine  # pour ENGINE_STORE dans l'API

        if not schema["tables"]:
            raise ValueError("Aucune table détectée dans la base")

        # ── Étape 3 : Knowledge Graph Neo4j ──────────────────────────────
        logger.info("\nÉtape 3 : Construction du Knowledge Graph...")
        neo4j_stats = build_graph_from_schema(schema)
        result["neo4j"] = neo4j_stats

        # ── Étape 4 : Vectorisation du schéma ────────────────────────────
        logger.info("\nÉtape 4 : Vectorisation du schéma...")
        descriptions = schema_to_text_descriptions(schema)
        schema_count = vectorize_schema(descriptions)
        result["qdrant"]["schema_count"] = schema_count

        # ── Étape 5 : Documentation métier (si fournie) ──────────────────
        if doc_files:
            logger.info("\nÉtape 5 : Traitement documentation métier...")
            all_chunks = []
            for doc_path in doc_files:
                chunks = process_document(doc_path)
                all_chunks.extend(chunks)

            if all_chunks:
                docs_count = vectorize_business_docs(all_chunks)
                result["qdrant"]["docs_count"] = docs_count

        result["status"] = "success"
        logger.success("\n=== Pipeline terminé avec succès ===")
        logger.success(
            f"  Tables: {len(result['tables'])} | "
            f"Neo4j: {neo4j_stats['tables']} tables, {neo4j_stats['relations']} FK | "
            f"Qdrant: {schema_count} schéma embeddings"
        )

    except Exception as e:
        logger.error(f"Pipeline échoué : {e}")
        result["status"] = "error"
        result["error"] = str(e)

    return result
