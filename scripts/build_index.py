from pathlib import Path
import json
import pickle
import numpy as np
import faiss
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "data" / "docs"
INDEX_DIR = ROOT / "data" / "index"
MODEL_NAME = "BAAI/bge-small-en-v1.5"


def chunk_markdown(path: Path, max_chars: int = 600, overlap: int = 100) -> list[dict]:
    text = path.read_text(encoding="utf-8").strip()
    chunks = []
    start = 0
    idx = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append({
                "chunk_id": f"{path.stem}_chunk_{idx}",
                "source": path.name,
                "text": chunk_text,
            })
            idx += 1
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks


def main() -> None:
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    md_files = sorted(DOCS_DIR.glob("*.md"))
    if not md_files:
        raise FileNotFoundError(f"Aucun fichier .md trouvé dans {DOCS_DIR}")

    chunks: list[dict] = []
    for file_path in md_files:
        chunks.extend(chunk_markdown(file_path))

    # 1. Index lexical BM25
    tokenized_corpus = [c["text"].lower().split() for c in chunks]
    bm25 = BM25Okapi(tokenized_corpus)

    # 2. Index dense FAISS (cosine via vecteurs normalisés)
    model = SentenceTransformer(MODEL_NAME)
    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    embeddings = np.asarray(embeddings, dtype="float32")

    dim = embeddings.shape[1]
    faiss_index = faiss.IndexFlatIP(dim)
    faiss_index.add(embeddings)

    # 3. Persistance
    faiss.write_index(faiss_index, str(INDEX_DIR / "docs.faiss"))
    with open(INDEX_DIR / "bm25.pkl", "wb") as f:
        pickle.dump({"bm25": bm25, "tokenized_corpus": tokenized_corpus}, f)
    with open(INDEX_DIR / "chunks.json", "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"OK : {len(chunks)} chunks indexés dans {INDEX_DIR} (modèle : {MODEL_NAME})")


if __name__ == "__main__":
    main()