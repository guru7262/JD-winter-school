import hashlib
import re
from typing import Dict, List, Tuple
import numpy as np
from backend.app.core.config import CHROMA_DIR

VECTOR_DIM = 384
STORE_PATH = CHROMA_DIR / "vectors.npz"
_TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+")


def embed_text(text: str) -> np.ndarray:
    """Deterministic local hashed n-gram embedding (384-d unit vector)."""
    vec = np.zeros(VECTOR_DIM, dtype=np.float32)
    tokens = _TOKEN_RE.findall(text.lower())
    if not tokens:
        return vec

    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest()[:8], 16)
        vec[h % VECTOR_DIM] += 1.0
        # Character trigrams for partial/fuzzy matching
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                tri = tok[i : i + 3]
                th = int(hashlib.md5(tri.encode("utf-8")).hexdigest()[:8], 16)
                vec[th % VECTOR_DIM] += 0.35

    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec


class LocalVectorStore:
    def __init__(self) -> None:
        self.ids: List[str] = []
        self.matrix: np.ndarray = np.zeros((0, VECTOR_DIM), dtype=np.float32)
        self._load()

    def _load(self) -> None:
        if STORE_PATH.exists():
            data = np.load(str(STORE_PATH), allow_pickle=False)
            self.ids = data["ids"].tolist()
            self.matrix = data["matrix"].astype(np.float32)

    def _save(self) -> None:
        np.savez(
            str(STORE_PATH),
            ids=np.array(self.ids, dtype=str),
            matrix=self.matrix,
        )

    def upsert_chunks(self, items: List[Tuple[str, str]]) -> None:
        if not items:
            return
        id_to_idx: Dict[str, int] = {cid: i for i, cid in enumerate(self.ids)}
        new_ids: List[str] = []
        new_vecs: List[np.ndarray] = []

        for cid, text in items:
            vec = embed_text(text)
            if cid in id_to_idx:
                self.matrix[id_to_idx[cid]] = vec
            else:
                new_ids.append(cid)
                new_vecs.append(vec)

        if new_ids:
            self.ids.extend(new_ids)
            add_mat = np.vstack(new_vecs)
            self.matrix = (
                add_mat if self.matrix.shape[0] == 0 else np.vstack([self.matrix, add_mat])
            )
        self._save()

    def delete_chunks(self, chunk_ids: List[str]) -> None:
        if not chunk_ids or not self.ids:
            return
        remove_set = set(chunk_ids)
        keep_indices = [i for i, cid in enumerate(self.ids) if cid not in remove_set]
        self.ids = [self.ids[i] for i in keep_indices]
        self.matrix = (
            self.matrix[keep_indices]
            if keep_indices
            else np.zeros((0, VECTOR_DIM), dtype=np.float32)
        )
        self._save()

    def search(self, query: str, top_k: int = 8) -> List[Tuple[str, float]]:
        if self.matrix.shape[0] == 0:
            return []
        q_vec = embed_text(query)
        scores = self.matrix @ q_vec
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [
            (self.ids[i], float(scores[i]))
            for i in top_indices
            if scores[i] > 0.0
        ]


vector_store = LocalVectorStore()
