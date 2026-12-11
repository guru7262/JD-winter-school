# RAG-Powered Knowledge Base Assistant (MVP)

Local Windows desktop application built with **Electron + React + TypeScript + Tailwind CSS** and a **Python + FastAPI** backend using **SQLite (with FTS5)**, local vector search, and the **Google Gemini API**.

## Features

- Select a local root folder and recursively index `.pdf`, `.txt`, `.docx`, and `.md` files.
- Incremental rescanning via SHA-256 file hashes (handles new, modified, unchanged, and deleted files; skips `~$` Office lock files).
- Hybrid retrieval combining SQLite FTS5 keyword search and local vector similarity.
- Gemini tool-calling chat: responds naturally to greetings/general questions and automatically searches indexed documents when needed.
- Persistent conversations and local Gemini API key management (keys are masked after saving).

## Setup & Run

### 1. Python Backend
```powershell
python -m pip install -r backend/requirements.txt
```

### 2. Desktop App (Development)
```powershell
cd desktop
npm install
npm run electron:dev
```

### 3. Run Tests
```powershell
python -m unittest discover -s backend/tests -v
```
