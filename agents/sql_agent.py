"""
sql_agent.py — SQL Agent (Sprint 2)

Nœud StateGraph déterministe : reçoit un AgentState enrichi par le GraphRAG Agent
et produit une requête SQL exécutée sur la base de l'utilisateur.

Pipeline :
  [0] RBAC          — vérifie la permission "run_sql"
  [1] Engine        — récupère la connexion DB depuis ENGINE_STORE
  [2] Contexte      — assemble schéma + exemples + dialecte
  [3] Auto-correction — génère SQL, exécute, corrige sur erreur (max 3 tentatives)
  [4] Retour        — écrit sql_query, sql_results, sql_error dans le state
"""

import re
import sys
from pathlib import Path
from decimal import Decimal
from datetime import datetime, date

from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from sqlalchemy import text

from agents.state import AgentState, get_engine, require_permission
from db.qdrant_builder import store_query_example
from config.settings import settings


# ── Constantes ────────────────────────────────────────────────────────────────

MAX_RETRIES = 3
MAX_ROWS    = 500


# ── Dialectes SQL ─────────────────────────────────────────────────────────────

_DIALECT_INSTRUCTIONS: dict[str, str] = {
    "postgresql": """
- Utilise LIMIT N (pas TOP N) pour limiter les résultats.
- Les identifiants sensibles à la casse s'écrivent entre guillemets doubles : "NomColonne".
- Pour arrondir : ROUND(valeur::numeric, 2).
- Pour les comparaisons insensibles à la casse : ILIKE.
- Casts explicites : valeur::numeric, valeur::text.
- Les agrégations utilisent OVER() pour les fonctions fenêtre.
- Pour grouper/afficher par mois : utilise TO_CHAR(date_colonne, 'YYYY-MM') AS mois (pas DATE_TRUNC qui retourne un timestamp brut).
""",
    "mssql": """
- Utilise TOP N juste après SELECT pour limiter les résultats : SELECT TOP 10 ...
- N'utilise JAMAIS LIMIT — c'est une erreur de syntaxe en SQL Server.
- Les identifiants s'écrivent entre crochets : [nom_colonne], [nom_table].
- Pour les valeurs nulles : ISNULL(valeur, remplacement).
- Pour les conversions : CONVERT(type, valeur) ou CAST(valeur AS type).
- Les chaînes de caractères utilisent des guillemets simples uniquement.
- Pour la date courante : GETDATE().
""",
    "mysql": """
- Utilise LIMIT N pour limiter les résultats.
- Les identifiants s'écrivent entre backticks : `nom_colonne`.
- Pour les valeurs nulles : IFNULL(valeur, remplacement).
- Pour la date courante : NOW() ou CURDATE().
- Les comparaisons de chaînes sont insensibles à la casse par défaut.
""",
    "sqlite": """
- Utilise LIMIT N pour limiter les résultats.
- Pas de préfixe de schéma (pas de 'dbo.' ou 'public.').
- Pour les dates : strftime('%Y-%m-%d', date_colonne).
- Pour les valeurs nulles : IFNULL(valeur, remplacement) ou COALESCE.
- Pas de RIGHT JOIN ni de FULL OUTER JOIN.
""",
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_dialect_instructions(db_type: str) -> str:
    """Retourne les instructions SQL spécifiques au dialecte."""
    return _DIALECT_INSTRUCTIONS.get(db_type.lower(), "- Utilise une syntaxe SQL standard.")


def _build_schema_context_str(
    schema_context: list[dict],
    subgraph: dict,
) -> str:
    """
    Fusionne les résultats Qdrant (schema_metadata) et le sous-graphe Neo4j
    en un bloc texte lisible pour le prompt LLM.
    """
    parts = []

    # Résultats Qdrant — descriptions textuelles des tables/colonnes/FK
    if schema_context:
        parts.append("=== Schéma pertinent (recherche sémantique) ===")
        for item in schema_context:
            text_val = item.get("text", "")
            if text_val:
                parts.append(f"• {text_val}")

    # Sous-graphe Neo4j — nœuds tables et relations FK
    nodes = subgraph.get("nodes", []) if subgraph else []
    edges = subgraph.get("edges", []) if subgraph else []

    if nodes:
        parts.append("\n=== Tables identifiées (Knowledge Graph) ===")
        for node in nodes:
            name      = node.get("label") or node.get("id", "")
            row_count = node.get("row_count", 0)
            col_count = node.get("col_count", 0)
            columns   = node.get("columns", [])
            col_names = [c.get("name", "") for c in columns if c.get("name")]
            line = f"• Table '{name}' — {row_count} lignes, {col_count} colonnes"
            if col_names:
                line += f" : {', '.join(col_names)}"
            parts.append(line)

    if edges:
        parts.append("\n=== Relations (clés étrangères) ===")
        for edge in edges:
            src = edge.get("source", "")
            tgt = edge.get("target", "")
            fk  = edge.get("fk_column", "")
            ref = edge.get("ref_column", "")
            parts.append(f"• {src}.{fk} → {tgt}.{ref}  (JOIN possible)")

    return "\n".join(parts) if parts else "Aucun contexte de schéma disponible."


def _build_sql_examples_str(sql_examples: list[dict]) -> str:
    """
    Formate les exemples de requêtes passées en few-shot demonstrations.
    """
    if not sql_examples:
        return ""

    parts = ["=== Exemples de requêtes SQL similaires ==="]
    for ex in sql_examples:
        question  = ex.get("question", "")
        sql_query = ex.get("sql_query", "")
        score     = ex.get("score", 0)
        if question and sql_query:
            parts.append(f"\nQuestion : {question}  (similarité : {score:.2f})")
            parts.append(f"SQL :\n{sql_query}")

    return "\n".join(parts)


def _build_prompt(
    question: str,
    db_type: str,
    schema_str: str,
    examples_str: str,
    doc_context: list[dict],
    entities: list[str],
    error_context: str = "",
    attempt: int = 0,
) -> tuple[SystemMessage, HumanMessage]:
    """
    Assemble le prompt complet (system + human) pour la génération SQL.
    Sur les tentatives de retry, error_context contient les erreurs précédentes.
    """
    dialect_instructions = _get_dialect_instructions(db_type)

    # Contexte documentation métier
    doc_str = ""
    if doc_context:
        doc_parts = ["=== Documentation métier ==="]
        for chunk in doc_context:
            t = chunk.get("text", "")
            if t:
                doc_parts.append(f"• {t[:300]}")
        doc_str = "\n".join(doc_parts)

    # Fallback si aucune documentation métier n'est disponible
    if not doc_str:
        doc_str = """=== Documentation métier ===
• Aucune documentation métier uploadée. Utilise ton raisonnement général sur les données."""

    system_content = f"""Tu es un expert SQL spécialisé dans la génération de requêtes précises et optimisées.

## Règles de base
- Génère UNIQUEMENT la requête SQL, sans explication ni commentaire.
- Retourne le SQL dans un bloc ```sql ... ```.
- La requête doit être directement exécutable.
- N'utilise que les tables et colonnes qui existent dans le schéma fourni.
- Préfère les JOINs explicites (JOIN ... ON ...) aux sous-requêtes quand c'est possible.

## Règles métier
Les règles métier sont définies dans la documentation ci-dessous.
Applique-les strictement pour filtrer, agréger et interpréter les données.
Si aucune règle n'est documentée pour un cas précis, utilise ton raisonnement général.

## Dialecte SQL : {db_type.upper()}
{dialect_instructions}

## Schéma de la base de données
{schema_str}

{doc_str}

{examples_str}
"""

    # Message humain
    entities_str = ", ".join(entities) if entities else "non spécifiées"
    human_content = f"""Entités clés identifiées : {entities_str}

Question : {question}"""

    # Sur retry, ajouter le contexte d'erreur
    if error_context and attempt > 0:
        human_content += f"""

⚠️ TENTATIVES PRÉCÉDENTES ÉCHOUÉES :
{error_context}

Analyse l'erreur et génère une requête SQL corrigée."""

    return SystemMessage(content=system_content), HumanMessage(content=human_content)


def _extract_sql_from_response(response_text: str) -> str:
    """
    Extrait la requête SQL depuis la réponse du LLM.
    Gère les blocs ```sql```, ``` ```, et le SQL brut.
    """
    # Bloc ```sql ... ```
    match = re.search(r"```sql\s*(.*?)\s*```", response_text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    # Bloc générique ``` ... ```
    match = re.search(r"```\s*(.*?)\s*```", response_text, re.DOTALL)
    if match:
        candidate = match.group(1).strip()
        if re.match(r"(?i)^\s*(SELECT|WITH|INSERT|UPDATE|DELETE)", candidate):
            return candidate

    # SQL brut commençant par SELECT/WITH/etc.
    match = re.search(
        r"(?i)(SELECT|WITH|INSERT|UPDATE|DELETE)[\s\S]+",
        response_text
    )
    if match:
        return match.group(0).strip().rstrip(";")

    raise ValueError(f"Aucun SQL trouvé dans la réponse LLM : {response_text[:200]}")


def _serialize_row(row: dict) -> dict:
    """Convertit les types non-JSON-sérialisables en types Python natifs."""
    result = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            result[k] = float(v)
        elif isinstance(v, (datetime, date)):
            result[k] = v.isoformat()
        elif v is None:
            result[k] = None
        else:
            result[k] = v
    return result


def _execute_sql(
    engine,
    sql: str,
    db_type: str,
    max_rows: int = MAX_ROWS,
) -> tuple[list[dict], str]:
    """
    Exécute une requête SQL via SQLAlchemy text().
    Retourne (résultats, "") en cas de succès ou ([], message_erreur) en cas d'échec.
    """
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            columns = list(result.keys())
            rows = result.fetchmany(max_rows)
            data = [_serialize_row(dict(zip(columns, row))) for row in rows]
        return data, ""
    except Exception as e:
        error_msg = str(e)
        # Nettoyer le message d'erreur (enlever les parties trop verbeuses)
        if "\n" in error_msg:
            error_msg = error_msg.split("\n")[0]
        return [], error_msg


def _store_to_memory(question: str, sql_query: str, results: list[dict]) -> None:
    """
    Stocke la requête réussie dans Qdrant query_examples (fire-and-forget).
    Ne bloque jamais le pipeline en cas d'erreur.
    """
    try:
        col_names = list(results[0].keys()) if results else []
        summary = f"{len(results)} lignes retournées. Colonnes : {', '.join(col_names)}"
        store_query_example(
            question=question,
            sql_query=sql_query,
            result_summary=summary,
            validated=True,
        )
        logger.debug(f"sql_agent: requête stockée en mémoire long terme")
    except Exception as e:
        logger.warning(f"sql_agent: échec stockage mémoire (ignoré) — {e}")


# ── Nœud principal ────────────────────────────────────────────────────────────

def sql_agent_node(state: AgentState) -> dict:
    """
    Nœud SQL Agent pour LangGraph StateGraph.

    Lit depuis le state :
        session_id, db_type, question, entities,
        schema_context, sql_examples, subgraph, doc_context,
        permissions, role

    Écrit dans le state (patch retourné) :
        sql_query, sql_results, sql_error,
        trace (append), messages (append)
    """
    trace_additions:    list[str]  = []
    sql_query:          str        = ""
    sql_results:        list[dict] = []
    sql_error:          str        = ""

    # ── [0] RBAC ──────────────────────────────────────────────────────────────
    err = require_permission(state, "run_sql", "SQL Agent")
    if err:
        logger.warning(f"sql_agent: {err}")
        return {
            "sql_query":   "",
            "sql_results": [],
            "sql_error":   err,
            "trace":       [f"sql_agent: permission refusée — rôle '{state.get('role')}'"],
            "messages":    [{"role": "assistant", "content": err}],
        }

    # ── [1] Engine ────────────────────────────────────────────────────────────
    engine = get_engine(state["session_id"])
    if engine is None:
        msg = "SQL Agent : aucune connexion de base de données active pour cette session."
        logger.error(msg)
        return {
            "sql_query":   "",
            "sql_results": [],
            "sql_error":   msg,
            "trace":       ["sql_agent: engine introuvable"],
            "messages":    [{"role": "assistant", "content": msg}],
        }

    trace_additions.append(f"sql_agent: engine {state.get('db_type', '?')} récupéré")

    # ── [2] Assemblage du contexte ────────────────────────────────────────────
    schema_str   = _build_schema_context_str(
        state.get("schema_context", []),
        state.get("subgraph", {}),
    )
    examples_str = _build_sql_examples_str(state.get("sql_examples", []))

    # ── [3] Init LLM ──────────────────────────────────────────────────────────
    llm = ChatOpenAI(
        model=settings.azure_openai_deployment,
        base_url=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        temperature=0,
        max_tokens=1024,
    )

    # ── [4] Boucle auto-correction ────────────────────────────────────────────
    error_context    = ""
    all_errors:list  = []

    for attempt in range(MAX_RETRIES):
        trace_additions.append(f"sql_agent: tentative {attempt + 1}/{MAX_RETRIES}")
        logger.info(f"sql_agent: tentative {attempt + 1}/{MAX_RETRIES}")

        # Construire le prompt
        system_msg, human_msg = _build_prompt(
            question     = state["question"],
            db_type      = state.get("db_type", "postgresql"),
            schema_str   = schema_str,
            examples_str = examples_str,
            doc_context  = state.get("doc_context", []),
            entities     = state.get("entities", []),
            error_context= error_context,
            attempt      = attempt,
        )

        # Appel LLM
        try:
            response  = llm.invoke([system_msg, human_msg])
            sql_query = _extract_sql_from_response(response.content)
            logger.info(f"sql_agent: SQL généré —\n{sql_query}")
        except Exception as e:
            sql_error     = f"Erreur génération LLM : {e}"
            error_context = f"Tentative {attempt + 1} — Erreur LLM : {e}\n"
            all_errors.append(error_context)
            trace_additions.append(f"sql_agent: erreur LLM tentative {attempt + 1} — {str(e)[:80]}")
            continue

        # Exécution SQL
        sql_results, sql_error = _execute_sql(engine, sql_query, state.get("db_type", ""))

        if not sql_error:
            # Succès
            _store_to_memory(state["question"], sql_query, sql_results)
            trace_additions.append(
                f"sql_agent: succès tentative {attempt + 1} — "
                f"{len(sql_results)} lignes retournées"
            )
            logger.success(f"sql_agent: succès — {len(sql_results)} lignes")
            break
        else:
            # Échec → enrichir le contexte d'erreur pour le prochain essai
            err_entry = (
                f"Tentative {attempt + 1} :\n"
                f"SQL :\n{sql_query}\n"
                f"Erreur : {sql_error}"
            )
            all_errors.append(err_entry)
            error_context = "\n\n".join(all_errors)
            trace_additions.append(
                f"sql_agent: échec tentative {attempt + 1} — {sql_error[:100]}"
            )
            logger.warning(f"sql_agent: tentative {attempt + 1} échouée — {sql_error}")

    # ── [5] Retour du patch state ─────────────────────────────────────────────
    if sql_error:
        answer = (
            f"Je n'ai pas pu exécuter la requête après {MAX_RETRIES} tentatives.\n"
            f"Dernière erreur : {sql_error}"
        )
    else:
        answer = f"Requête exécutée avec succès — {len(sql_results)} résultats."

    return {
        "sql_query":   sql_query,
        "sql_results": sql_results,
        "sql_error":   sql_error,
        "trace":       trace_additions,
        "messages":    [{"role": "assistant", "content": answer}],
    }
