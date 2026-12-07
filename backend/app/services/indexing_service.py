import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any
from backend.app.core.config import SUPPORTED_EXTENSIONS
from backend.app.database.connection import db_session
from backend.app.services.document_extractor import extract_document
from backend.app.services.text_chunker import chunk_segments
from backend.app.services.vector_store import vector_store

index_state: Dict[str, Any] = {
    "status": "idle",  # idle | indexing | completed | error
    "message": "Ready",
    "total_files": 0,
    "processed_files": 0,
    "last_indexed_at": None,
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def run_index_scan(root_dir: str) -> None:
    global index_state
    root = Path(root_dir)
    if not root.exists() or not root.is_dir():
        index_state.update(
            {"status": "error", "message": f"Folder not found: {root_dir}"}
        )
        return

    index_state.update(
        {
            "status": "indexing",
            "message": "Scanning folder...",
            "total_files": 0,
            "processed_files": 0,
        }
    )

    try:
        discovered: Dict[str, Path] = {}
        for p in root.rglob("*"):
            if (
                p.is_file()
                and not p.name.startswith("~$")
                and not p.name.startswith(".")
                and p.suffix.lower() in SUPPORTED_EXTENSIONS
            ):
                discovered[str(p.resolve())] = p.resolve()

        index_state["total_files"] = len(discovered)

        with db_session() as conn:
            existing_rows = conn.execute(
                "SELECT id, file_path, file_hash FROM documents"
            ).fetchall()
            existing = {r["file_path"]: dict(r) for r in existing_rows}

            # 1. Remove deleted files
            for old_path, old_doc in existing.items():
                if old_path not in discovered:
                    chunk_rows = conn.execute(
                        "SELECT id FROM chunks WHERE document_id = ?",
                        (old_doc["id"],),
                    ).fetchall()
                    cids = [r["id"] for r in chunk_rows]
                    if cids:
                        vector_store.delete_chunks(cids)
                        conn.executemany(
                            "DELETE FROM chunks_fts WHERE chunk_id = ?",
                            [(cid,) for cid in cids],
                        )
                    conn.execute("DELETE FROM documents WHERE id = ?", (old_doc["id"],))

            # 2. Index new or modified files
            processed = 0
            skipped = 0
            for fpath_str, fpath in discovered.items():
                try:
                    fhash = _file_hash(fpath)
                    old_doc = existing.get(fpath_str)

                    if old_doc and old_doc["file_hash"] == fhash:
                        processed += 1
                        index_state["processed_files"] = processed
                        continue

                    segments = extract_document(fpath)
                    chunks = chunk_segments(segments)
                except Exception:
                    skipped += 1
                    processed += 1
                    index_state["processed_files"] = processed
                    continue

                if old_doc:
                    old_chunks = conn.execute(
                        "SELECT id FROM chunks WHERE document_id = ?",
                        (old_doc["id"],),
                    ).fetchall()
                    old_cids = [r["id"] for r in old_chunks]
                    if old_cids:
                        vector_store.delete_chunks(old_cids)
                        conn.executemany(
                            "DELETE FROM chunks_fts WHERE chunk_id = ?",
                            [(cid,) for cid in old_cids],
                        )
                    conn.execute("DELETE FROM chunks WHERE document_id = ?", (old_doc["id"],))
                    conn.execute("DELETE FROM documents WHERE id = ?", (old_doc["id"],))

                now = _now_iso()

                cur = conn.execute(
                    """
                    INSERT INTO documents (filename, file_path, file_type, file_hash, status, indexed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (fpath.name, fpath_str, fpath.suffix.lower(), fhash, "indexed", now),
                )
                doc_id = cur.lastrowid

                vec_items = []
                for ch in chunks:
                    cid = f"{doc_id}_{ch['chunk_index']}"
                    conn.execute(
                        """
                        INSERT INTO chunks (id, document_id, chunk_index, text, page_number)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (cid, doc_id, ch["chunk_index"], ch["text"], ch["page_number"]),
                    )
                    conn.execute(
                        "INSERT INTO chunks_fts (chunk_id, filename, text) VALUES (?, ?, ?)",
                        (cid, fpath.name, ch["text"]),
                    )
                    vec_items.append((cid, ch["text"]))

                vector_store.upsert_chunks(vec_items)
                processed += 1
                index_state["processed_files"] = processed
                index_state["message"] = f"Indexed {processed}/{len(discovered)} files"

        summary_msg = f"Indexed {len(discovered) - skipped} files"
        if skipped:
            summary_msg += f" ({skipped} skipped)"
        index_state.update(
            {
                "status": "completed",
                "message": summary_msg,
                "last_indexed_at": _now_iso(),
            }
        )
    except Exception as exc:
        index_state.update({"status": "error", "message": str(exc)})
