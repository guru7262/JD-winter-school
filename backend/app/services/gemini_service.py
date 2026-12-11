from typing import Any, Dict, List, Optional, Tuple
from google import genai
from google.genai import types
from backend.app.core.config import GEMINI_MODEL
from backend.app.database.connection import db_session
from backend.app.services.retrieval_service import retrieve_chunks


def run_chat_turn(
    api_key: str,
    question: str,
    history: List[Dict[str, str]],
    doc_count: int,
    root_folder: Optional[str],
) -> Tuple[str, List[Dict[str, Any]]]:
    """
    Run a chat turn where Gemini automatically decides whether to respond directly
    (e.g. greetings, capability questions) or call local document search tools.
    Returns (answer_text, sources_list).
    """
    collected_sources: List[Dict[str, Any]] = []
    seen_labels = set()

    def search_documents(query: str) -> str:
        """Search the user's locally indexed documents (PDF, TXT, DOCX, MD) for relevant excerpts."""
        chunks = retrieve_chunks(query)
        if not chunks:
            return "No matching excerpts were found in the indexed documents."

        blocks = []
        for i, ch in enumerate(chunks, start=1):
            page_str = f" — Page {ch['page_number']}" if ch.get("page_number") else ""
            label = f"{ch['filename']}{page_str}"
            if label not in seen_labels:
                seen_labels.add(label)
                collected_sources.append(
                    {
                        "filename": ch["filename"],
                        "file_path": ch.get("file_path"),
                        "page_number": ch.get("page_number"),
                        "label": label,
                    }
                )
            blocks.append(f"[{i}] Source: {label}\n{ch['text']}")
        return "\n\n".join(blocks)

    def list_indexed_documents() -> str:
        """List the filenames currently indexed in the local knowledge base."""
        with db_session() as conn:
            rows = conn.execute(
                "SELECT filename, file_type FROM documents ORDER BY filename LIMIT 50"
            ).fetchall()
        if not rows:
            return "No documents are currently indexed."
        return "\n".join(f"- {r['filename']} ({r['file_type']})" for r in rows)

    folder_status = (
        f"Selected folder: {root_folder} ({doc_count} documents indexed)."
        if root_folder
        else "No document folder is currently selected (0 documents indexed)."
    )

    system_instruction = f"""You are a helpful, concise local Knowledge Base Assistant.
{folder_status}

Behavior rules:
1. For greetings (like "hi", "hello"), thanks, or questions about what you can do, reply naturally and briefly explain your capabilities (indexing local PDF, TXT, DOCX, and Markdown files from a selected folder, searching them, and answering questions with source citations). Do NOT call search tools for greetings.
2. When the user asks a question or gives a task that could involve their documents, files, notes, or specific data, automatically call `search_documents` (and/or `list_indexed_documents` if they ask what files exist).
3. When answering from retrieved document excerpts, ground every factual claim strictly in those excerpts and never invent missing details.
4. Formatting rules:
   - Use clean Markdown (headings, bold, bullet/numbered lists) for readability.
   - NEVER use LaTeX syntax like `$$...$$`, `$...$`, or `\text{...}`. Write any formulas in plain readable text or inline code (e.g., ``Damages = Market price on the date of breach - Contract price``).
   - Format every inline source reference strictly as `[filename, Page X]` (for example, `[CONTRACT.pdf, Page 51]`) or `[filename]` if there is no page number, so the UI can highlight references cleanly.
5. If `search_documents` returns no relevant information, clearly tell the user it was not found in the indexed documents."""

    contents: List[types.Content] = []
    for m in history[-8:]:
        role = "user" if m["role"] == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part.from_text(text=m["content"])])
        )
    contents.append(
        types.Content(role="user", parts=[types.Part.from_text(text=question)])
    )

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[search_documents, list_indexed_documents],
        ),
    )

    answer = (response.text or "").strip() or "No response generated."
    return answer, collected_sources
