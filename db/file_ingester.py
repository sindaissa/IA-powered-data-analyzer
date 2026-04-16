"""
file_ingester.py — Upload de fichiers (CSV, Excel, JSON) → PostgreSQL.

Chaque fichier uploadé devient une table dans PostgreSQL.
Le nom de la table est dérivé du nom du fichier.
Les types de colonnes sont inférés automatiquement par pandas + SQLAlchemy.
"""

import re
from pathlib import Path

import pandas as pd
from sqlalchemy.engine import Engine
from loguru import logger


SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json"}


def sanitize_table_name(filename: str) -> str:
    """Transforme un nom de fichier en nom de table SQL valide."""
    name = Path(filename).stem.lower()
    name = re.sub(r"[^a-z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")
    # Préfixe si commence par un chiffre
    if name and name[0].isdigit():
        name = f"t_{name}"
    return name[:63]  # PostgreSQL limite à 63 caractères


def read_file(file_path: str | Path) -> pd.DataFrame:
    """Lit un fichier selon son extension et retourne un DataFrame."""
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".csv":
        return pd.read_csv(path, low_memory=False)
    elif ext in (".xlsx", ".xls"):
        return pd.read_excel(path)
    elif ext == ".json":
        return pd.read_json(path)
    else:
        raise ValueError(f"Format non supporté : {ext}. Supportés : {SUPPORTED_EXTENSIONS}")


def ingest_file(
    file_path: str | Path,
    engine: Engine,
    table_name: str | None = None,
    if_exists: str = "replace",
) -> dict:
    """
    Ingère un fichier dans PostgreSQL.

    Args:
        file_path:  Chemin vers le fichier
        engine:     Engine SQLAlchemy de la base cible
        table_name: Nom de la table (auto-dérivé du fichier si None)
        if_exists:  'replace' (défaut) ou 'append'

    Returns:
        {"table_name": str, "rows": int, "columns": int}
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")

    table = table_name or sanitize_table_name(path.name)
    logger.info(f"Ingestion : {path.name} → table '{table}'")

    df = read_file(path)
    logger.info(f"  {len(df):,} lignes, {len(df.columns)} colonnes lues")

    # Nettoyer les noms de colonnes
    df.columns = [
        re.sub(r"[^a-z0-9_]", "_", col.lower().strip()).strip("_")
        for col in df.columns
    ]

    # Insérer dans PostgreSQL
    df.to_sql(table, engine, if_exists=if_exists, index=False, method="multi", chunksize=1000)

    logger.success(f"  Table '{table}' créée : {len(df):,} lignes, {len(df.columns)} colonnes")

    return {
        "table_name": table,
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": list(df.columns),
    }


def ingest_multiple_files(
    file_paths: list[str | Path],
    engine: Engine,
) -> list[dict]:
    """Ingère plusieurs fichiers dans PostgreSQL."""
    results = []
    for fp in file_paths:
        try:
            result = ingest_file(fp, engine)
            results.append(result)
        except Exception as e:
            logger.error(f"Erreur ingestion {fp} : {e}")
            results.append({"file": str(fp), "error": str(e)})
    return results
