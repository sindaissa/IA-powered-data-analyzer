"""
app.py — Interface Streamlit avec connexion de données + chat.

Pages :
  1. Connexion Données — connecter une DB, uploader des fichiers, uploader des docs
  2. Chat — poser des questions en langage naturel

Usage : streamlit run frontend/app.py
"""

import os
import streamlit as st
import requests

# ── Configuration ─────────────────────────────────────────────────────────────
API_URL = os.getenv("API_URL", "http://localhost:8001")

st.set_page_config(
    page_title="AI-Powered Data Analyzer",
    page_icon="📊",
    layout="wide",
)

# ── Navigation ────────────────────────────────────────────────────────────────
if "page" not in st.session_state:
    st.session_state.page = "data"
if "pipeline_done" not in st.session_state:
    st.session_state.pipeline_done = False

with st.sidebar:
    st.title("AI-Powered Data Analyzer")

    st.divider()
    page = st.radio(
        "Navigation",
        ["Connexion Donnees", "Chat"],
        index=0 if st.session_state.page == "data" else 1,
        key="nav_radio",
    )
    if page == "Connexion Donnees":
        st.session_state.page = "data"
    else:
        st.session_state.page = "chat"

    st.divider()

    # Status pipeline
    if st.session_state.pipeline_done:
        st.success("Pipeline actif")
        info = st.session_state.get("pipeline_info", {})
        if info.get("tables"):
            st.markdown(f"**Tables :** {len(info['tables'])}")
            for t in info["tables"]:
                st.markdown(f"  - `{t}`")
    else:
        st.info("Aucune donnee connectee")

    st.divider()
    if st.button("Verifier la connexion", use_container_width=True):
        try:
            r = requests.get(f"{API_URL}/api/health", timeout=5)
            health = r.json()
            for service, status in health.items():
                if status == "ok":
                    st.success(f"{service}: OK")
                else:
                    st.error(f"{service}: {status}")
        except Exception as e:
            st.error(f"Backend indisponible : {e}")


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE : Connexion Données
# ══════════════════════════════════════════════════════════════════════════════

if st.session_state.page == "data":
    st.header("Connexion de vos donnees")
    st.markdown("Connectez une base de donnees, uploadez des fichiers, ou ajoutez de la documentation metier.")

    tab_db, tab_files, tab_docs = st.tabs([
        "Base de donnees",
        "Upload Fichiers",
        "Documentation Metier",
    ])

    # ── Tab 1 : Connexion DB ─────────────────────────────────────────────────
    with tab_db:
        st.subheader("Connecter une base de donnees")

        col1, col2 = st.columns(2)
        with col1:
            db_type = st.selectbox("Type de base", ["postgresql", "mysql", "sqlite", "mssql"])
            host = st.text_input("Host", value="localhost")
            port = st.number_input("Port", value=5433, min_value=1, max_value=65535)
        with col2:
            database = st.text_input("Nom de la base")
            user = st.text_input("Utilisateur")
            password = st.text_input("Mot de passe", type="password")

        if st.button("Connecter et lancer le pipeline", type="primary", use_container_width=True):
            if not database:
                st.error("Veuillez entrer le nom de la base de donnees")
            else:
                with st.spinner("Connexion et pipeline en cours... (detection schema, Neo4j, Qdrant)"):
                    try:
                        resp = requests.post(
                            f"{API_URL}/api/connect-db",
                            json={
                                "db_type": db_type,
                                "host": host,
                                "port": int(port),
                                "database": database,
                                "user": user,
                                "password": password,
                            },
                            timeout=300,
                        )
                        resp.raise_for_status()
                        result = resp.json()

                        st.session_state.pipeline_done = True
                        st.session_state.pipeline_info = result

                        st.success("Pipeline termine avec succes !")

                        col_a, col_b, col_c = st.columns(3)
                        col_a.metric("Tables", result.get("neo4j", {}).get("tables", 0))
                        col_b.metric("Colonnes", result.get("neo4j", {}).get("columns", 0))
                        col_c.metric("Relations FK", result.get("neo4j", {}).get("relations", 0))

                        st.markdown(f"**Embeddings schema :** {result.get('qdrant', {}).get('schema_count', 0)}")

                        if result.get("tables"):
                            with st.expander("Tables detectees"):
                                for t in result["tables"]:
                                    st.markdown(f"- `{t}`")

                    except requests.exceptions.ConnectionError:
                        st.error("Backend indisponible. Lancez : `python api/main.py`")
                    except requests.exceptions.HTTPError as e:
                        detail = ""
                        try:
                            detail = e.response.json().get("detail", "")
                        except Exception:
                            pass
                        st.error(f"Erreur pipeline : {detail or e}")
                    except Exception as e:
                        st.error(f"Erreur : {e}")

    # ── Tab 2 : Upload Fichiers ──────────────────────────────────────────────
    with tab_files:
        st.subheader("Upload de fichiers")
        st.markdown("Formats supportes : **CSV**, **Excel** (.xlsx, .xls), **JSON**")

        uploaded_files = st.file_uploader(
            "Choisir vos fichiers",
            type=["csv", "xlsx", "xls", "json"],
            accept_multiple_files=True,
        )

        MAX_FILE_SIZE_MB = 50
        if uploaded_files:
            oversized = [f.name for f in uploaded_files if f.size > MAX_FILE_SIZE_MB * 1024 * 1024]
            if oversized:
                st.error(f"Fichiers trop volumineux (>{MAX_FILE_SIZE_MB} MB) : {', '.join(oversized)}")

        if uploaded_files and not oversized and st.button("Lancer le pipeline", type="primary", key="btn_files"):
            with st.spinner("Upload et pipeline en cours..."):
                try:
                    files_to_send = [
                        ("files", (f.name, f.getvalue(), f.type or "application/octet-stream"))
                        for f in uploaded_files
                    ]
                    resp = requests.post(
                        f"{API_URL}/api/upload-files",
                        files=files_to_send,
                        timeout=300,
                    )
                    resp.raise_for_status()
                    result = resp.json()

                    st.session_state.pipeline_done = True
                    st.session_state.pipeline_info = result

                    st.success("Pipeline termine avec succes !")

                    col_a, col_b, col_c = st.columns(3)
                    col_a.metric("Tables", result.get("neo4j", {}).get("tables", 0))
                    col_b.metric("Colonnes", result.get("neo4j", {}).get("columns", 0))
                    col_c.metric("Relations FK", result.get("neo4j", {}).get("relations", 0))

                    if result.get("files_ingested"):
                        with st.expander("Fichiers ingeres"):
                            for fi in result["files_ingested"]:
                                if "error" in fi:
                                    st.error(f"{fi.get('file', '?')} : {fi['error']}")
                                else:
                                    st.markdown(f"- `{fi['table_name']}` : {fi['rows']} lignes, {fi['columns']} colonnes")

                except requests.exceptions.ConnectionError:
                    st.error("Backend indisponible. Lancez : `python api/main.py`")
                except Exception as e:
                    st.error(f"Erreur : {e}")

    # ── Tab 3 : Documentation Métier ─────────────────────────────────────────
    with tab_docs:
        st.subheader("Documentation metier")
        st.markdown("Uploadez des documents (PDF, TXT, Markdown) pour enrichir le contexte metier.")

        doc_files = st.file_uploader(
            "Choisir vos documents",
            type=["pdf", "txt", "md"],
            accept_multiple_files=True,
            key="doc_uploader",
        )

        if doc_files and st.button("Vectoriser la documentation", type="primary", key="btn_docs"):
            with st.spinner("Traitement et vectorisation..."):
                try:
                    files_to_send = [
                        ("docs", (f.name, f.getvalue(), f.type or "application/octet-stream"))
                        for f in doc_files
                    ]
                    resp = requests.post(
                        f"{API_URL}/api/upload-docs",
                        files=files_to_send,
                        timeout=600,
                    )
                    resp.raise_for_status()
                    result = resp.json()

                    st.success(
                        f"Documentation vectorisee : {result.get('chunks_vectorized', 0)} chunks "
                        f"depuis {result.get('files_processed', 0)} fichier(s)"
                    )

                except requests.exceptions.ConnectionError:
                    st.error("Backend indisponible. Lancez : `python api/main.py`")
                except Exception as e:
                    st.error(f"Erreur : {e}")


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE : Chat
# ══════════════════════════════════════════════════════════════════════════════

elif st.session_state.page == "chat":
    st.header("Chat - Posez vos questions")

    if not st.session_state.pipeline_done:
        st.warning("Aucune donnee connectee. Allez dans 'Connexion Donnees' pour commencer.")

    # Exemples dans la sidebar
    with st.sidebar:
        st.markdown("**Exemples de questions**")
        examples = [
            "Combien de commandes au total ?",
            "Quel est le chiffre d'affaires ?",
            "Quelles sont les categories les plus populaires ?",
            "Quelle est la distribution des notes ?",
            "Top 10 des villes par commandes ?",
        ]
        for ex in examples:
            if st.button(ex, key=f"ex_{ex}", use_container_width=True):
                st.session_state["prefill"] = ex

    # Historique des messages
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sql"):
                with st.expander("Requete SQL executee"):
                    st.code(msg["sql"], language="sql")

    prefill = st.session_state.pop("prefill", None)
    prompt = st.chat_input("Posez votre question sur les donnees...") or prefill

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Analyse en cours..."):
                try:
                    response = requests.post(
                        f"{API_URL}/api/chat",
                        json={"question": prompt},
                        timeout=30,
                    )
                    response.raise_for_status()
                    data = response.json()

                    answer = data.get("answer", "Pas de reponse")
                    sql = data.get("sql_query")

                    st.markdown(answer)
                    if sql:
                        with st.expander("Requete SQL executee"):
                            st.code(sql, language="sql")

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sql": sql,
                    })

                except requests.exceptions.ConnectionError:
                    error_msg = "Le backend n'est pas demarre. Lancez : `python api/main.py`"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
                except Exception as e:
                    error_msg = f"Erreur : {e}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
