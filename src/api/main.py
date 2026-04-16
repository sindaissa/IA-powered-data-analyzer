"""
main.py — Backend FastAPI (MVP Sprint 1).

Endpoints :
  POST /api/chat   — reçoit une question, retourne une réponse
  GET  /api/health  — vérification santé des services

Pour le Sprint 1, l'endpoint /chat fait une recherche sémantique
dans Qdrant + une requête SQL simple. Les vrais agents LangGraph
seront implémentés en Sprint 2.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg2
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from loguru import logger

from config.settings import settings

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="AI-Powered Data Analyzer", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Modèles Pydantic ─────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    answer: str
    sources: list[dict] = []
    sql_query: str | None = None

# ── Services (lazy init) ─────────────────────────────────────────────────────

_model = None
_qdrant = None

def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    return _model

def get_qdrant():
    global _qdrant
    if _qdrant is None:
        _qdrant = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
    return _qdrant

def get_pg():
    return psycopg2.connect(
        host=settings.postgres_host, port=settings.postgres_port,
        dbname=settings.postgres_db, user=settings.postgres_user,
        password=settings.postgres_password,
    )

# ── Helpers ───────────────────────────────────────────────────────────────────

def search_schema(question: str, top_k: int = 3) -> list[dict]:
    """Recherche sémantique dans les métadonnées du schéma."""
    model = get_model()
    qdrant = get_qdrant()
    vec = model.encode(question).tolist()
    results = qdrant.search(
        collection_name="schema_metadata",
        query_vector=vec,
        limit=top_k,
    )
    return [
        {"text": r.payload.get("text", ""), "score": round(r.score, 4),
         "type": r.payload.get("type", ""), "table": r.payload.get("table", "")}
        for r in results
    ]

def search_reviews(question: str, top_k: int = 3) -> list[dict]:
    """Recherche sémantique dans les reviews."""
    model = get_model()
    qdrant = get_qdrant()
    vec = model.encode(question).tolist()
    results = qdrant.search(
        collection_name="olist_reviews",
        query_vector=vec,
        limit=top_k,
    )
    return [
        {"text": r.payload.get("text", "")[:200],
         "score": round(r.score, 4),
         "review_score": r.payload.get("review_score"),
         "category": r.payload.get("category", "")}
        for r in results
    ]

# ── SQL prédéfinis pour le MVP ────────────────────────────────────────────────
# Sprint 2 : l'agent SQL génèrera des requêtes dynamiquement.
# Sprint 1 : on utilise une correspondance par mots-clés.

PREDEFINED_QUERIES = [
    {
        "keywords": ["combien", "commandes", "total", "nombre"],
        "sql": "SELECT COUNT(*) AS total_commandes FROM orders",
        "description": "Nombre total de commandes",
    },
    {
        "keywords": ["chiffre", "affaires", "revenue", "ventes", "ca"],
        "sql": """
            SELECT ROUND(SUM(oi.price + oi.freight_value)::numeric, 2) AS chiffre_affaires
            FROM order_items oi
            JOIN orders o ON o.order_id = oi.order_id
            WHERE o.order_status = 'delivered'
        """,
        "description": "Chiffre d'affaires total (commandes livrées)",
    },
    {
        "keywords": ["catégorie", "categorie", "category", "populaire", "top"],
        "sql": """
            SELECT ct.product_category_name_english AS categorie,
                   COUNT(*) AS nb_ventes,
                   ROUND(SUM(oi.price)::numeric, 2) AS total_ventes
            FROM order_items oi
            JOIN products p ON p.product_id = oi.product_id
            JOIN category_translation ct ON ct.product_category_name = p.product_category_name
            GROUP BY ct.product_category_name_english
            ORDER BY nb_ventes DESC
            LIMIT 10
        """,
        "description": "Top 10 catégories par nombre de ventes",
    },
    {
        "keywords": ["ville", "city", "région", "region", "géographie"],
        "sql": """
            SELECT c.customer_state AS etat,
                   COUNT(o.order_id) AS nb_commandes,
                   ROUND(SUM(oi.price)::numeric, 2) AS total_ventes
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            JOIN order_items oi ON oi.order_id = o.order_id
            GROUP BY c.customer_state
            ORDER BY nb_commandes DESC
            LIMIT 10
        """,
        "description": "Top 10 états par volume de commandes",
    },
    {
        "keywords": ["note", "score", "satisfaction", "review", "avis"],
        "sql": """
            SELECT review_score, COUNT(*) AS nombre,
                   ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 1) AS pourcentage
            FROM order_reviews
            GROUP BY review_score
            ORDER BY review_score DESC
        """,
        "description": "Distribution des notes de satisfaction",
    },
    {
        "keywords": ["météo", "meteo", "weather", "température", "temperature", "pluie"],
        "sql": """
            SELECT city_name,
                   ROUND(AVG(temperature_mean)::numeric, 1) AS temp_moy,
                   ROUND(AVG(precipitation_sum)::numeric, 1) AS precip_moy,
                   ROUND(AVG(windspeed_max)::numeric, 1) AS vent_moy
            FROM weather_daily wd
            JOIN weather_cities wc ON wc.city_id = wd.city_id
            GROUP BY city_name
            ORDER BY temp_moy DESC
        """,
        "description": "Météo moyenne par ville",
    },
    {
        "keywords": ["pib", "gdp", "économi", "economi", "inflation", "chômage", "chomage"],
        "sql": """
            SELECT ei.name_fr, ed.year, ROUND(ed.value::numeric, 2) AS valeur, ei.unit
            FROM economic_data ed
            JOIN economic_indicators ei ON ei.indicator_id = ed.indicator_id
            WHERE ed.year >= 2020
            ORDER BY ei.name_fr, ed.year
        """,
        "description": "Indicateurs économiques du Brésil (depuis 2020)",
    },
    {
        "keywords": ["vendeur", "seller", "meilleur"],
        "sql": """
            SELECT s.seller_city, s.seller_state,
                   COUNT(DISTINCT oi.order_id) AS nb_commandes,
                   ROUND(SUM(oi.price)::numeric, 2) AS total_ventes
            FROM order_items oi
            JOIN sellers s ON s.seller_id = oi.seller_id
            GROUP BY s.seller_city, s.seller_state
            ORDER BY total_ventes DESC
            LIMIT 10
        """,
        "description": "Top 10 villes vendeurs par ventes",
    },
]

def find_matching_query(question: str) -> dict | None:
    """Trouve la requête prédéfinie qui correspond le mieux à la question."""
    q_lower = question.lower()
    best_match = None
    best_score = 0
    for pq in PREDEFINED_QUERIES:
        score = sum(1 for kw in pq["keywords"] if kw in q_lower)
        if score > best_score:
            best_score = score
            best_match = pq
    return best_match if best_score > 0 else None

def execute_sql(sql: str) -> list[dict]:
    """Exécute une requête SQL et retourne les résultats."""
    conn = get_pg()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            columns = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
            return [dict(zip(columns, row)) for row in rows]
    finally:
        conn.close()

def format_results(results: list[dict], description: str) -> str:
    """Formate les résultats SQL en texte lisible."""
    if not results:
        return f"{description}\n\nAucun résultat trouvé."

    lines = [f"**{description}**\n"]

    # Si un seul résultat avec une seule valeur
    if len(results) == 1 and len(results[0]) == 1:
        key, val = list(results[0].items())[0]
        return f"**{description}**\n\n{key} : **{val:,}**" if isinstance(val, (int, float)) else f"**{description}**\n\n{key} : **{val}**"

    # Si un seul résultat
    if len(results) == 1:
        for key, val in results[0].items():
            if isinstance(val, float):
                lines.append(f"- {key} : **{val:,.2f}**")
            elif isinstance(val, int):
                lines.append(f"- {key} : **{val:,}**")
            else:
                lines.append(f"- {key} : **{val}**")
        return "\n".join(lines)

    # Tableau pour plusieurs résultats
    headers = list(results[0].keys())
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in results[:15]:  # limiter à 15 lignes
        vals = []
        for h in headers:
            v = row[h]
            if isinstance(v, float):
                vals.append(f"{v:,.2f}")
            elif isinstance(v, int):
                vals.append(f"{v:,}")
            else:
                vals.append(str(v) if v else "—")
        lines.append("| " + " | ".join(vals) + " |")

    if len(results) > 15:
        lines.append(f"\n*...et {len(results) - 15} autres résultats*")

    return "\n".join(lines)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    """Vérifie la santé des services."""
    status = {"api": "ok"}
    try:
        conn = get_pg()
        conn.cursor().execute("SELECT 1")
        conn.close()
        status["postgresql"] = "ok"
    except Exception as e:
        status["postgresql"] = f"error: {e}"

    try:
        qdrant = get_qdrant()
        qdrant.get_collections()
        status["qdrant"] = "ok"
    except Exception as e:
        status["qdrant"] = f"error: {e}"

    return status


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """
    MVP Chat — Sprint 1.
    1. Cherche une requête SQL prédéfinie correspondant à la question
    2. Si trouvée → exécute et formate
    3. Sinon → recherche sémantique dans les reviews + schéma
    """
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question vide")

    logger.info(f"Question: {question}")

    # 1. Essayer les requêtes prédéfinies
    match = find_matching_query(question)
    if match:
        try:
            results = execute_sql(match["sql"])
            answer = format_results(results, match["description"])
            return ChatResponse(
                answer=answer,
                sql_query=match["sql"].strip(),
                sources=[{"type": "sql", "description": match["description"]}],
            )
        except Exception as e:
            logger.error(f"Erreur SQL: {e}")
            return ChatResponse(answer=f"Erreur lors de l'exécution de la requête : {e}")

    # 2. Recherche sémantique dans les reviews
    review_results = search_reviews(question, top_k=3)
    schema_results = search_schema(question, top_k=2)

    # Construire la réponse
    parts = []
    sources = []

    if review_results and review_results[0]["score"] > 0.4:
        parts.append("**Reviews clients pertinentes :**\n")
        for i, r in enumerate(review_results):
            stars = "⭐" * (r["review_score"] or 0)
            parts.append(f"{i+1}. {stars} ({r['category']}) — _{r['text']}_")
            sources.append({"type": "review", "score": r["score"],
                           "category": r["category"]})

    if schema_results and schema_results[0]["score"] > 0.3:
        parts.append("\n**Informations sur le schéma :**\n")
        for r in schema_results:
            parts.append(f"- {r['text']}")
            sources.append({"type": "schema", "score": r["score"],
                           "table": r["table"]})

    if not parts:
        parts.append(
            "Je n'ai pas trouvé de résultat précis pour votre question. "
            "Essayez de poser une question sur :\n"
            "- Les commandes, ventes, catégories\n"
            "- La satisfaction client (reviews)\n"
            "- La météo des villes brésiliennes\n"
            "- Les indicateurs économiques (PIB, inflation)\n"
            "- Les vendeurs et leur performance"
        )

    return ChatResponse(
        answer="\n".join(parts),
        sources=sources,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
