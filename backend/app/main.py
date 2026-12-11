import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.app.core.config import GEMINI_MODEL
from backend.app.database.connection import db_session, init_db
from backend.app.services.gemini_service import run_chat_turn
from backend.app.services.indexing_service import index_state, run_index_scan


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="RAG Knowledge Assistant API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_setting(conn, key: str) -> Optional[str]:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def _set_setting(conn, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


class FolderSelectRequest(BaseModel):
    path: str


class ApiKeyCreateRequest(BaseModel):
    name: str
    key_value: str


class ActiveApiKeyRequest(BaseModel):
    key_id: int


class ConversationCreateRequest(BaseModel):
    title: Optional[str] = "New Chat"


class ChatRequest(BaseModel):
    conversation_id: Optional[int] = None
    question: str


class OpenFileRequest(BaseModel):
    file_path: str


@app.get("/api/health")
def health():
    return {"status": "ok", "model": GEMINI_MODEL}


@app.post("/api/folders/select")
def select_folder(req: FolderSelectRequest, background_tasks: BackgroundTasks):
    folder = Path(req.path.strip())
    if not folder.exists() or not folder.is_dir():
        raise HTTPException(status_code=400, detail="Selected folder does not exist.")
    resolved = str(folder.resolve())
    with db_session() as conn:
        _set_setting(conn, "root_folder", resolved)
    background_tasks.add_task(run_index_scan, resolved)
    return {"root_folder": resolved, "indexing": "started"}


@app.get("/api/folders")
def get_folders():
    with db_session() as conn:
        root_folder = _get_setting(conn, "root_folder")
        doc_count = conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"]
        chunk_count = conn.execute("SELECT COUNT(*) AS c FROM chunks").fetchone()["c"]
    return {
        "root_folder": root_folder,
        "document_count": doc_count,
        "chunk_count": chunk_count,
    }


@app.post("/api/index/scan")
def scan_folder(background_tasks: BackgroundTasks):
    with db_session() as conn:
        root_folder = _get_setting(conn, "root_folder")
    if not root_folder:
        raise HTTPException(status_code=400, detail="No root folder selected.")
    if index_state["status"] == "indexing":
        return {"status": "indexing", "message": "Indexing already in progress."}
    background_tasks.add_task(run_index_scan, root_folder)
    return {"status": "started", "root_folder": root_folder}


@app.get("/api/index/status")
def get_index_status():
    with db_session() as conn:
        doc_count = conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"]
    return {**index_state, "document_count": doc_count}


@app.get("/api/settings")
def get_settings():
    with db_session() as conn:
        root_folder = _get_setting(conn, "root_folder")
        active_key_id = _get_setting(conn, "active_api_key_id")
        keys = conn.execute(
            "SELECT id, name, created_at FROM api_keys ORDER BY id DESC"
        ).fetchall()
    return {
        "root_folder": root_folder,
        "active_api_key_id": int(active_key_id) if active_key_id else None,
        "api_keys": [dict(k) for k in keys],
        "model": GEMINI_MODEL,
    }


@app.post("/api/settings/api-keys")
def add_api_key(req: ApiKeyCreateRequest):
    name = req.name.strip()
    key_val = req.key_value.strip()
    if not name or not key_val:
        raise HTTPException(status_code=400, detail="Key name and value are required.")
    now = _now_iso()
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO api_keys (name, key_value, created_at) VALUES (?, ?, ?)",
            (name, key_val, now),
        )
        new_id = cur.lastrowid
        if not _get_setting(conn, "active_api_key_id"):
            _set_setting(conn, "active_api_key_id", str(new_id))
    return {"id": new_id, "name": name, "created_at": now}


@app.delete("/api/settings/api-keys/{key_id}")
def delete_api_key(key_id: int):
    with db_session() as conn:
        conn.execute("DELETE FROM api_keys WHERE id = ?", (key_id,))
        active = _get_setting(conn, "active_api_key_id")
        if active == str(key_id):
            next_row = conn.execute(
                "SELECT id FROM api_keys ORDER BY id DESC LIMIT 1"
            ).fetchone()
            _set_setting(
                conn, "active_api_key_id", str(next_row["id"]) if next_row else ""
            )
    return {"deleted": key_id}


@app.post("/api/settings/active-api-key")
def set_active_api_key(req: ActiveApiKeyRequest):
    with db_session() as conn:
        row = conn.execute(
            "SELECT id FROM api_keys WHERE id = ?", (req.key_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="API key not found.")
        _set_setting(conn, "active_api_key_id", str(req.key_id))
    return {"active_api_key_id": req.key_id}


@app.get("/api/conversations")
def list_conversations():
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/conversations")
def create_conversation(req: ConversationCreateRequest):
    now = _now_iso()
    title = (req.title or "New Chat").strip() or "New Chat"
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO conversations (title, created_at, updated_at) VALUES (?, ?, ?)",
            (title, now, now),
        )
        cid = cur.lastrowid
    return {"id": cid, "title": title, "created_at": now, "updated_at": now}


@app.get("/api/conversations/{conversation_id}")
def get_conversation(conversation_id: int):
    with db_session() as conn:
        conv = conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        msgs = conn.execute(
            "SELECT id, role, content, sources_json, created_at FROM messages "
            "WHERE conversation_id = ? ORDER BY id ASC",
            (conversation_id,),
        ).fetchall()
        doc_paths = {
            r["filename"]: r["file_path"]
            for r in conn.execute("SELECT filename, file_path FROM documents").fetchall()
        }

    messages = []
    for m in msgs:
        d = dict(m)
        try:
            srcs = json.loads(d.pop("sources_json") or "[]")
            for s in srcs:
                if not s.get("file_path") and s.get("filename") in doc_paths:
                    s["file_path"] = doc_paths[s["filename"]]
            d["sources"] = srcs
        except Exception:
            d["sources"] = []
        messages.append(d)
    return {**dict(conv), "messages": messages}


@app.post("/api/files/open")
def open_indexed_file(req: OpenFileRequest):
    target = Path(req.file_path)
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found on disk.")
    with db_session() as conn:
        row = conn.execute(
            "SELECT id FROM documents WHERE file_path = ?",
            (str(target.resolve()),),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=403, detail="File is not in indexed documents.")
    os.startfile(str(target.resolve()))
    return {"opened": str(target.resolve())}


@app.delete("/api/conversations/{conversation_id}")
def delete_conversation(conversation_id: int):
    with db_session() as conn:
        conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    return {"deleted": conversation_id}


@app.post("/api/chat")
def chat(req: ChatRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    with db_session() as conn:
        active_key_id = _get_setting(conn, "active_api_key_id")
        if not active_key_id:
            raise HTTPException(
                status_code=400,
                detail="No active Gemini API key configured. Add one in Settings.",
            )
        key_row = conn.execute(
            "SELECT key_value FROM api_keys WHERE id = ?", (int(active_key_id),)
        ).fetchone()
        if not key_row:
            raise HTTPException(
                status_code=400,
                detail="Active Gemini API key not found. Select one in Settings.",
            )
        api_key = key_row["key_value"]

        now = _now_iso()
        conv_id = req.conversation_id
        if not conv_id:
            title = question[:48] + ("..." if len(question) > 48 else "")
            cur = conn.execute(
                "INSERT INTO conversations (title, created_at, updated_at) VALUES (?, ?, ?)",
                (title, now, now),
            )
            conv_id = cur.lastrowid

        history_rows = conn.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id ASC",
            (conv_id,),
        ).fetchall()
        history = [dict(r) for r in history_rows]

        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, sources_json, created_at) "
            "VALUES (?, 'user', ?, '[]', ?)",
            (conv_id, question, now),
        )
        root_folder = _get_setting(conn, "root_folder")
        doc_count = conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"]

    try:
        answer, sources = run_chat_turn(
            api_key=api_key,
            question=question,
            history=history,
            doc_count=doc_count,
            root_folder=root_folder,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gemini API error: {exc}",
        )

    ans_time = _now_iso()
    with db_session() as conn:
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, sources_json, created_at) "
            "VALUES (?, 'assistant', ?, ?, ?)",
            (conv_id, answer, json.dumps(sources), ans_time),
        )
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (ans_time, conv_id),
        )

    return {
        "conversation_id": conv_id,
        "answer": answer,
        "sources": sources,
    }
