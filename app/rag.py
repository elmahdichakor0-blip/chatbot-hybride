from pathlib import Path
import json
import pickle
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
INDEX_DIR = ROOT / "data" / "index"
MODEL_NAME = "BAAI/bge-small-en-v1.5"


class HybridRetriever:
    def __init__(self, alpha: float = 0.65, min_score: float = 0.35) -> None:
        self.alpha = alpha
        self.min_score = min_score

        if not (INDEX_DIR / "docs.faiss").exists():
            raise FileNotFoundError(
                f"Index introuvable dans {INDEX_DIR}. Lancez : python scripts/build_index.py"
            )

        self.index = faiss.read_index(str(INDEX_DIR / "docs.faiss"))
        with open(INDEX_DIR / "bm25.pkl", "rb") as f:
            bm25_data = pickle.load(f)
        self.bm25 = bm25_data["bm25"]
        with open(INDEX_DIR / "chunks.json", "r", encoding="utf-8") as f:
            self.chunks: list[dict] = json.load(f)

        self.model = SentenceTransformer(MODEL_NAME)

    @staticmethod
    def _minmax(arr: np.ndarray) -> np.ndarray:
        lo, hi = float(arr.min()), float(arr.max())
        if hi - lo < 1e-8:
            return np.zeros_like(arr, dtype="float32")
        return ((arr - lo) / (hi - lo)).astype("float32")

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        q_emb = self.model.encode([query], normalize_embeddings=True)
        q_emb = np.asarray(q_emb, dtype="float32")

        dense_scores = np.zeros(len(self.chunks), dtype="float32")
        scores, indices = self.index.search(q_emb, len(self.chunks))
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0:
                dense_scores[idx] = float(score)

        bm25_scores = np.asarray(
            self.bm25.get_scores(query.lower().split()), dtype="float32"
        )
        bm25_norm = self._minmax(bm25_scores)
        hybrid_scores = self.alpha * dense_scores + (1.0 - self.alpha) * bm25_norm

        ranked_idx = np.argsort(hybrid_scores)[::-1][:top_k]
        results: list[dict] = []
        for idx in ranked_idx:
            score = float(hybrid_scores[idx])
            if score < self.min_score:
                continue
            chunk = self.chunks[int(idx)]
            results.append(
                {
                    "chunk_id": chunk["chunk_id"],
                    "source": chunk["source"],
                    "score": round(score, 4),
                    "text": chunk["text"],
                }
            )
        return results