import re
from typing import List, Dict, Any
from backend.app.core.config import TOP_K_RESULTS
from backend.app.database.connection import db_session
from backend.app.services.vector_store import vector_store


def _fts_query(query: str) -> str:
    tokens = re.findall(r"[a-zA-Z0-9_]+", query)
    return " OR ".join(f'"{t}"' for t in tokens[:10]) if tokens else ""


def retrieve_chunks(query: str, top_k: int = TOP_K_RESULTS) -> List[Dict[str, Any]]:
    """Hybrid semantic + FTS5 keyword retrieval."""
    scores: Dict[str, float] = {}

    # 1. Semantic vector search
    for cid, sim in vector_store.search(query, top_k=top_k * 2):
        scores[cid] = scores.get(cid, 0.0) + sim * 1.2

    # 2. Keyword FTS5 search
    fts_q = _fts_query(query)
    if fts_q:
        with db_session() as conn:
            try:
                rows = conn.execute(
                    """
                    SELECT chunk_id, bm25(chunks_fts) AS rank
                    FROM chunks_fts
                    WHERE chunks_fts MATCH ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (fts_q, top_k * 2),
                ).fetchall()
                for idx, r in enumerate(rows):
                    cid = r["chunk_id"]
                    scores[cid] = scores.get(cid, 0.0) + (1.0 / (idx + 1))
            except Exception:
                pass

    if not scores:
        return []

    ranked_ids = [
        cid for cid, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    ]

    placeholders = ",".join("?" for _ in ranked_ids)
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT c.id, c.text, c.page_number, d.filename, d.file_path
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE c.id IN ({placeholders})
            """,
            ranked_ids,
        ).fetchall()

    row_map = {r["id"]: dict(r) for r in rows}
    return [row_map[cid] for cid in ranked_ids if cid in row_map]
