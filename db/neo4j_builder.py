"""
neo4j_builder.py — Construction automatique du Knowledge Graph depuis un schéma détecté.

Crée dans Neo4j :
  - Nœuds :Table pour chaque table (avec ses métadonnées)
  - Nœuds :Column pour chaque colonne
  - Relations :HAS_COLUMN (Table→Column)
  - Relations :FOREIGN_KEY (Column→Column) pour chaque FK
  - Relations :RELATES_TO (Table→Table) pour chaque FK

C'est un graphe du SCHÉMA, pas des données individuelles.
Pour la démo Olist on avait aussi les données — ici c'est générique.
"""

import sys
from pathlib import Path

from neo4j import GraphDatabase
from loguru import logger

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.settings import settings


def get_neo4j_driver():
    return GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )


def clear_graph(session):
    """Supprime tout le contenu du graphe Neo4j par batch (évite out of memory)."""
    while True:
        result = session.run(
            "MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) AS deleted"
        ).single()
        deleted = result["deleted"]
        if deleted == 0:
            break
        logger.debug(f"  Supprimé {deleted} nœuds...")
    logger.info("  Graphe Neo4j vidé")


def create_constraints(session):
    """Crée les contraintes d'unicité."""
    constraints = [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (t:Table) REQUIRE t.name IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (c:Column) REQUIRE c.full_name IS UNIQUE",
    ]
    for c in constraints:
        session.run(c)
    logger.info("  Contraintes créées")


def build_graph_from_schema(schema: dict, clear_existing: bool = True) -> dict:
    """
    Construit le Knowledge Graph dans Neo4j à partir d'un schéma détecté.

    Args:
        schema: Dictionnaire retourné par schema_detector.detect_schema()
        clear_existing: Si True, vide le graphe avant de construire

    Returns:
        {"tables": int, "columns": int, "relations": int}
    """
    logger.info("Construction du Knowledge Graph dans Neo4j...")

    driver = get_neo4j_driver()
    stats = {"tables": 0, "columns": 0, "relations": 0}

    with driver.session() as session:
        if clear_existing:
            clear_graph(session)
        create_constraints(session)

        # Créer les nœuds Table
        for table_name, table_info in schema["tables"].items():
            session.run(
                """
                MERGE (t:Table {name: $name})
                SET t.row_count = $row_count,
                    t.column_count = $col_count,
                    t.primary_keys = $pks
                """,
                name=table_name,
                row_count=table_info["row_count"],
                col_count=len(table_info["columns"]),
                pks=table_info["primary_keys"],
            )
            stats["tables"] += 1

            # Créer les nœuds Column + relation HAS_COLUMN
            for col in table_info["columns"]:
                full_name = f"{table_name}.{col['name']}"
                session.run(
                    """
                    MERGE (c:Column {full_name: $full_name})
                    SET c.name = $name,
                        c.table_name = $table_name,
                        c.data_type = $dtype,
                        c.nullable = $nullable,
                        c.is_primary_key = $is_pk
                    WITH c
                    MATCH (t:Table {name: $table_name})
                    MERGE (t)-[:HAS_COLUMN]->(c)
                    """,
                    full_name=full_name,
                    name=col["name"],
                    table_name=table_name,
                    dtype=str(col["type"]),
                    nullable=col["nullable"],
                    is_pk=col["primary_key"],
                )
                stats["columns"] += 1

        # Créer les relations FK
        for rel in schema["relations"]:
            from_full = f"{rel['from_table']}.{rel['from_column']}"
            to_full = f"{rel['to_table']}.{rel['to_column']}"

            # Relation Column → Column (FOREIGN_KEY)
            session.run(
                """
                MATCH (c1:Column {full_name: $from_full})
                MATCH (c2:Column {full_name: $to_full})
                MERGE (c1)-[:FOREIGN_KEY]->(c2)
                """,
                from_full=from_full,
                to_full=to_full,
            )

            # Relation Table → Table (RELATES_TO)
            session.run(
                """
                MATCH (t1:Table {name: $from_table})
                MATCH (t2:Table {name: $to_table})
                MERGE (t1)-[r:RELATES_TO]->(t2)
                SET r.via_column = $from_col,
                    r.references = $to_col
                """,
                from_table=rel["from_table"],
                to_table=rel["to_table"],
                from_col=rel["from_column"],
                to_col=rel["to_column"],
            )
            stats["relations"] += 1

    driver.close()

    logger.success(
        f"  Knowledge Graph construit : "
        f"{stats['tables']} tables, {stats['columns']} colonnes, "
        f"{stats['relations']} relations FK"
    )
    return stats
