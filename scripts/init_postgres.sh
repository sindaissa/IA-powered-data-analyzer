#!/bin/bash
# Crée la base ecommerce_db avec un user dédié dans le même serveur PostgreSQL
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER ecommerce_user WITH PASSWORD 'ecommerce_pass';
    CREATE DATABASE ecommerce_db OWNER ecommerce_user;
    GRANT ALL PRIVILEGES ON DATABASE ecommerce_db TO ecommerce_user;
EOSQL
