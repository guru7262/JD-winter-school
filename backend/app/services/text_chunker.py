import re
from typing import List, Dict, Any
from backend.app.core.config import CHUNK_SIZE, CHUNK_OVERLAP


def _split_long_block(text: str, chunk_size: int, overlap: int) -> List[str]:
    pieces: List[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        if end < len(text):
            # Try to break at a sentence or word boundary
            boundary = max(
                text.rfind(". ", start, end),
                text.rfind(" ", start, end),
            )
            if boundary > start + chunk_size // 2:
                end = boundary + 1
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return pieces


def chunk_segments(
    segments: List[Dict[str, Any]],
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> List[Dict[str, Any]]:
    """Split extracted segments into paragraph-aware overlapping chunks."""
    chunks: List[Dict[str, Any]] = []
    chunk_index = 0

    for seg in segments:
        raw_text = seg["text"].strip()
        page_number = seg.get("page_number")
        if not raw_text:
            continue

        paragraphs = [
            " ".join(p.split())
            for p in re.split(r"\n\s*\n+", raw_text)
            if p.strip()
        ]

        buffer = ""
        for para in paragraphs:
            if len(para) > chunk_size:
                if buffer:
                    chunks.append(
                        {
                            "chunk_index": chunk_index,
                            "text": buffer,
                            "page_number": page_number,
                        }
                    )
                    chunk_index += 1
                    buffer = ""
                for piece in _split_long_block(para, chunk_size, overlap):
                    chunks.append(
                        {
                            "chunk_index": chunk_index,
                            "text": piece,
                            "page_number": page_number,
                        }
                    )
                    chunk_index += 1
                continue

            candidate = f"{buffer}\n\n{para}".strip() if buffer else para
            if len(candidate) <= chunk_size:
                buffer = candidate
            else:
                chunks.append(
                    {
                        "chunk_index": chunk_index,
                        "text": buffer,
                        "page_number": page_number,
                    }
                )
                chunk_index += 1
                buffer = para

        if buffer:
            chunks.append(
                {
                    "chunk_index": chunk_index,
                    "text": buffer,
                    "page_number": page_number,
                }
            )
            chunk_index += 1

    return chunks
