"""
graph.py — Pipeline LangGraph : GraphRAG Agent → SQL Agent

Assemble les deux nœuds dans un StateGraph séquentiel.
Usage :
    from agents.graph import run_pipeline_graph
    result = run_pipeline_graph(question, session_id, db_type, role)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langgraph.graph import StateGraph, END

from agents.state import AgentState, initial_state
from agents.graphrag_agent import graphrag_agent_node
from agents.sql_agent import sql_agent_node


# ── Construction du graphe ────────────────────────────────────────────────────

def _build_graph() -> StateGraph:
    g = StateGraph(AgentState)

    g.add_node("graphrag", graphrag_agent_node)
    g.add_node("sql",      sql_agent_node)

    g.set_entry_point("graphrag")
    g.add_edge("graphrag", "sql")
    g.add_edge("sql", END)

    return g.compile()


_graph = None

def get_graph():
    global _graph
    if _graph is None:
        _graph = _build_graph()
    return _graph


# ── Point d'entrée public ─────────────────────────────────────────────────────

def run_pipeline_graph(
    question: str,
    session_id: str,
    db_type: str = "postgresql",
    role: str = "analyst",
    user_id: str = "anonymous",
) -> dict:
    """
    Exécute le pipeline complet GraphRAG → SQL Agent.

    Retourne un dict avec :
        question, sql_query, sql_results, sql_error,
        entities, trace, messages
    """
    state = initial_state(
        question=question,
        session_id=session_id,
        user_id=user_id,
        role=role,
        db_type=db_type,
    )

    graph = get_graph()
    final_state = graph.invoke(state)

    return {
        "question":    final_state.get("question", question),
        "sql_query":   final_state.get("sql_query", ""),
        "sql_results": final_state.get("sql_results", []),
        "sql_error":   final_state.get("sql_error", ""),
        "entities":    final_state.get("entities", []),
        "trace":       final_state.get("trace", []),
        "messages":    final_state.get("messages", []),
    }
