"""
schema_detector.py — Détection automatique du schéma d'une base de données.

Utilise SQLAlchemy inspect() pour lire :
  - Tables et leurs colonnes (nom, type, nullable)
  - Clés primaires
  - Clés étrangères (relations entre tables)
  - Nombre de lignes par table (estimation)

Retourne un dictionnaire structuré du schéma complet.
"""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from loguru import logger


def detect_schema(engine: Engine, schema_name: str = None) -> dict:
    """
    Détecte automatiquement le schéma complet d'une base de données.

    Retourne :
    {
        "tables": {
            "table_name": {
                "columns": [
                    {"name": "col", "type": "VARCHAR(40)", "nullable": True, "primary_key": False}
                ],
                "primary_keys": ["col1"],
                "foreign_keys": [
                    {"column": "col", "references_table": "other", "references_column": "id"}
                ],
                "row_count": 1000
            }
        },
        "relations": [
            {"from_table": "orders", "from_column": "customer_id",
             "to_table": "customers", "to_column": "customer_id"}
        ]
    }
    """
    insp = inspect(engine)
    schema = {"tables": {}, "relations": []}

    # Récupérer la liste des tables
    table_names = insp.get_table_names(schema=schema_name)

    if not table_names:
        logger.warning("Aucune table trouvée dans la base de données")
        return schema

    logger.info(f"  {len(table_names)} tables détectées : {', '.join(table_names)}")

    for table_name in table_names:
        table_info = {"columns": [], "primary_keys": [], "foreign_keys": [], "row_count": 0}

        # Colonnes
        columns = insp.get_columns(table_name, schema=schema_name)
        for col in columns:
            table_info["columns"].append({
                "name":        col["name"],
                "type":        str(col["type"]),
                "nullable":    col.get("nullable", True),
                "primary_key": False,  # mis à jour ci-dessous
            })

        # Clés primaires
        pk = insp.get_pk_constraint(table_name, schema=schema_name)
        pk_cols = pk.get("constrained_columns", []) if pk else []
        table_info["primary_keys"] = pk_cols
        for col in table_info["columns"]:
            if col["name"] in pk_cols:
                col["primary_key"] = True

        # Clés étrangères
        fks = insp.get_foreign_keys(table_name, schema=schema_name)
        for fk in fks:
            for i, col in enumerate(fk.get("constrained_columns", [])):
                ref_cols = fk.get("referred_columns", [])
                ref_table = fk.get("referred_table", "")
                ref_col = ref_cols[i] if i < len(ref_cols) else ""

                fk_info = {
                    "column":            col,
                    "references_table":  ref_table,
                    "references_column": ref_col,
                }
                table_info["foreign_keys"].append(fk_info)

                # Ajouter à la liste globale des relations
                schema["relations"].append({
                    "from_table":  table_name,
                    "from_column": col,
                    "to_table":    ref_table,
                    "to_column":   ref_col,
                })

        # Estimation du nombre de lignes
        try:
            with engine.connect() as conn:
                result = conn.execute(text(f'SELECT COUNT(*) FROM "{table_name}"'))
                table_info["row_count"] = result.scalar()
        except Exception:
            table_info["row_count"] = -1

        schema["tables"][table_name] = table_info

    # Résumé
    total_cols = sum(len(t["columns"]) for t in schema["tables"].values())
    total_rows = sum(t["row_count"] for t in schema["tables"].values() if t["row_count"] > 0)
    logger.success(
        f"  Schéma détecté : {len(schema['tables'])} tables, "
        f"{total_cols} colonnes, {len(schema['relations'])} FK, "
        f"~{total_rows:,} lignes total"
    )

    return schema


def schema_to_text_descriptions(schema: dict) -> list[dict]:
    """
    Convertit le schéma détecté en descriptions textuelles
    prêtes à être vectorisées dans Qdrant.

    Retourne une liste de {"text": "...", "metadata": {...}}
    """
    descriptions = []

    for table_name, table_info in schema["tables"].items():
        col_names = [c["name"] for c in table_info["columns"]]

        # Description de la table
        table_desc = (
            f"Table '{table_name}' contient {len(col_names)} colonnes : "
            f"{', '.join(col_names)}. "
            f"Elle a {table_info['row_count']:,} lignes."
        )
        if table_info["primary_keys"]:
            table_desc += f" Clé primaire : {', '.join(table_info['primary_keys'])}."

        descriptions.append({
            "text": table_desc,
            "metadata": {"type": "table", "table": table_name, "columns": col_names},
        })

        # Description de chaque colonne
        for col in table_info["columns"]:
            fk_info = ""
            for fk in table_info["foreign_keys"]:
                if fk["column"] == col["name"]:
                    fk_info = (
                        f" C'est une clé étrangère qui référence "
                        f"{fk['references_table']}.{fk['references_column']}."
                    )
                    break

            pk_info = " C'est la clé primaire." if col["primary_key"] else ""

            col_desc = (
                f"Colonne '{col['name']}' dans la table '{table_name}' "
                f"de type {col['type']}, "
                f"{'nullable' if col['nullable'] else 'non-null'}."
                f"{pk_info}{fk_info}"
            )
            descriptions.append({
                "text": col_desc,
                "metadata": {
                    "type": "column", "table": table_name,
                    "column": col["name"], "dtype": str(col["type"]),
                },
            })

    # Relations FK
    for rel in schema["relations"]:
        rel_desc = (
            f"Relation : la table '{rel['from_table']}' est liée à la table "
            f"'{rel['to_table']}' via la colonne '{rel['from_column']}' "
            f"qui référence '{rel['to_column']}'. "
            f"Cela permet de joindre {rel['from_table']} et {rel['to_table']}."
        )
        descriptions.append({
            "text": rel_desc,
            "metadata": {
                "type": "relation",
                "from_table": rel["from_table"], "from_column": rel["from_column"],
                "to_table": rel["to_table"], "to_column": rel["to_column"],
            },
        })

    logger.info(f"  {len(descriptions)} descriptions textuelles générées")
    return descriptions
