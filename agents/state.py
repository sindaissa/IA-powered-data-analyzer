"""
state.py — State LangGraph partagé entre tous les agents.

Ce state est le "fil conducteur" de toute la pipeline multi-agents.
Chaque agent lit depuis ce state et y écrit ses résultats.

Flux :
  Orchestrateur → GraphRAG Agent → SQL Agent → Analysis Agent
        ↑_______________mémoire conversationnelle_______________↑
"""

from typing import Any, Annotated
from typing_extensions import TypedDict
import operator

# ── Engine Store — SQLAlchemy engines hors du state (non sérialisables) ───────
# Clé : session_id  |  Valeur : SQLAlchemy Engine
ENGINE_STORE: dict[str, Any] = {}

def get_engine(session_id: str) -> Any | None:
    return ENGINE_STORE.get(session_id)

def set_engine(session_id: str, engine: Any) -> None:
    ENGINE_STORE[session_id] = engine


# ── Mémoire conversationnelle ─────────────────────────────────────────────────

class Message(TypedDict):
    role: str        # "user" | "assistant"
    content: str


# ── State principal ───────────────────────────────────────────────────────────

class AgentState(TypedDict):

    # ── Session & Sécurité (RBAC) ─────────────────────────────────────────────
    session_id:     str           # identifiant unique de la session
    user_id:        str           # identifiant de l'utilisateur
    role:           str           # "admin" | "analyst" | "viewer"
    permissions:    list[str]     # actions autorisées ex: ["read_data", "run_sql"]

    # ── Connexion base de données (définie au pipeline) ───────────────────────
    db_type:        str           # "postgresql" | "mssql" | "mysql" | "sqlite"
    # db_engine n'est PAS dans le state : SQLAlchemy Engine n'est pas sérialisable
    # Il est stocké dans ENGINE_STORE[session_id] côté API et passé directement aux agents

    # ── Question de l'utilisateur ─────────────────────────────────────────────
    question:       str           # question en langage naturel
    entities:       list[str]     # entités clés extraites par l'orchestrateur

    # ── Contexte GraphRAG (alimenté par le GraphRAG Agent) ───────────────────
    doc_context:    list[dict]    # chunks docs métier pertinents (Qdrant business_docs)
    schema_context: list[dict]    # tables/colonnes pertinentes (Qdrant schema_metadata)
    sql_examples:   list[dict]    # requêtes SQL similaires passées (Qdrant query_examples)
    subgraph:       dict          # sous-graphe Neo4j {nodes, edges}

    # ── SQL Agent ─────────────────────────────────────────────────────────────
    sql_query:      str           # requête SQL générée
    sql_results:    list[dict]    # résultats bruts de l'exécution
    sql_error:      str           # erreur SQL si échec (sinon "")

    # ── Analysis Agent ────────────────────────────────────────────────────────
    answer:         str           # réponse finale en langage naturel
    insights:       list[str]     # insights extraits des résultats
    recommendations: list[str]    # recommandations générées

    # ── Mémoire ───────────────────────────────────────────────────────────────
    # Annotation operator.add : chaque agent AJOUTE à la liste (pas de remplacement)
    messages: Annotated[list[Message], operator.add]   # historique session (court terme)

    # ── Traçabilité ───────────────────────────────────────────────────────────
    # Annotation operator.add : les étapes s'accumulent au fil du pipeline
    trace: Annotated[list[str], operator.add]          # log des actions ex: ["orchestrator: entités extraites", ...]
    error:          str           # erreur globale si pipeline échoué


# ── State initial (valeurs par défaut) ───────────────────────────────────────

def initial_state(
    question: str,
    session_id: str,
    user_id: str = "anonymous",
    role: str = "analyst",
    db_type: str = "",
) -> AgentState:
    """
    Crée un state initial propre pour une nouvelle question.
    À appeler depuis l'API à chaque nouvelle requête /chat.
    L'engine SQLAlchemy est récupéré via get_engine(session_id) par les agents.
    """
    return AgentState(
        # Session
        session_id=session_id,
        user_id=user_id,
        role=role,
        permissions=ROLE_PERMISSIONS.get(role, []),

        # DB
        db_type=db_type,

        # Question
        question=question,
        entities=[],

        # GraphRAG
        doc_context=[],
        schema_context=[],
        sql_examples=[],
        subgraph={"nodes": [], "edges": []},

        # SQL
        sql_query="",
        sql_results=[],
        sql_error="",

        # Analysis
        answer="",
        insights=[],
        recommendations=[],

        # Mémoire & trace
        messages=[],
        trace=[],
        error="",
    )


# ── RBAC — permissions par rôle ───────────────────────────────────────────────

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "admin": [
        "read_data",
        "run_sql",
        "write_data",
        "access_neo4j",
        "access_qdrant",
        "manage_users",
    ],
    "analyst": [
        "read_data",
        "run_sql",
        "access_neo4j",
        "access_qdrant",
    ],
    "viewer": [
        "read_data",
    ],
}


def check_permission(state: AgentState, permission: str) -> bool:
    """Vérifie si l'utilisateur a la permission requise."""
    return permission in state.get("permissions", [])


def require_permission(state: AgentState, permission: str, agent_name: str) -> str | None:
    """
    Retourne un message d'erreur si la permission manque, None sinon.
    Usage dans un agent :
        if err := require_permission(state, "run_sql", "SQL Agent"):
            return {**state, "error": err}
    """
    if not check_permission(state, permission):
        return (
            f"[{agent_name}] Permission refusée : '{permission}' "
            f"non accordée au rôle '{state.get('role', 'unknown')}'"
        )
    return None
