"""
graphrag_agent.py — GraphRAG Agent (Sprint 2)

Nœud StateGraph déterministe : enrichit le state avec le contexte
nécessaire au SQL Agent (schéma, exemples, docs, sous-graphe Neo4j).

Pipeline :
  [0] RBAC           — vérifie "access_qdrant" et "access_neo4j"
  [1] Entités        — extrait les mots-clés de la question
  [2] Qdrant search  — schema_metadata + business_docs + query_examples
  [3] Neo4j subgraph — tables pertinentes + leurs relations FK
  [4] Retour         — écrit doc_context, schema_context, sql_examples,
                       subgraph, entities dans le state
"""

import re
import sys
from pathlib import Path

from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.state import AgentState, require_permission
from config.settings import settings


# ── Constantes ────────────────────────────────────────────────────────────────

TOP_K_SCHEMA   = 10   # nb de chunks schéma récupérés depuis Qdrant
TOP_K_DOCS     = 5    # nb de chunks docs métier
TOP_K_EXAMPLES = 3    # nb d'exemples SQL similaires
TOP_K_TABLES   = 8    # nb max de tables dans le sous-graphe Neo4j


# ── Helpers Qdrant ────────────────────────────────────────────────────────────

def _qdrant_search(collection: str, question: str, top_k: int) -> list[dict]:
    """
    Recherche sémantique dans une collection Qdrant.
    Retourne [] si la collection n'existe pas ou si Qdrant est inaccessible.
    """
    try:
        from qdrant_client import QdrantClient
        from sentence_transformers import SentenceTransformer

        qdrant = QdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
            timeout=10,
        )

        # Vérifier que la collection existe
        collections = [c.name for c in qdrant.get_collections().collections]
        if collection not in collections:
            logger.debug(f"graphrag: collection '{collection}' absente — ignorée")
            return []

        model = SentenceTransformer("intfloat/multilingual-e5-base")
        vec = model.encode(f"query: {question}").tolist()

        results = qdrant.search(
            collection_name=collection,
            query_vector=vec,
            limit=top_k,
            score_threshold=0.3,
        )

        return [
            {
                "text":  r.payload.get("text", ""),
                "score": round(r.score, 4),
                **{k: v for k, v in r.payload.items() if k != "text"},
            }
            for r in results
        ]

    except Exception as e:
        logger.warning(f"graphrag: Qdrant '{collection}' inaccessible — {e}")
        return []


def _search_query_examples(question: str, top_k: int) -> list[dict]:
    """Recherche des exemples SQL similaires dans query_examples."""
    try:
        from db.qdrant_builder import search_similar_queries
        return search_similar_queries(question, top_k=top_k)
    except Exception as e:
        logger.warning(f"graphrag: search_similar_queries échoué — {e}")
        return []


# ── Helpers Neo4j ─────────────────────────────────────────────────────────────

def _neo4j_subgraph(entities: list[str], top_k: int = TOP_K_TABLES) -> dict:
    """
    Extrait depuis Neo4j les tables pertinentes pour les entités données,
    avec leurs colonnes et leurs relations FK.

    Retourne {"nodes": [...], "edges": [...]} ou {"nodes": [], "edges": []} si
    Neo4j est inaccessible.
    """
    try:
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )

        nodes: list[dict] = []
        edges: list[dict] = []

        with driver.session() as session:

            # ── 1. Tables pertinentes — correspondance approximative sur le nom ──
            # On cherche les tables dont le nom contient un des mots-clés (insensible à la casse)
            if entities:
                # Requête Cypher : tables dont le nom contient un mot-clé
                # ou dont une colonne contient un mot-clé
                cypher_tables = """
                    MATCH (t:Table)
                    WHERE ANY(keyword IN $keywords WHERE
                        toLower(t.name) CONTAINS toLower(keyword)
                    )
                    RETURN t.name AS name,
                           t.row_count AS row_count,
                           t.column_count AS col_count
                    LIMIT $limit
                """
                result = session.run(
                    cypher_tables,
                    keywords=entities,
                    limit=top_k,
                )
                table_names = []
                for record in result:
                    table_names.append(record["name"])

                # Si aucun match exact, prendre toutes les tables (max top_k)
                if not table_names:
                    result = session.run(
                        "MATCH (t:Table) RETURN t.name AS name, t.row_count AS row_count, t.column_count AS col_count LIMIT $limit",
                        limit=top_k,
                    )
                    table_names = [r["name"] for r in result]
            else:
                # Pas d'entités → toutes les tables
                result = session.run(
                    "MATCH (t:Table) RETURN t.name AS name LIMIT $limit",
                    limit=top_k,
                )
                table_names = [r["name"] for r in result]

            # ── 2. Ajouter les tables liées par FK aux tables trouvées ──
            if table_names:
                cypher_related = """
                    MATCH (t1:Table)-[:RELATES_TO]->(t2:Table)
                    WHERE t1.name IN $names OR t2.name IN $names
                    RETURN DISTINCT t2.name AS name
                """
                result = session.run(cypher_related, names=table_names)
                for record in result:
                    n = record["name"]
                    if n not in table_names:
                        table_names.append(n)
                        if len(table_names) >= top_k:
                            break

            # ── 3. Récupérer les colonnes pour chaque table ──
            for tname in table_names:
                cypher_cols = """
                    MATCH (t:Table {name: $name})-[:HAS_COLUMN]->(c:Column)
                    RETURN t.row_count AS row_count, t.column_count AS col_count,
                           c.name AS col_name, c.data_type AS col_type, c.is_primary_key AS is_pk
                    ORDER BY c.name
                """
                result = session.run(cypher_cols, name=tname)
                columns = []
                row_count = 0
                col_count = 0
                for record in result:
                    row_count = record["row_count"] or 0
                    col_count = record["col_count"] or 0
                    columns.append({
                        "name": record["col_name"],
                        "type": record["col_type"],
                        "pk":   record["is_pk"],
                    })

                nodes.append({
                    "id":        tname,
                    "label":     tname,
                    "row_count": row_count,
                    "col_count": col_count,
                    "columns":   columns,
                })

            # ── 4. Récupérer les FK entre les tables sélectionnées ──
            if table_names:
                cypher_fk = """
                    MATCH (t1:Table)-[r:RELATES_TO]->(t2:Table)
                    WHERE t1.name IN $names AND t2.name IN $names
                    RETURN t1.name AS source, t2.name AS target,
                           r.via_column AS fk_column, r.references AS ref_column
                """
                result = session.run(cypher_fk, names=table_names)
                for record in result:
                    edges.append({
                        "source":     record["source"],
                        "target":     record["target"],
                        "fk_column":  record["fk_column"],
                        "ref_column": record["ref_column"],
                    })

        driver.close()
        logger.debug(f"graphrag: neo4j subgraph — {len(nodes)} tables, {len(edges)} FK")
        return {"nodes": nodes, "edges": edges}

    except Exception as e:
        logger.warning(f"graphrag: Neo4j inaccessible — {e}")
        return {"nodes": [], "edges": []}


# ── Extraction d'entités (légère, sans LLM) ───────────────────────────────────

def _extract_entities(question: str) -> list[str]:
    """
    Extrait les mots significatifs de la question comme entités.
    Approche simple (sans LLM) : tokens filtrés par longueur et stop-words.
    L'orchestrateur peut enrichir ce champ avec un vrai NER plus tard.
    """
    stop_words = {
        "les", "des", "une", "un", "le", "la", "de", "du", "en", "et", "ou",
        "avec", "pour", "par", "sur", "dans", "qui", "que", "quoi", "quels",
        "quelles", "quel", "quelle", "sont", "est", "ont", "avoir", "être",
        "plus", "moins", "total", "nombre", "combien", "liste", "donner",
        "montrer", "afficher", "the", "of", "in", "and", "or", "for", "with",
        "what", "which", "how", "many", "show", "list", "get", "find", "all",
    }

    tokens = re.findall(r"[a-zA-ZÀ-ÿ_]{3,}", question.lower())
    entities = [t for t in tokens if t not in stop_words]

    # Dédupliquer en conservant l'ordre
    seen = set()
    unique = []
    for e in entities:
        if e not in seen:
            seen.add(e)
            unique.append(e)

    return unique[:10]  # max 10 entités


# ── Nœud principal ────────────────────────────────────────────────────────────

def graphrag_agent_node(state: AgentState) -> dict:
    """
    Nœud GraphRAG Agent pour LangGraph StateGraph.

    Lit depuis le state :
        session_id, question, permissions, role

    Écrit dans le state (patch retourné) :
        entities, schema_context, doc_context, sql_examples,
        subgraph, trace (append), messages (append)
    """
    trace_additions: list[str] = []

    # ── [0] RBAC ──────────────────────────────────────────────────────────────
    # On continue même si Qdrant/Neo4j sont inaccessibles (dégradé gracieux)
    # mais on log si les permissions manquent
    qdrant_err = require_permission(state, "access_qdrant", "GraphRAG Agent")
    neo4j_err  = require_permission(state, "access_neo4j",  "GraphRAG Agent")

    if qdrant_err and neo4j_err:
        # Les deux bloqués → retour minimal
        msg = f"GraphRAG Agent : permissions refusées ({state.get('role')})"
        return {
            "entities":       [],
            "schema_context": [],
            "doc_context":    [],
            "sql_examples":   [],
            "subgraph":       {"nodes": [], "edges": []},
            "trace":          [f"graphrag: permissions refusées — rôle '{state.get('role')}'"],
            "messages":       [{"role": "assistant", "content": msg}],
        }

    question = state.get("question", "")
    logger.info(f"graphrag: question reçue — '{question[:80]}'")

    # ── [1] Extraction d'entités ──────────────────────────────────────────────
    entities = _extract_entities(question)
    trace_additions.append(f"graphrag: entités extraites — {entities}")
    logger.debug(f"graphrag: entités — {entities}")

    # ── [2] Recherches Qdrant ─────────────────────────────────────────────────
    schema_context: list[dict] = []
    doc_context:    list[dict] = []
    sql_examples:   list[dict] = []

    if not qdrant_err:
        logger.info("graphrag: recherche Qdrant...")

        schema_context = _qdrant_search("schema_metadata", question, TOP_K_SCHEMA)
        trace_additions.append(f"graphrag: schema_context — {len(schema_context)} chunks")

        doc_context = _qdrant_search("business_docs", question, TOP_K_DOCS)
        trace_additions.append(f"graphrag: doc_context — {len(doc_context)} chunks")

        sql_examples = _search_query_examples(question, TOP_K_EXAMPLES)
        trace_additions.append(f"graphrag: sql_examples — {len(sql_examples)} exemples")

        logger.info(
            f"graphrag: Qdrant — schema:{len(schema_context)} "
            f"docs:{len(doc_context)} exemples:{len(sql_examples)}"
        )
    else:
        logger.warning(f"graphrag: Qdrant ignoré — {qdrant_err}")
        trace_additions.append("graphrag: Qdrant ignoré (permission refusée)")

    # ── [3] Sous-graphe Neo4j ─────────────────────────────────────────────────
    subgraph: dict = {"nodes": [], "edges": []}

    if not neo4j_err:
        logger.info("graphrag: extraction sous-graphe Neo4j...")
        subgraph = _neo4j_subgraph(entities)
        trace_additions.append(
            f"graphrag: subgraph — {len(subgraph['nodes'])} tables, "
            f"{len(subgraph['edges'])} FK"
        )
    else:
        logger.warning(f"graphrag: Neo4j ignoré — {neo4j_err}")
        trace_additions.append("graphrag: Neo4j ignoré (permission refusée)")

    # ── [4] Retour du patch state ─────────────────────────────────────────────
    logger.success(
        f"graphrag: enrichissement terminé — "
        f"entités:{len(entities)}, schema:{len(schema_context)}, "
        f"docs:{len(doc_context)}, exemples:{len(sql_examples)}, "
        f"tables_neo4j:{len(subgraph['nodes'])}"
    )

    return {
        "entities":       entities,
        "schema_context": schema_context,
        "doc_context":    doc_context,
        "sql_examples":   sql_examples,
        "subgraph":       subgraph,
        "trace":          trace_additions,
        "messages":       [],
    }
