"""
ingest_qdrant.py
Phase 6 — Vectorisation et stockage dans Qdrant.

Collections créées :
  1. olist_reviews    — embeddings des reviews clients
  2. schema_metadata  — embeddings du schéma DB (tables, colonnes, relations)

Modèle : paraphrase-multilingual-MiniLM-L12-v2 (384 dims, multilingue)

Usage : python scripts/ingest_qdrant.py
"""

import sys
import uuid
from pathlib import Path

import psycopg2
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct,
    Filter, FieldCondition, MatchValue,
)
from sentence_transformers import SentenceTransformer
from loguru import logger
from tqdm import tqdm

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from config.settings import settings

BATCH_SIZE = 256
MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
VECTOR_DIM = 384

# ── Connexions ────────────────────────────────────────────────────────────────

def get_pg():
    return psycopg2.connect(
        host=settings.postgres_host, port=settings.postgres_port,
        dbname=settings.postgres_db, user=settings.postgres_user,
        password=settings.postgres_password,
    )

def get_qdrant():
    return QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)

# ══════════════════════════════════════════════════════════════════════════════
#  COLLECTION 1 : Reviews clients
# ══════════════════════════════════════════════════════════════════════════════

def ingest_reviews(qdrant: QdrantClient, model: SentenceTransformer):
    """Vectorise les reviews textuelles et les stocke dans Qdrant."""
    collection = "olist_reviews"

    logger.info(f"Création collection '{collection}'...")
    qdrant.recreate_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
    )

    pg = get_pg()
    cur = pg.cursor()

    # Reviews avec du texte (non-null)
    cur.execute("""
        SELECT r.review_id, r.order_id, r.review_score,
               r.review_comment_title, r.review_comment_message,
               r.review_creation_date::text,
               p.product_category_name
        FROM order_reviews r
        LEFT JOIN order_items oi ON oi.order_id = r.order_id AND oi.order_item_id = 1
        LEFT JOIN products p ON p.product_id = oi.product_id
        WHERE r.review_comment_message IS NOT NULL
          AND LENGTH(TRIM(r.review_comment_message)) > 5
    """)
    rows = cur.fetchall()
    cur.close()
    pg.close()

    logger.info(f"  {len(rows):,} reviews avec texte trouvées")

    # Préparer textes et métadonnées
    texts = []
    payloads = []
    for r in rows:
        review_id, order_id, score, title, message, date, category = r
        # Combiner titre et message pour un embedding plus riche
        text = f"{title or ''} {message}".strip()
        texts.append(text)
        payloads.append({
            "review_id":   review_id,
            "order_id":    order_id,
            "review_score": score,
            "category":    category or "unknown",
            "date":        date,
            "text":        text[:500],  # stocker un extrait pour affichage
        })

    # Encoder et insérer par batch
    total_inserted = 0
    for i in tqdm(range(0, len(texts), BATCH_SIZE), desc="  Reviews"):
        batch_texts    = texts[i:i + BATCH_SIZE]
        batch_payloads = payloads[i:i + BATCH_SIZE]
        embeddings     = model.encode(batch_texts, show_progress_bar=False)

        points = [
            PointStruct(
                id=str(uuid.uuid4()),
                vector=emb.tolist(),
                payload=payload,
            )
            for emb, payload in zip(embeddings, batch_payloads)
        ]
        qdrant.upsert(collection_name=collection, points=points)
        total_inserted += len(points)

    logger.success(f"  '{collection}' : {total_inserted:,} reviews vectorisées")
    return total_inserted


# ══════════════════════════════════════════════════════════════════════════════
#  COLLECTION 2 : Schéma de la base de données
# ══════════════════════════════════════════════════════════════════════════════

def ingest_schema(qdrant: QdrantClient, model: SentenceTransformer):
    """
    Vectorise le schéma PostgreSQL (tables, colonnes, FK).
    Chaque entrée = une description textuelle d'une table ou colonne.
    """
    collection = "schema_metadata"

    logger.info(f"Création collection '{collection}'...")
    qdrant.recreate_collection(
        collection_name=collection,
        vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
    )

    pg = get_pg()
    cur = pg.cursor()

    # Récupérer les tables et colonnes depuis information_schema
    cur.execute("""
        SELECT table_name, column_name, data_type, is_nullable,
               column_default
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position
    """)
    columns = cur.fetchall()

    # Récupérer les FK
    cur.execute("""
        SELECT
            tc.table_name AS from_table,
            kcu.column_name AS from_column,
            ccu.table_name AS to_table,
            ccu.column_name AS to_column
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
        JOIN information_schema.constraint_column_usage ccu
            ON tc.constraint_name = ccu.constraint_name
        WHERE tc.constraint_type = 'FOREIGN KEY'
          AND tc.table_schema = 'public'
    """)
    fks = cur.fetchall()
    cur.close()
    pg.close()

    # Organiser par table
    tables = {}
    for table, col, dtype, nullable, default in columns:
        if table not in tables:
            tables[table] = []
        tables[table].append({
            "column": col, "type": dtype,
            "nullable": nullable, "default": default
        })

    fk_map = {}
    for from_t, from_c, to_t, to_c in fks:
        key = f"{from_t}.{from_c}"
        fk_map[key] = f"{to_t}.{to_c}"

    # Générer les descriptions textuelles
    texts = []
    payloads = []

    for table_name, cols in tables.items():
        # Description de la table
        col_names = [c["column"] for c in cols]
        table_desc = (
            f"Table '{table_name}' contient les colonnes : {', '.join(col_names)}. "
            f"Cette table a {len(cols)} colonnes."
        )
        texts.append(table_desc)
        payloads.append({
            "type":       "table",
            "table":      table_name,
            "columns":    col_names,
            "text":       table_desc,
        })

        # Description de chaque colonne
        for c in cols:
            fk_info = ""
            fk_key = f"{table_name}.{c['column']}"
            if fk_key in fk_map:
                fk_info = f" C'est une clé étrangère qui référence {fk_map[fk_key]}."

            col_desc = (
                f"Colonne '{c['column']}' dans la table '{table_name}' "
                f"de type {c['type']}, "
                f"{'nullable' if c['nullable'] == 'YES' else 'non-null'}."
                f"{fk_info}"
            )
            texts.append(col_desc)
            payloads.append({
                "type":    "column",
                "table":   table_name,
                "column":  c["column"],
                "dtype":   c["type"],
                "fk":      fk_map.get(fk_key),
                "text":    col_desc,
            })

    # Ajouter les descriptions des relations FK
    for from_t, from_c, to_t, to_c in fks:
        rel_desc = (
            f"Relation : la table '{from_t}' est liée à la table '{to_t}' "
            f"via la colonne '{from_c}' qui référence '{to_c}'. "
            f"Cela permet de joindre {from_t} et {to_t}."
        )
        texts.append(rel_desc)
        payloads.append({
            "type":        "relation",
            "from_table":  from_t,
            "from_column": from_c,
            "to_table":    to_t,
            "to_column":   to_c,
            "text":        rel_desc,
        })

    # Encoder et insérer
    logger.info(f"  {len(texts)} descriptions à vectoriser (tables + colonnes + FK)...")
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=BATCH_SIZE)

    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=emb.tolist(),
            payload=payload,
        )
        for emb, payload in zip(embeddings, payloads)
    ]
    qdrant.upsert(collection_name=collection, points=points)
    logger.success(f"  '{collection}' : {len(points)} entrées vectorisées")
    return len(points)


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    logger.info("=== Phase 6 — Vectorisation → Qdrant ===")

    # Charger le modèle d'embeddings
    logger.info(f"Chargement du modèle '{MODEL_NAME}'...")
    model = SentenceTransformer(MODEL_NAME)
    logger.success(f"Modèle chargé (dim={VECTOR_DIM})")

    qdrant = get_qdrant()

    # Collection 1 : Reviews
    logger.info("\n── Collection 1 : Reviews clients ──")
    n_reviews = ingest_reviews(qdrant, model)

    # Collection 2 : Schéma DB
    logger.info("\n── Collection 2 : Schéma base de données ──")
    n_schema = ingest_schema(qdrant, model)

    # Vérification
    logger.info("\n── Vérification ──")
    collections = qdrant.get_collections().collections
    for c in collections:
        info = qdrant.get_collection(c.name)
        logger.info(
            f"  {c.name:<25} "
            f"{info.points_count:>8,} points, "
            f"dim={info.config.params.vectors.size}"
        )

    # Test de recherche sémantique
    logger.info("\n── Test recherche sémantique ──")
    test_queries = [
        ("olist_reviews", "produto chegou quebrado", "Review négative"),
        ("olist_reviews", "entrega muito rápida excelente", "Review positive"),
        ("schema_metadata", "prix des commandes", "Recherche schéma prix"),
        ("schema_metadata", "relation entre client et commande", "Recherche FK"),
    ]
    for coll, query, desc in test_queries:
        vec = model.encode(query).tolist()
        try:
            results = qdrant.query_points(collection_name=coll, query=vec, limit=2).points
        except AttributeError:
            results = qdrant.search(collection_name=coll, query_vector=vec, limit=2)
        logger.info(f"\n  Query: '{query}' ({desc})")
        for i, r in enumerate(results):
            score = r.score
            text = r.payload.get("text", "")[:100]
            logger.info(f"    [{i+1}] score={score:.4f} — {text}...")

    logger.success(f"\nPhase 6 validée — {n_reviews + n_schema:,} embeddings stockés.")


if __name__ == "__main__":
    main()
