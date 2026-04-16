"""
qdrant_builder.py — Vectorisation automatique du schéma + documentation métier → Qdrant.

Collections gérées :
  - schema_metadata : embeddings du schéma DB (tables, colonnes, FK)
  - business_docs   : embeddings de la documentation métier (PDF/TXT)
  - query_examples  : exemples de requêtes SQL validées (mémoire long terme)
"""

import sys
import uuid
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.settings import settings

MODEL_NAME = "intfloat/multilingual-e5-base"
VECTOR_DIM = 768
BATCH_SIZE = 256


_model = None
_qdrant = None

def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        logger.info(f"Chargement du modèle '{MODEL_NAME}'...")
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def get_qdrant() -> QdrantClient:
    global _qdrant
    if _qdrant is None:
        _qdrant = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port, timeout=30)
    return _qdrant


def _ensure_collection(qdrant: QdrantClient, name: str, recreate: bool = False):
    """Crée la collection si elle n'existe pas. Si recreate=True ou mauvaise dim, recrée."""
    collections = [c.name for c in qdrant.get_collections().collections]
    if name in collections:
        # Vérifier que la dimension est correcte
        info = qdrant.get_collection(name)
        existing_dim = info.config.params.vectors.size
        if recreate or existing_dim != VECTOR_DIM:
            if existing_dim != VECTOR_DIM:
                logger.warning(f"  Collection '{name}' : dim {existing_dim} != {VECTOR_DIM} → recréation")
            qdrant.delete_collection(name)
        else:
            return  # déjà existante avec la bonne dim
    qdrant.create_collection(
        collection_name=name,
        vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
    )


def _upsert_batch(qdrant: QdrantClient, collection: str, texts: list[str], payloads: list[dict]):
    """Vectorise et insère un batch de textes dans Qdrant."""
    model = get_model()
    total = 0
    for i in range(0, len(texts), BATCH_SIZE):
        batch_texts = [f"passage: {t}" for t in texts[i:i + BATCH_SIZE]]
        batch_payloads = payloads[i:i + BATCH_SIZE]
        embeddings = model.encode(batch_texts, show_progress_bar=False)

        points = [
            PointStruct(
                id=str(uuid.uuid4()),
                vector=emb.tolist(),
                payload=payload,
            )
            for emb, payload in zip(embeddings, batch_payloads)
        ]
        qdrant.upsert(collection_name=collection, points=points)
        total += len(points)

    return total


# ══════════════════════════════════════════════════════════════════════════════
#  Schéma
# ══════════════════════════════════════════════════════════════════════════════

def vectorize_schema(schema_descriptions: list[dict]) -> int:
    """
    Vectorise les descriptions du schéma dans la collection 'schema_metadata'.

    Args:
        schema_descriptions: Liste de {"text": "...", "metadata": {...}}
                             (retournée par schema_detector.schema_to_text_descriptions)
    """
    logger.info("Vectorisation du schéma → Qdrant (schema_metadata)...")

    qdrant = get_qdrant()
    _ensure_collection(qdrant, "schema_metadata", recreate=True)  # schéma = toujours recréer

    texts = [d["text"] for d in schema_descriptions]
    payloads = [{**d["metadata"], "text": d["text"]} for d in schema_descriptions]

    count = _upsert_batch(qdrant, "schema_metadata", texts, payloads)
    logger.success(f"  schema_metadata : {count} embeddings stockés")
    return count


# ══════════════════════════════════════════════════════════════════════════════
#  Documentation métier
# ══════════════════════════════════════════════════════════════════════════════

def vectorize_business_docs(chunks: list[dict]) -> int:
    """
    Vectorise les chunks de documentation métier dans 'business_docs'.
    Si des chunks du même fichier source existent déjà, ils sont supprimés
    avant l'insertion (pas de doublons).

    Args:
        chunks: Liste de {"text": "...", "metadata": {"source": "file.pdf", "page": 1}}
                (retournée par doc_processor.process_document)
    """
    logger.info("Vectorisation documentation métier → Qdrant (business_docs)...")

    qdrant = get_qdrant()
    # Toujours repartir de zéro : un nouvel upload remplace tout.
    # L'accumulation se fait en passant tous les chunks en un seul appel.
    _ensure_collection(qdrant, "business_docs", recreate=True)

    texts = [c["text"] for c in chunks]
    payloads = [{**c.get("metadata", {}), "text": c["text"]} for c in chunks]

    count = _upsert_batch(qdrant, "business_docs", texts, payloads)
    logger.success(f"  business_docs : {count} embeddings stockés")
    return count


# ══════════════════════════════════════════════════════════════════════════════
#  Exemples de requêtes (mémoire long terme)
# ══════════════════════════════════════════════════════════════════════════════

def store_query_example(
    question: str,
    sql_query: str,
    result_summary: str = "",
    validated: bool = True,
):
    """
    Stocke un exemple de requête SQL dans 'query_examples'.
    Utilisé pour la mémoire long terme — les requêtes validées
    guident les futures générations de SQL.
    """
    qdrant = get_qdrant()

    # Créer la collection si elle n'existe pas
    collections = [c.name for c in qdrant.get_collections().collections]
    if "query_examples" not in collections:
        qdrant.create_collection(
            collection_name="query_examples",
            vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
        )

    model = get_model()
    vec = model.encode(f"query: {question}").tolist()

    point = PointStruct(
        id=str(uuid.uuid4()),
        vector=vec,
        payload={
            "question": question,
            "sql_query": sql_query,
            "result_summary": result_summary,
            "validated": validated,
            "text": f"Question: {question}\nSQL: {sql_query}",
        },
    )
    qdrant.upsert(collection_name="query_examples", points=[point])
    logger.debug(f"  Exemple stocké : '{question[:50]}...'")


def search_similar_queries(question: str, top_k: int = 3) -> list[dict]:
    """Recherche des exemples de requêtes similaires."""
    qdrant = get_qdrant()
    collections = [c.name for c in qdrant.get_collections().collections]
    if "query_examples" not in collections:
        return []

    model = get_model()
    vec = model.encode(f"query: {question}").tolist()
    results = qdrant.search(collection_name="query_examples", query_vector=vec, limit=top_k)

    return [
        {
            "question": r.payload.get("question", ""),
            "sql_query": r.payload.get("sql_query", ""),
            "score": round(r.score, 4),
        }
        for r in results
    ]
