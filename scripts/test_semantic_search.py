"""
test_semantic_search.py — Test complet de la recherche sémantique.

Vérifie :
  1. État des collections Qdrant (schema_metadata, business_docs)
  2. Recherche sémantique sur le schéma (tables, colonnes, FK)
  3. Recherche sémantique sur la documentation métier
  4. Inspection des embeddings (sample)

Usage : .venv/Scripts/python scripts/test_semantic_search.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from loguru import logger
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer
from config.settings import settings

# ── Configuration ────────────────────────────────────────────────────────────
MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


def get_client_and_model():
    logger.info(f"Chargement du modèle '{MODEL_NAME}'...")
    model = SentenceTransformer(MODEL_NAME)
    client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
    logger.success("Modèle et client Qdrant prêts")
    return client, model


# ══════════════════════════════════════════════════════════════════════════════
#  TEST 1 : État des collections
# ══════════════════════════════════════════════════════════════════════════════

def test_collections(client: QdrantClient) -> dict:
    """Vérifie l'existence et le contenu des collections."""
    logger.info("\n" + "=" * 60)
    logger.info("  TEST 1 : État des collections Qdrant")
    logger.info("=" * 60)

    collections = {c.name: c for c in client.get_collections().collections}
    results = {}

    expected = ["schema_metadata", "business_docs"]
    for name in expected:
        if name not in collections:
            logger.error(f"  [KO] Collection '{name}' absente !")
            results[name] = {"exists": False, "count": 0}
            continue

        info = client.get_collection(name)
        count = info.points_count
        dim = info.config.params.vectors.size
        logger.success(f"  [OK] '{name}' : {count} points, dim={dim}")
        results[name] = {"exists": True, "count": count, "dim": dim}

    # Collections supplémentaires (optionnelles)
    optional = ["olist_reviews", "query_examples"]
    for name in optional:
        if name in collections:
            info = client.get_collection(name)
            logger.info(f"  [+]  '{name}' : {info.points_count} points (optionnel)")

    return results


# ══════════════════════════════════════════════════════════════════════════════
#  TEST 2 : Recherche sémantique — Schéma
# ══════════════════════════════════════════════════════════════════════════════

SCHEMA_QUERIES = [
    {
        "question": "Quelles tables contiennent les commandes ?",
        "expected_tables": ["orders", "order_items"],
        "description": "Trouver les tables de commandes",
    },
    {
        "question": "Comment calculer le chiffre d'affaires ?",
        "expected_tables": ["order_items", "orders"],
        "description": "Trouver les colonnes prix/montant",
    },
    {
        "question": "Quelle est la relation entre clients et commandes ?",
        "expected_tables": ["orders", "customers"],
        "description": "Trouver la FK clients-commandes",
    },
    {
        "question": "Où trouver les avis et notes des clients ?",
        "expected_tables": ["order_reviews"],
        "description": "Trouver la table des reviews",
    },
    {
        "question": "Quelles informations sur les vendeurs ?",
        "expected_tables": ["sellers", "order_items"],
        "description": "Trouver les données vendeurs",
    },
    {
        "question": "Données météorologiques des villes",
        "expected_tables": ["weather_daily", "weather_cities"],
        "description": "Trouver les tables météo",
    },
    {
        "question": "Indicateurs économiques comme le PIB et l'inflation",
        "expected_tables": ["economic_data", "economic_indicators"],
        "description": "Trouver les tables économiques",
    },
    {
        "question": "Catégories de produits les plus vendues",
        "expected_tables": ["products", "category_translation"],
        "description": "Trouver les tables produits/catégories",
    },
]


def get_table_details(client: QdrantClient, table_name: str) -> dict:
    """Récupère colonnes et relations d'une table via filtres Qdrant."""

    # Colonnes de cette table
    col_results, _ = client.scroll(
        collection_name="schema_metadata",
        scroll_filter=Filter(must=[
            FieldCondition(key="type", match=MatchValue(value="column")),
            FieldCondition(key="table", match=MatchValue(value=table_name)),
        ]),
        limit=50,
    )
    columns = [p.payload.get("column", "") for p in col_results]

    # Relations où cette table est impliquée (from_table)
    rel_from, _ = client.scroll(
        collection_name="schema_metadata",
        scroll_filter=Filter(must=[
            FieldCondition(key="type", match=MatchValue(value="relation")),
            FieldCondition(key="from_table", match=MatchValue(value=table_name)),
        ]),
        limit=20,
    )
    # Relations où cette table est référencée (to_table)
    rel_to, _ = client.scroll(
        collection_name="schema_metadata",
        scroll_filter=Filter(must=[
            FieldCondition(key="type", match=MatchValue(value="relation")),
            FieldCondition(key="to_table", match=MatchValue(value=table_name)),
        ]),
        limit=20,
    )

    relations = []
    for p in rel_from:
        pl = p.payload
        relations.append(f"{pl.get('from_table')}.{pl.get('from_column')} → {pl.get('to_table')}.{pl.get('to_column')}")
    for p in rel_to:
        pl = p.payload
        relations.append(f"{pl.get('from_table')}.{pl.get('from_column')} → {pl.get('to_table')}.{pl.get('to_column')}")

    return {"columns": columns, "relations": relations}


def test_schema_search(client: QdrantClient, model: SentenceTransformer) -> list[dict]:
    """
    Teste la recherche sémantique sur le schéma.
    Approche :
      1. Recherche filtrée type=table → trouve les tables pertinentes
      2. Pour chaque table trouvée → récupère colonnes et relations via filtres
    """
    logger.info("\n" + "=" * 60)
    logger.info("  TEST 2 : Recherche sémantique — Schéma")
    logger.info("=" * 60)

    results = []

    for q in SCHEMA_QUERIES:
        vec = model.encode(q["question"]).tolist()

        # Recherche filtrée : uniquement les points de type "table"
        hits = client.search(
            collection_name="schema_metadata",
            query_vector=vec,
            query_filter=Filter(must=[
                FieldCondition(key="type", match=MatchValue(value="table")),
            ]),
            limit=2,
        )

        found_tables = [h.payload.get("table", "") for h in hits[:2] if h.payload.get("table")]
        expected = set(q["expected_tables"])
        matched = expected & set(found_tables)

        # Évaluation
        if matched == expected:
            status = "PASS"
        elif matched:
            status = "PARTIAL"
        else:
            status = "FAIL"

        result = {
            "question": q["question"],
            "description": q["description"],
            "status": status,
            "expected": list(expected),
            "found": found_tables,
            "matched": list(matched),
        }
        results.append(result)

        # Affichage
        icon = {"PASS": "[OK]", "PARTIAL": "[~~]", "FAIL": "[KO]"}[status]
        logger.info(f"\n  Q: \"{q['question']}\"")
        logger.info(f"     {icon} Attendu: {expected} | Trouvé: {found_tables}")

        # Détail structuré pour chaque table trouvée (top 2)
        for i, h in enumerate(hits[:2]):
            table_name = h.payload.get("table", "?")
            logger.info(f"\n     Table [{i+1}] : {table_name}")

            details = get_table_details(client, table_name)

            if details["columns"]:
                logger.info(f"       Colonnes : {', '.join(details['columns'])}")
            if details["relations"]:
                for rel in details["relations"]:
                    logger.info(f"       FK : {rel}")
            if not details["relations"]:
                logger.info(f"       FK : aucune")

    return results


# ══════════════════════════════════════════════════════════════════════════════
#  TEST 3 : Recherche sémantique — Documentation métier
# ══════════════════════════════════════════════════════════════════════════════

DOC_QUERIES = [
    {
        "question": "Comment fonctionne la livraison ?",
        "expected_keywords": ["livraison", "delai", "livree"],
        "description": "Processus de livraison",
    },
    {
        "question": "Quels sont les moyens de paiement acceptés ?",
        "expected_keywords": ["paiement", "carte", "boleto"],
        "description": "Modes de paiement",
    },
    {
        "question": "Comment est mesurée la satisfaction client ?",
        "expected_keywords": ["note", "avis", "satisfait"],
        "description": "Satisfaction client",
    },
    {
        "question": "Performance des vendeurs",
        "expected_keywords": ["vendeur", "performance", "vente"],
        "description": "Évaluation vendeurs",
    },
]


def test_docs_search(client: QdrantClient, model: SentenceTransformer) -> list[dict]:
    """Teste la recherche sémantique sur la documentation métier."""
    logger.info("\n" + "=" * 60)
    logger.info("  TEST 3 : Recherche sémantique — Documentation métier")
    logger.info("=" * 60)

    # Vérifier que la collection existe
    collections = [c.name for c in client.get_collections().collections]
    if "business_docs" not in collections:
        logger.warning("  Collection 'business_docs' absente — test ignoré")
        logger.warning("  → Uploadez d'abord un document via /api/upload-docs ou le frontend")
        return []

    info = client.get_collection("business_docs")
    if info.points_count == 0:
        logger.warning("  Collection 'business_docs' vide — test ignoré")
        return []

    results = []

    for q in DOC_QUERIES:
        vec = model.encode(q["question"]).tolist()
        hits = client.search(
            collection_name="business_docs",
            query_vector=vec,
            limit=2,
        )

        # Vérifier si les mots-clés attendus apparaissent dans les résultats
        all_text = " ".join(h.payload.get("text", "").lower() for h in hits)
        found_kw = [kw for kw in q["expected_keywords"] if kw in all_text]
        missing_kw = [kw for kw in q["expected_keywords"] if kw not in all_text]

        if len(found_kw) >= len(q["expected_keywords"]) * 0.5:
            status = "PASS"
        elif found_kw:
            status = "PARTIAL"
        else:
            status = "FAIL"

        result = {
            "question": q["question"],
            "description": q["description"],
            "status": status,
            "expected_keywords": q["expected_keywords"],
            "found_keywords": found_kw,
        }
        results.append(result)

        # Affichage structuré
        icon = {"PASS": "[OK]", "PARTIAL": "[~~]", "FAIL": "[KO]"}[status]
        logger.info(f"\n  Q: \"{q['question']}\"")
        logger.info(f"     {icon} {q['description']}")
        logger.info(f"     Mots-clés attendus  : {q['expected_keywords']}")
        logger.info(f"     Mots-clés trouvés   : {found_kw}")
        if missing_kw:
            logger.info(f"     Mots-clés manquants : {missing_kw}")

        # Chunks retournés par Qdrant
        for i, h in enumerate(hits[:2]):
            source = h.payload.get("source", "?")
            page = h.payload.get("page", "")
            part = h.payload.get("part", "")
            text = h.payload.get("text", "")[:300]

            location = f"src={source}"
            if page:
                location += f", page {page}"
            if part:
                location += f", partie {part}"

            logger.info(f"\n     Chunk [{i+1}] ({location}) :")
            logger.info(f"     \"{text}\"")

    return results


# ══════════════════════════════════════════════════════════════════════════════
#  TEST 4 : Inspection des embeddings (sample)
# ══════════════════════════════════════════════════════════════════════════════

def test_inspect_points(client: QdrantClient):
    """Inspecte quelques points pour vérifier la qualité des payloads."""
    logger.info("\n" + "=" * 60)
    logger.info("  TEST 5 : Inspection des points (sample)")
    logger.info("=" * 60)

    for collection in ["schema_metadata", "business_docs"]:
        collections = [c.name for c in client.get_collections().collections]
        if collection not in collections:
            continue

        info = client.get_collection(collection)
        if info.points_count == 0:
            continue

        # Récupérer un échantillon via scroll
        points, _ = client.scroll(collection_name=collection, limit=3)

        logger.info(f"\n  Collection: {collection}")
        for p in points:
            payload = p.payload
            text = payload.get("text", "")[:200]
            ptype = payload.get("type", payload.get("source", "?"))
            vec_preview = p.vector[:5] if p.vector else "N/A"
            logger.info(f"    type={ptype} | text=\"{text}...\"")
            logger.info(f"    vector[0:5]={vec_preview}")

            # Vérifications basiques
            if not payload.get("text"):
                logger.warning(f"    [!] Point sans champ 'text' — qualité réduite")
            if p.vector and all(v == 0.0 for v in p.vector[:10]):
                logger.warning(f"    [!] Vecteur nul détecté — problème d'encoding")


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    logger.info("=" * 60)
    logger.info("  TEST COMPLET — Recherche sémantique & Vectorisation")
    logger.info("=" * 60)

    client, model = get_client_and_model()

    # Test 1 : Collections
    col_status = test_collections(client)

    # Test 2 : Schema search (seulement si la collection existe)
    schema_results = []
    if col_status.get("schema_metadata", {}).get("count", 0) > 0:
        schema_results = test_schema_search(client, model)
    else:
        logger.warning("\n  Schema search ignoré — collection vide ou absente")
        logger.warning("  → Lancez d'abord le pipeline : POST /api/connect-db")

    # Test 3 : Docs search
    docs_results = test_docs_search(client, model)

    # Test 4 : Inspection
    test_inspect_points(client)

    # ── Résumé final ─────────────────────────────────────────────────────────
    logger.info("\n" + "=" * 60)
    logger.info("  RÉSUMÉ")
    logger.info("=" * 60)

    all_results = schema_results + docs_results
    if all_results:
        pass_count = sum(1 for r in all_results if r["status"] == "PASS")
        partial_count = sum(1 for r in all_results if r["status"] == "PARTIAL")
        fail_count = sum(1 for r in all_results if r["status"] == "FAIL")
        total = len(all_results)

        logger.info(f"  Schema : {len(schema_results)} tests")
        logger.info(f"  Docs   : {len(docs_results)} tests")
        logger.info(f"  PASS={pass_count}  PARTIAL={partial_count}  FAIL={fail_count}  Total={total}")

        if fail_count == 0:
            logger.success(f"\n  TOUS LES TESTS PASSENT ({pass_count} PASS, {partial_count} PARTIAL)")
        elif fail_count <= total * 0.2:
            logger.warning(f"\n  QUASI-OK — {fail_count} échec(s) sur {total}")
        else:
            logger.error(f"\n  PROBLÈME — {fail_count} échec(s) sur {total}")
    else:
        logger.warning("  Aucun test exécuté — vérifiez que les collections sont remplies")

    logger.info("")


if __name__ == "__main__":
    main()
