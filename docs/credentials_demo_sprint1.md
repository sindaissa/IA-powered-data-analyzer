# Credentials — Démo Sprint 1

## Données Olist (Brazilian E-Commerce)

| Champ       | Valeur        |
|-------------|---------------|
| **Type**    | PostgreSQL    |
| **Host**    | localhost     |
| **Port**    | 5433          |
| **Base**    | olist_db      |
| **User**    | olist_user    |
| **Password**| olist_pass    |

---

## Données E-Commerce (20 tables)

### PostgreSQL
| Champ       | Valeur          |
|-------------|-----------------|
| **Type**    | PostgreSQL       |
| **Host**    | localhost        |
| **Port**    | 5433             |
| **Base**    | ecommerce_db     |
| **User**    | ecommerce_user   |
| **Password**| ecommerce_pass   |

Commande de chargement :
```bash
docker exec -i olist_postgres psql -U ecommerce_user -d ecommerce_db < scripts/ecommerce_postgres.sql
```

---

### MySQL
| Champ       | Valeur          |
|-------------|-----------------|
| **Type**    | MySQL            |
| **Host**    | localhost        |
| **Port**    | 3307             |
| **Base**    | ecommerce_db     |
| **User**    | ecommerce_user   |
| **Password**| ecommerce_pass   |

Commande de chargement :
```bash
docker exec -i ecommerce_mysql mysql -uecommerce_user -pecommerce_pass < scripts/ecommerce_mysql.sql
```

---

### SQL Server
| Champ       | Valeur              |
|-------------|---------------------|
| **Type**    | SQL Server           |
| **Host**    | localhost            |
| **Port**    | 1434                 |
| **Base**    | ecommerce_db         |
| **User**    | sa                   |
| **Password**| Ecommerce_Pass1!     |

Commande de chargement :
```bash
docker exec -i ecommerce_sqlserver /opt/mssql-tools18/bin/sqlcmd \
  -S localhost -U sa -P "Ecommerce_Pass1!" -No -C \
  -i /dev/stdin < scripts/ecommerce_sqlserver.sql
```

---

### SQLite
| Champ       | Valeur                    |
|-------------|---------------------------|
| **Type**    | SQLite                    |
| **Fichier** | scripts/ecommerce.db      |
| **User**    | (aucun)                   |
| **Password**| (aucun)                   |

Commande de chargement :
```bash
sqlite3 scripts/ecommerce.db < scripts/ecommerce_sqlite.sql
```

---

## Lancer tous les services Docker

```bash
cd ~/Downloads/pfe
docker compose up -d
```

## Vérifier que tout tourne

```bash
docker ps
```

## Résumé rapide (copier-coller dans le formulaire de l'app)

| DB           | Host      | Port | Base         | User           | Pass              |
|--------------|-----------|------|--------------|----------------|-------------------|
| PostgreSQL   | localhost | 5433 | olist_db     | olist_user     | olist_pass        |
| PostgreSQL   | localhost | 5433 | ecommerce_db | ecommerce_user | ecommerce_pass    |
| MySQL        | localhost | 3307 | ecommerce_db | ecommerce_user | ecommerce_pass    |
| SQL Server   | localhost | 1434 | ecommerce_db | sa             | Ecommerce_Pass1!  |
| SQLite       | —         | —    | scripts/ecommerce.db | —      | —                 |
