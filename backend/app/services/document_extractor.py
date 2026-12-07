from pathlib import Path
from typing import List, Dict, Any
import pdfplumber
from docx import Document as DocxDocument


def extract_document(file_path: Path) -> List[Dict[str, Any]]:
    """
    Extract text segments from PDF, TXT, DOCX, or MD.
    Returns list of dicts: {"text": str, "page_number": Optional[int]}.
    """
    ext = file_path.suffix.lower()
    segments: List[Dict[str, Any]] = []

    if ext == ".pdf":
        with pdfplumber.open(str(file_path)) as pdf:
            for idx, page in enumerate(pdf.pages, start=1):
                text = (page.extract_text() or "").strip()
                if text:
                    segments.append({"text": text, "page_number": idx})
    elif ext in {".txt", ".md"}:
        text = file_path.read_text(encoding="utf-8", errors="ignore").strip()
        if text:
            segments.append({"text": text, "page_number": None})
    elif ext == ".docx":
        doc = DocxDocument(str(file_path))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        if paragraphs:
            segments.append({"text": "\n\n".join(paragraphs), "page_number": None})

    return segments
