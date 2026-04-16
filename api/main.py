"""
main.py — Backend FastAPI.

Endpoints :
  POST /api/chat        — reçoit une question, retourne une réponse
  GET  /api/health      — vérification santé des services
  POST /api/connect-db  — connecter une base externe et lancer le pipeline
  POST /api/upload-files — uploader des fichiers (CSV/Excel/JSON)
  POST /api/upload-docs  — uploader de la documentation métier (PDF/TXT/MD)
  GET  /api/pipeline-status — état du dernier pipeline exécuté
"""

import sys
import shutil
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from decimal import Decimal
import psycopg2
from qdrant_client import QdrantClient
from loguru import logger

from config.settings import settings
from db.pipeline import run_pipeline
from db.doc_processor import process_document
from db.qdrant_builder import vectorize_business_docs
from agents.state import set_engine, ENGINE_STORE
from agents.graph import run_pipeline_graph

# ── App ───────────────────────────────────────────────────────────────────────
UPLOAD_DIR = Path(tempfile.gettempdir()) / "pfe_uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Précharge le modèle SentenceTransformer au démarrage pour éviter le timeout."""
    from db.qdrant_builder import get_model
    logger.info("Préchargement du modèle SentenceTransformer...")
    get_model()
    logger.success("Modèle prêt.")
    yield


app = FastAPI(title="AI-Powered Data Analyzer", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://localhost:8502", "http://localhost:8503", "http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Modèles Pydantic ─────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question: str
    user_id: str = "anonymous"

class ChatResponse(BaseModel):
    answer: str
    sources: list[dict] = []
    sql_query: str | None = None

class ConnectDBRequest(BaseModel):
    db_type: str
    host: str = "localhost"
    port: int | None = None
    database: str
    user: str
    password: str
    user_id: str = "anonymous"

# État du dernier pipeline
_pipeline_result: dict | None = None

# Session active (db_type + session_id liés à la dernière connexion)
_active_session: dict = {"session_id": "default", "db_type": "postgresql"}

# ── Services (lazy init) ─────────────────────────────────────────────────────

_qdrant = None

def get_model():
    """Réutilise le modèle déjà chargé par qdrant_builder (pas de doublon)."""
    from db.qdrant_builder import get_model as _get_model
    return _get_model()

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
    vec = model.encode(f"query: {question}").tolist()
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
    try:
        qdrant = get_qdrant()
        # Vérifier que la collection existe
        collections = [c.name for c in qdrant.get_collections().collections]
        if "olist_reviews" not in collections:
            return []
        model = get_model()
        vec = model.encode(f"query: {question}").tolist()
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
    except Exception as e:
        logger.error(f"Erreur recherche reviews: {e}")
        return []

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
        return f"**{description}**\n\n{key} : **{val:,}**" if isinstance(val, (int, float, Decimal)) else f"**{description}**\n\n{key} : **{val}**"

    # Si un seul résultat
    if len(results) == 1:
        for key, val in results[0].items():
            if isinstance(val, (float, Decimal)):
                lines.append(f"- {key} : **{float(val):,.2f}**")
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
            if isinstance(v, (float, Decimal)):
                vals.append(f"{float(v):,.2f}")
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
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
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
    Sprint 2 — Pipeline IA complet : GraphRAG Agent → SQL Agent.
    """
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question vide")

    logger.info(f"chat: question reçue — '{question}'")

    session_id = _active_session["session_id"]
    db_type    = _active_session["db_type"]

    # Vérifier qu'une DB est connectée
    if session_id not in ENGINE_STORE:
        raise HTTPException(
            status_code=400,
            detail="Aucune base de données connectée. Connectez d'abord une base depuis 'Source de données'.",
        )

    try:
        result = run_pipeline_graph(
            question=question,
            session_id=session_id,
            db_type=db_type,
            role="analyst",
            user_id=req.user_id,
        )
    except Exception as e:
        logger.error(f"chat: erreur pipeline — {e}")
        raise HTTPException(status_code=500, detail=str(e))

    sql_error   = result.get("sql_error", "")
    sql_query   = result.get("sql_query", "")
    sql_results = result.get("sql_results", [])

    # Formater la réponse
    if sql_error:
        answer = (
            f"Je n'ai pas pu répondre à votre question après plusieurs tentatives.\n\n"
            f"**Erreur :** {sql_error}"
        )
    elif sql_results:
        answer = format_results(sql_results, question)
    else:
        answer = "La requête a été exécutée mais n'a retourné aucun résultat."

    sources = [{"type": "schema", "table": n} for n in result.get("entities", [])]

    return ChatResponse(
        answer=answer,
        sql_query=sql_query if sql_query else None,
        sources=sources,
    )


# ── Pipeline Endpoints ────────────────────────────────────────────────────────

@app.post("/api/connect-db")
def connect_db(req: ConnectDBRequest):
    """Connecte une base de données externe et lance le pipeline automatique."""
    global _pipeline_result, _active_session
    logger.info(f"Connexion demandée : {req.db_type}://{req.host}:{req.port}/{req.database}")

    try:
        result = run_pipeline(
            db_type=req.db_type,
            host=req.host,
            port=req.port,
            database=req.database,
            user=req.user,
            password=req.password,
        )
        _pipeline_result = result
        if result["status"] != "success":
            raise HTTPException(status_code=500, detail=result.get("error", "Pipeline échoué"))

        # Enregistrer l'engine dans ENGINE_STORE pour les agents
        engine = result.get("engine")
        if engine is not None:
            session_id = f"{req.user_id}_{req.db_type}_{req.database}"
            set_engine(session_id, engine)
            _active_session["session_id"] = session_id
            _active_session["db_type"]    = req.db_type
            _active_session["user_id"]    = req.user_id
            logger.info(f"Engine enregistré pour session '{session_id}'")

        return {
            "status": result["status"],
            "tables": result.get("tables", []),
            "neo4j": result.get("neo4j") or {"tables": 0, "columns": 0, "relations": 0},
            "qdrant": result.get("qdrant") or {"schema_count": 0, "docs_count": 0},
            "files_ingested": result.get("files_ingested", []),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur connect-db : {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload-files")
async def upload_files(files: list[UploadFile] = File(...)):
    """Upload de fichiers (CSV, Excel, JSON) → pipeline automatique."""
    import asyncio
    global _pipeline_result
    saved_paths = []

    try:
        for f in files:
            safe_name = Path(f.filename).name  # prevent path traversal
            dest = UPLOAD_DIR / safe_name
            with open(dest, "wb") as buf:
                shutil.copyfileobj(f.file, buf)
            saved_paths.append(str(dest))
            logger.info(f"Fichier sauvegardé : {dest}")

        def _run():
            return run_pipeline(files=saved_paths)

        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(None, _run)
        _pipeline_result = result
        if result["status"] != "success":
            raise HTTPException(status_code=500, detail=result.get("error", "Pipeline échoué"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur upload-files : {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        for p in saved_paths:
            try:
                Path(p).unlink(missing_ok=True)
            except Exception:
                pass


@app.post("/api/upload-docs")
async def upload_docs(docs: list[UploadFile] = File(...)):
    """Upload de documentation métier (PDF, TXT, MD) → vectorisation."""
    import asyncio

    saved_paths = []
    try:
        for f in docs:
            safe_name = Path(f.filename).name  # prevent path traversal
            dest = UPLOAD_DIR / safe_name
            with open(dest, "wb") as buf:
                shutil.copyfileobj(f.file, buf)
            saved_paths.append(str(dest))
            logger.info(f"Fichier sauvegardé : {dest}")

        def _process_and_vectorize():
            all_chunks = []
            for doc_path in saved_paths:
                logger.info(f"Traitement de {doc_path}...")
                chunks = process_document(doc_path)
                logger.info(f"  → {len(chunks)} chunks extraits")
                all_chunks.extend(chunks)
            docs_count = 0
            if all_chunks:
                logger.info(f"Vectorisation de {len(all_chunks)} chunks...")
                docs_count = vectorize_business_docs(all_chunks)
            return len(saved_paths), docs_count

        loop = asyncio.get_running_loop()
        files_processed, docs_count = await loop.run_in_executor(
            None, _process_and_vectorize
        )

        return {
            "status": "success",
            "files_processed": files_processed,
            "chunks_vectorized": docs_count,
        }
    except Exception as e:
        logger.error(f"Erreur upload-docs : {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        for p in saved_paths:
            try:
                Path(p).unlink(missing_ok=True)
            except Exception:
                pass


@app.get("/api/pipeline-status")
def pipeline_status():
    """Retourne l'état du dernier pipeline exécuté."""
    if _pipeline_result is None:
        return {"status": "no_pipeline", "message": "Aucun pipeline exécuté"}
    return _pipeline_result


@app.get("/api/graph")
def get_graph():
    """Retourne les nœuds et arêtes du Knowledge Graph depuis Neo4j."""
    try:
        from neo4j import GraphDatabase
        from config.settings import settings

        driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )

        nodes = []
        edges = []

        with driver.session() as session:
            # Tables + leurs colonnes
            result = session.run("""
                MATCH (t:Table)
                OPTIONAL MATCH (t)-[:HAS_COLUMN]->(c:Column)
                RETURN t.name AS table,
                       t.row_count AS row_count,
                       t.column_count AS column_count,
                       collect({
                           name: c.name,
                           type: c.data_type,
                           pk: c.is_primary_key
                       }) AS columns
            """)
            for record in result:
                nodes.append({
                    "id":         record["table"],
                    "label":      record["table"],
                    "row_count":  record["row_count"] or 0,
                    "col_count":  record["column_count"] or 0,
                    "columns":    record["columns"] or [],
                })

            # Relations FK entre tables
            result = session.run("""
                MATCH (t1:Table)-[r:RELATES_TO]->(t2:Table)
                RETURN t1.name AS source,
                       t2.name AS target,
                       r.via_column AS fk_column,
                       r.references AS ref_column
            """)
            for record in result:
                edges.append({
                    "source":     record["source"],
                    "target":     record["target"],
                    "fk_column":  record["fk_column"],
                    "ref_column": record["ref_column"],
                })

        driver.close()
        return {"nodes": nodes, "edges": edges}

    except Exception as e:
        logger.error(f"Erreur /api/graph : {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
