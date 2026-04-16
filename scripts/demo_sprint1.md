# Demo Sprint 1 - Guide Video

## Ordre de demonstration (5-7 min)

### 1. Montrer l'architecture (30s)
- Ouvrir le docker-compose.yml
- Montrer les 3
-  services : PostgreSQL, Neo4j, Qdrant
- "Notre plateforme utilise 3 bases de donnees specialisees"

### 2. Lancer les services (30s)
```bash
docker compose up -d
.venv/Scripts/python -m uvicorn api.main:app --host 0.0.0.0 --port 8001
python -m streamlit run frontend/app.py --server.port 8501
```

### 3. Frontend - Connexion DB (1min)
- Ouvrir http://localhost:8502
- Remplir : postgresql / localhost / 5433 / olist_db / olist_user / olist_pass
- Cliquer "Connecter et lancer le pipeline"
- Montrer les metriques : 13 tables, 76 colonnes, 9 FK
- "Le pipeline detecte automatiquement le schema, construit le Knowledge Graph, et vectorise les metadonnees"

### 4. Neo4j - Knowledge Graph (2min)
- Ouvrir http://localhost:7475 (neo4j / neo4j_pass)
- Executer les requetes suivantes :

```cypher
-- Voir tout le graphe du schema
MATCH (n) RETURN n

-- Voir les tables et leurs relations
MATCH (t1:Table)-[r:RELATES_TO]->(t2:Table) RETURN t1, r, t2

-- Voir une table et ses colonnes
MATCH (t:Table {name: 'orders'})-[:HAS_COLUMN]->(c:Column) RETURN t, c

-- Voir les cles etrangeres
MATCH (c1:Column)-[:FOREIGN_KEY]->(c2:Column) RETURN c1, c2

-- Combien de tables et relations ?
MATCH (t:Table) RETURN count(t) AS tables
MATCH ()-[r:RELATES_TO]->() RETURN count(r) AS relations
```
- "Le Knowledge Graph represente la structure de la base : tables, colonnes, et relations FK"
- "L'agent IA du Sprint 2 naviguera ce graphe pour comprendre comment joindre les tables"

### 5. Qdrant - Vecteurs du schema (1min)
- Ouvrir 
- http://localhost:6335/dashboard
- Cliquer sur la collection "schema_metadata"
- Montrer : 98 points (embeddings)
- Cliquer sur un point pour voir le payload (texte + metadata)
- "Chaque description du schema est transformee en vecteur 384 dimensions"
- "L'agent pourra chercher semantiquement quelle table correspond a une question"

### 6. Upload Documentation Metier (1min)
- Retour frontend → onglet "Documentation Metier"
- Upload le PDF : docs/documentation_metier_olist.pdf
- Cliquer "Vectoriser la documentation"
- Retour Qdrant dashboard → montrer la collection "business_docs"
- "La documentation metier est aussi vectorisee pour enrichir le contexte de l'agent"

### 7. Swagger API (30s)
- Ouvrir http://localhost:8001/docs
- Montrer les endpoints : /connect-db, /upload-files, /upload-docs, /pipeline-status
- "Toute la plateforme est exposee via une API REST"

### 8. Conclusion (30s)
- "Sprint 1 : l'infrastructure de donnees est en place"
- "Sprint 2 : on ajoute l'agent LangGraph qui utilise Neo4j + Qdrant pour generer du SQL et analyser les donnees en langage naturel"

---

## Phrases cles pour la video

- "Pipeline automatique : une seule action de l'utilisateur declenche detection du schema, construction du graphe, et vectorisation"
- "Approche multi-bases : le meme pipeline fonctionne avec PostgreSQL, MySQL, SQLite, SQL Server"
- "Knowledge Graph : representation structuree des relations entre tables pour guider la generation SQL"
- "Vectorisation semantique : permet de trouver les tables pertinentes a partir d'une question en langage naturel"
- "Architecture modulaire : chaque composant (connector, schema_detector, neo4j_builder, qdrant_builder) est independant et reutilisable"



docker compose up -d

.venv/Scripts/python -m uvicorn api.main:app --host 0.0.0.0 --port 8001

.venv/Scripts/python -m streamlit run frontend/app.py

docker compose up -d
.venv/Scripts/python scripts/test_semantic_search.py

cd c:\Users\sinda\Downloads\pfe\frontend-react
npm install
npm run dev


docker-compose up -d
docker-compose ps
pip install -r requirements.txt
uvicorn api.main:app --host 0.0.0.0 --port 8002 --reload
cd frontend-react
npm run dev

http://localhost:3000

cd ~/Downloads/pfe/frontend-react
npm install react-force-graph-2d
npm run dev
http://localhost:3001/