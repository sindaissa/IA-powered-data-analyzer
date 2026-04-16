"""
doc_processor.py — Traitement de la documentation métier (PDF, TXT, Markdown).

Lit le document, le découpe en chunks cohérents, et retourne
des morceaux prêts à être vectorisés par qdrant_builder.
"""

from pathlib import Path

from loguru import logger


SUPPORTED_DOC_TYPES = {".pdf", ".txt", ".md"}
CHUNK_SIZE = 500       # caractères par chunk
CHUNK_OVERLAP = 100    # chevauchement entre chunks


def read_pdf(file_path: Path) -> list[dict]:
    """Lit un PDF et retourne les pages comme chunks (utilise pdfplumber, fallback pypdf)."""
    chunks = []

    # Méthode 1 : pdfplumber (meilleur pour tableaux et texte complexe)
    try:
        import pdfplumber
        with pdfplumber.open(str(file_path)) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text and text.strip():
                    chunks.append({
                        "text": text.strip(),
                        "metadata": {"source": file_path.name, "page": i + 1, "type": "pdf"},
                    })
        if chunks:
            logger.info(f"  pdfplumber : {len(chunks)} pages extraites")
            return chunks
    except ImportError:
        pass
    except Exception as e:
        logger.warning(f"  pdfplumber a échoué : {e}")

    # Méthode 2 : pypdf (fallback)
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(file_path))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                logger.warning(f"  PDF chiffré impossible à décrypter : {file_path.name}")
                return []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                chunks.append({
                    "text": text.strip(),
                    "metadata": {"source": file_path.name, "page": i + 1, "type": "pdf"},
                })
        if chunks:
            logger.info(f"  pypdf : {len(chunks)} pages extraites")
    except ImportError:
        raise ImportError("Installez pdfplumber ou pypdf : pip install pdfplumber pypdf")
    except Exception as e:
        logger.warning(f"  pypdf a échoué : {e}")

    return chunks


def read_text(file_path: Path) -> list[dict]:
    """Lit un fichier texte/markdown."""
    text = file_path.read_text(encoding="utf-8")
    return [{
        "text": text.strip(),
        "metadata": {"source": file_path.name, "type": "text"},
    }]


def split_chunks(chunks: list[dict], chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[dict]:
    """
    Découpe les gros chunks en morceaux de taille chunk_size
    avec un chevauchement de overlap caractères.
    """
    result = []
    for chunk in chunks:
        text = chunk["text"]
        meta = chunk.get("metadata", {})

        if len(text) <= chunk_size:
            result.append(chunk)
            continue

        # Découper en morceaux avec chevauchement
        start = 0
        part_num = 1
        while start < len(text):
            end = min(start + chunk_size, len(text))

            # Essayer de couper sur un point ou espace (seulement si on n'est pas à la fin)
            if end < len(text):
                # Chercher dans la 2e moitié du chunk pour éviter de couper trop tôt
                search_start = start + chunk_size // 2
                cut_point = text.rfind(".", search_start, end)
                if cut_point == -1:
                    cut_point = text.rfind(" ", search_start, end)
                if cut_point > search_start:
                    end = cut_point + 1

            chunk_text = text[start:end].strip()
            if chunk_text:
                result.append({
                    "text": chunk_text,
                    "metadata": {**meta, "part": part_num},
                })
                part_num += 1

            # S'assurer que start avance toujours
            new_start = end - overlap
            if new_start <= start:
                new_start = start + chunk_size // 2
            start = new_start

    return result


def process_document(file_path: str | Path) -> list[dict]:
    """
    Traite un document (PDF, TXT, MD) et retourne des chunks
    prêts à être vectorisés.

    Returns:
        [{"text": "...", "metadata": {"source": "file.pdf", "page": 1}}]
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext not in SUPPORTED_DOC_TYPES:
        raise ValueError(f"Format non supporté : {ext}. Supportés : {SUPPORTED_DOC_TYPES}")

    logger.info(f"Traitement document : {path.name}")

    # Lire selon le format
    if ext == ".pdf":
        raw_chunks = read_pdf(path)
    else:
        raw_chunks = read_text(path)

    if not raw_chunks:
        logger.warning(f"  Document vide : {path.name}")
        return []

    # Découper en chunks
    chunks = split_chunks(raw_chunks)

    logger.success(f"  {len(chunks)} chunks extraits de {path.name}")
    return chunks
