"""
connector.py — Connexion universelle multi-bases via SQLAlchemy.

Supporte : PostgreSQL, MySQL, SQLite, SQL Server.
L'utilisateur fournit le type de DB + credentials → on retourne un engine SQLAlchemy.
"""

from urllib.parse import quote_plus

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from loguru import logger


# Drivers nécessaires par type de base
DB_DRIVERS = {
    "postgresql": "postgresql+psycopg2",
    "mysql":      "mysql+pymysql",
    "sqlite":     "sqlite",
    "mssql":      "mssql+pyodbc",
}

SUPPORTED_DB_TYPES = list(DB_DRIVERS.keys())

# Preferred ODBC drivers for SQL Server, in order of preference
_MSSQL_DRIVER_PREFERENCE = [
    "ODBC Driver 18 for SQL Server",
    "ODBC Driver 17 for SQL Server",
    "ODBC Driver 13 for SQL Server",
    "SQL Server Native Client 11.0",
    "SQL Server",
]


def _best_mssql_driver() -> str:
    """Returns the best available ODBC driver for SQL Server."""
    try:
        import pyodbc
        available = pyodbc.drivers()
        for preferred in _MSSQL_DRIVER_PREFERENCE:
            if preferred in available:
                logger.debug(f"ODBC driver sélectionné : {preferred}")
                return preferred
        if available:
            logger.warning(f"Aucun driver SQL Server préféré trouvé, utilisation de : {available[0]}")
            return available[0]
    except Exception:
        pass
    return "ODBC Driver 17 for SQL Server"


def build_connection_url(
    db_type: str,
    host: str = "localhost",
    port: int | None = None,
    database: str = "",
    user: str = "",
    password: str = "",
) -> str:
    """Construit l'URL de connexion SQLAlchemy selon le type de base."""
    db_type = db_type.lower()

    if db_type not in DB_DRIVERS:
        raise ValueError(f"Type de base non supporté : {db_type}. Supportés : {SUPPORTED_DB_TYPES}")

    driver = DB_DRIVERS[db_type]

    if db_type == "sqlite":
        return f"sqlite:///{database}"

    default_ports = {"postgresql": 5432, "mysql": 3306, "mssql": 1433}
    port = port or default_ports.get(db_type, 5432)

    if db_type == "mssql":
        odbc_driver = _best_mssql_driver()
        modern_driver = any(x in odbc_driver for x in ["17", "18", "Native Client"])
        trust = ";TrustServerCertificate=yes" if modern_driver else ""
        # Chaîne ODBC directe — évite tout problème d'encodage URL (ex: ! dans le pwd)
        odbc_str = (
            f"DRIVER={{{odbc_driver}}};SERVER={host.strip()},{port};"
            f"DATABASE={database.strip()};UID={user.strip()};PWD={password.strip()}{trust}"
        )
        url = f"mssql+pyodbc:///?odbc_connect={quote_plus(odbc_str)}"
    else:
        url = f"{driver}://{quote_plus(user.strip())}:{quote_plus(password.strip())}@{host.strip()}:{port}/{database.strip()}"

    return url


def connect_database(
    db_type: str,
    host: str = "localhost",
    port: int | None = None,
    database: str = "",
    user: str = "",
    password: str = "",
) -> Engine:
    """
    Crée et teste une connexion à la base de données.
    Retourne un engine SQLAlchemy prêt à l'emploi.
    """
    db_type = db_type.lower()
    url = build_connection_url(db_type, host, port, database, user, password)

    logger.info(f"Connexion à {db_type}://{host}:{port}/{database} (user={user})...")

    engine_kwargs = {"pool_pre_ping": True, "pool_size": 5}
    if db_type == "mssql":
        odbc_driver = _best_mssql_driver()
        modern_driver = any(x in odbc_driver for x in ["17", "18", "Native Client"])
        if not modern_driver:
            engine_kwargs["use_setinputsizes"] = False

    engine = create_engine(url, **engine_kwargs)

    # Tester la connexion
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))

    logger.success(f"Connexion réussie à {db_type}://{host}:{port}/{database}")
    return engine


def get_internal_engine() -> Engine:
    """
    Retourne l'engine vers la base PostgreSQL interne de la plateforme.
    Utilisé pour stocker les fichiers uploadés.
    """
    from config.settings import settings

    return create_engine(settings.postgres_url, pool_pre_ping=True)
