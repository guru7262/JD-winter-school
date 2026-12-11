import os
import tempfile
import unittest
from pathlib import Path
from docx import Document as DocxDocument

# Isolate test database and vector store before importing app modules
_TEST_DATA_DIR = tempfile.TemporaryDirectory()
os.environ["RAG_DATA_DIR"] = _TEST_DATA_DIR.name

from fastapi.testclient import TestClient  # noqa: E402
from backend.app.database.connection import db_session, init_db  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.services.document_extractor import extract_document  # noqa: E402
from backend.app.services.indexing_service import index_state, run_index_scan  # noqa: E402
from backend.app.services.retrieval_service import retrieve_chunks  # noqa: E402
from backend.app.services.text_chunker import chunk_segments  # noqa: E402


class TestMvpBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        init_db()

    def setUp(self) -> None:
        with db_session() as conn:
            conn.execute("DELETE FROM messages")
            conn.execute("DELETE FROM conversations")
            conn.execute("DELETE FROM chunks_fts")
            conn.execute("DELETE FROM chunks")
            conn.execute("DELETE FROM documents")
            conn.execute("DELETE FROM api_keys")
            conn.execute("DELETE FROM settings")

    def test_extract_and_chunk_formats(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            txt = root / "notes.txt"
            txt.write_text("First paragraph.\n\nSecond paragraph.", encoding="utf-8")

            md = root / "readme.md"
            md.write_text("# Heading\n\nMarkdown body text.", encoding="utf-8")

            docx_path = root / "sample.docx"
            doc = DocxDocument()
            doc.add_paragraph("Contract law damages overview.")
            doc.save(str(docx_path))

            for path in (txt, md, docx_path):
                segs = extract_document(path)
                self.assertTrue(len(segs) >= 1)
                chunks = chunk_segments(segs, chunk_size=200, overlap=20)
                self.assertTrue(len(chunks) >= 1)

    def test_incremental_indexing_and_retrieval(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            sub = root / "sub"
            sub.mkdir()

            f1 = root / "student_marks.txt"
            f1.write_text(
                "Student 1 scored 78 in Mathematics and 82 in Operating Systems.",
                encoding="utf-8",
            )
            f2 = sub / "syllabus.md"
            f2.write_text("Course syllabus for DBMS and Algorithms.", encoding="utf-8")
            # Should be ignored or skipped safely
            (root / "~$lockfile.docx").write_text("temp lock", encoding="utf-8")
            (root / "corrupt.docx").write_text("invalid zip", encoding="utf-8")

            run_index_scan(str(root))
            self.assertEqual(index_state["status"], "completed")

            with db_session() as conn:
                docs = conn.execute("SELECT filename FROM documents").fetchall()
                names = {r["filename"] for r in docs}
                self.assertEqual(names, {"student_marks.txt", "syllabus.md"})

            results = retrieve_chunks("Student 1 Mathematics")
            self.assertTrue(len(results) >= 1)
            self.assertEqual(results[0]["filename"], "student_marks.txt")

            # Modify f1 and delete f2, then rescan
            f1.write_text("Student 1 total score is 235 marks.", encoding="utf-8")
            f2.unlink()
            run_index_scan(str(root))

            with db_session() as conn:
                docs = conn.execute("SELECT filename FROM documents").fetchall()
                self.assertEqual([r["filename"] for r in docs], ["student_marks.txt"])

            updated_results = retrieve_chunks("235 marks")
            self.assertTrue(len(updated_results) >= 1)
            self.assertIn("235", updated_results[0]["text"])

    def test_neighbor_chunk_expansion(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            doc_path = root / "multi.txt"
            doc_path.write_text(
                "\n\n".join(
                    [
                        "Alpha intro paragraph with general context about the contract.",
                        "Beta unique_anchor_token_999 is defined right here in the middle.",
                        "Gamma concluding paragraph with final settlement details.",
                    ]
                ),
                encoding="utf-8",
            )
            # Temporarily index with small chunk size so we get 3 chunks
            segs = extract_document(doc_path)
            chunks = chunk_segments(segs, chunk_size=75, overlap=10)
            self.assertGreaterEqual(len(chunks), 3)

            from backend.app.services.vector_store import vector_store

            with db_session() as conn:
                cur = conn.execute(
                    "INSERT INTO documents (filename, file_path, file_type, file_hash, status, indexed_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    ("multi.txt", str(doc_path), ".txt", "h1", "indexed", "2026-01-01"),
                )
                doc_id = cur.lastrowid
                vec_items = []
                for ch in chunks:
                    cid = f"{doc_id}_{ch['chunk_index']}"
                    conn.execute(
                        "INSERT INTO chunks (id, document_id, chunk_index, text, page_number) VALUES (?, ?, ?, ?, ?)",
                        (cid, doc_id, ch["chunk_index"], ch["text"], None),
                    )
                    conn.execute(
                        "INSERT INTO chunks_fts (chunk_id, filename, text) VALUES (?, ?, ?)",
                        (cid, "multi.txt", ch["text"]),
                    )
                    vec_items.append((cid, ch["text"]))
                vector_store.upsert_chunks(vec_items)

            results = retrieve_chunks("unique_anchor_token_999", top_k=1)
            combined = " ".join(r["text"] for r in results)
            self.assertIn("Alpha intro", combined)
            self.assertIn("unique_anchor_token_999", combined)
            self.assertIn("Gamma concluding", combined)
            self.assertTrue(all("file_path" in r for r in results))

    def test_api_keys_masking_and_conversations(self) -> None:
        with TestClient(app) as client:
            health = client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["status"], "ok")

            # Add API key and verify key_value is never exposed
            secret = "AIzaTestSecretKey12345"
            res = client.post(
                "/api/settings/api-keys",
                json={"name": "Test Key", "key_value": secret},
            )
            self.assertEqual(res.status_code, 200)
            key_id = res.json()["id"]

            settings_res = client.get("/api/settings")
            self.assertEqual(settings_res.status_code, 200)
            self.assertNotIn(secret, settings_res.text)
            self.assertEqual(settings_res.json()["active_api_key_id"], key_id)

            # Conversations CRUD
            conv = client.post("/api/conversations", json={"title": "Test Chat"})
            self.assertEqual(conv.status_code, 200)
            cid = conv.json()["id"]

            convs = client.get("/api/conversations").json()
            self.assertEqual(len(convs), 1)

            detail = client.get(f"/api/conversations/{cid}").json()
            self.assertEqual(detail["title"], "Test Chat")
            self.assertEqual(detail["messages"], [])

            deleted = client.delete(f"/api/conversations/{cid}")
            self.assertEqual(deleted.status_code, 200)
            self.assertEqual(client.get("/api/conversations").json(), [])


if __name__ == "__main__":
    unittest.main()
