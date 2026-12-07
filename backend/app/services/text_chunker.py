from typing import List, Dict, Any
from backend.app.core.config import CHUNK_SIZE, CHUNK_OVERLAP


def chunk_segments(
    segments: List[Dict[str, Any]],
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> List[Dict[str, Any]]:
    """Split extracted segments into overlapping chunks while preserving page numbers."""
    chunks: List[Dict[str, Any]] = []
    chunk_index = 0

    for seg in segments:
        text = " ".join(seg["text"].split())
        page_number = seg.get("page_number")
        if not text:
            continue

        start = 0
        while start < len(text):
            end = start + chunk_size
            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    {
                        "chunk_index": chunk_index,
                        "text": piece,
                        "page_number": page_number,
                    }
                )
                chunk_index += 1
            if end >= len(text):
                break
            start = max(0, end - overlap)

    return chunks
