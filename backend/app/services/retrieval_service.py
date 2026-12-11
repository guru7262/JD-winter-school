import re
from typing import List, Dict, Any, Set, Tuple
from backend.app.core.config import TOP_K_RESULTS
from backend.app.database.connection import db_session
from backend.app.services.vector_store import vector_store

RRF_K = 60


def _fts_query(query: str) -> str:
    tokens = re.findall(r"[a-zA-Z0-9_]+", query)
    return " OR ".join(f'"{t}"' for t in tokens[:10]) if tokens else ""


def retrieve_chunks(query: str, top_k: int = TOP_K_RESULTS) -> List[Dict[str, Any]]:
    """
    Hybrid semantic + FTS5 keyword retrieval using Reciprocal Rank Fusion (RRF),
    enriched with adjacent neighbor chunks (chunk_index +- 1) for continuity.
    """
    rrf_scores: Dict[str, float] = {}

    # 1. Semantic vector search
    vec_hits = vector_store.search(query, top_k=top_k * 2)
    for rank, (cid, _sim) in enumerate(vec_hits, start=1):
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (RRF_K + rank)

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
                for rank, r in enumerate(rows, start=1):
                    cid = r["chunk_id"]
                    rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (RRF_K + rank)
            except Exception:
                pass

    if not rrf_scores:
        return []

    ranked_ids = [
        cid
        for cid, _ in sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[
            :top_k
        ]
    ]

    placeholders = ",".join("?" for _ in ranked_ids)
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT c.id, c.document_id, c.chunk_index, c.text, c.page_number,
                   d.filename, d.file_path
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE c.id IN ({placeholders})
            """,
            ranked_ids,
        ).fetchall()

        row_map = {r["id"]: dict(r) for r in rows}
        ordered_hits = [row_map[cid] for cid in ranked_ids if cid in row_map]

        # Expand top 3 hits with immediate neighbor chunks (chunk_index +- 1)
        seen_ids: Set[str] = {h["id"] for h in ordered_hits}
        neighbor_pairs: List[Tuple[int, int]] = []
        for hit in ordered_hits[:3]:
            doc_id = hit["document_id"]
            c_idx = hit["chunk_index"]
            if c_idx > 0:
                neighbor_pairs.append((doc_id, c_idx - 1))
            neighbor_pairs.append((doc_id, c_idx + 1))

        neighbors_by_doc_idx: Dict[Tuple[int, int], Dict[str, Any]] = {}
        for doc_id, c_idx in neighbor_pairs:
            nrow = conn.execute(
                """
                SELECT c.id, c.document_id, c.chunk_index, c.text, c.page_number,
                       d.filename, d.file_path
                FROM chunks c
                JOIN documents d ON c.document_id = d.id
                WHERE c.document_id = ? AND c.chunk_index = ?
                """,
                (doc_id, c_idx),
            ).fetchone()
            if nrow and nrow["id"] not in seen_ids:
                neighbors_by_doc_idx[(doc_id, c_idx)] = dict(nrow)
                seen_ids.add(nrow["id"])

    # Interleave neighbors around their parent hit in reading order
    final_chunks: List[Dict[str, Any]] = []
    emitted: Set[str] = set()
    for hit in ordered_hits:
        doc_id = hit["document_id"]
        c_idx = hit["chunk_index"]
        prev_n = neighbors_by_doc_idx.get((doc_id, c_idx - 1))
        if prev_n and prev_n["id"] not in emitted:
            final_chunks.append(prev_n)
            emitted.add(prev_n["id"])
        if hit["id"] not in emitted:
            final_chunks.append(hit)
            emitted.add(hit["id"])
        next_n = neighbors_by_doc_idx.get((doc_id, c_idx + 1))
        if next_n and next_n["id"] not in emitted:
            final_chunks.append(next_n)
            emitted.add(next_n["id"])

    return final_chunks
