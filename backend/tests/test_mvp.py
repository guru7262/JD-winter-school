import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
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


def _write_two_page_pdf(path: Path, page1_text: str, page2_text: str) -> None:
    """Create a minimal valid 2-page PDF with extractable text objects."""
    objects = [
        "1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        "2 0 obj\n<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>\nendobj\n",
        "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 5 0 R /Resources << /Font << /F1 7 0 R >> >> >>\nendobj\n",
        "4 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 6 0 R /Resources << /Font << /F1 7 0 R >> >> >>\nendobj\n",
    ]
    s1 = f"BT /F1 12 Tf 72 720 Td ({page1_text}) Tj ET"
    s2 = f"BT /F1 12 Tf 72 720 Td ({page2_text}) Tj ET"
    objects.append(f"5 0 obj\n<< /Length {len(s1)} >>\nstream\n{s1}\nendstream\nendobj\n")
    objects.append(f"6 0 obj\n<< /Length {len(s2)} >>\nstream\n{s2}\nendstream\nendobj\n")
    objects.append("7 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")

    pdf = "%PDF-1.4\n"
    offsets = []
    for obj in objects:
        offsets.append(len(pdf.encode("latin-1")))
        pdf += obj
    xref_pos = len(pdf.encode("latin-1"))
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for off in offsets:
        pdf += f"{off:010d} 00000 n \n"
    pdf += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
    path.write_bytes(pdf.encode("latin-1"))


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

    def test_pdf_extraction_preserves_page_numbers(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            pdf_path = Path(d) / "contract.pdf"
            _write_two_page_pdf(pdf_path, "Page one contract terms", "Page two damages clause")
            segs = extract_document(pdf_path)
            self.assertEqual(len(segs), 2)
            self.assertEqual(segs[0]["page_number"], 1)
            self.assertIn("Page one contract terms", segs[0]["text"])
            self.assertEqual(segs[1]["page_number"], 2)
            self.assertIn("Page two damages clause", segs[1]["text"])

    def test_empty_and_unsupported_files_handled_safely(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            empty_txt = root / "empty.txt"
            empty_txt.write_text("   \n\t ", encoding="utf-8")
            unsupported = root / "image.xyz"
            unsupported.write_bytes(b"\x00\x01\x02")
            self.assertEqual(extract_document(empty_txt), [])
            self.assertEqual(extract_document(unsupported), [])

    def test_folder_select_and_status_endpoints(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "doc1.txt").write_text("Indexed content here.", encoding="utf-8")
            with TestClient(app) as client:
                res = client.post("/api/folders/select", json={"path": d})
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.json()["indexing"], "started")

                folders = client.get("/api/folders")
                self.assertEqual(folders.status_code, 200)
                self.assertEqual(folders.json()["root_folder"], str(Path(d).resolve()))

                status = client.get("/api/index/status")
                self.assertEqual(status.status_code, 200)
                self.assertIn("document_count", status.json())

    def test_invalid_folder_returns_400(self) -> None:
        with TestClient(app) as client:
            bad = client.post("/api/folders/select", json={"path": "Z:/does_not_exist_12345"})
            self.assertEqual(bad.status_code, 400)

            no_folder_scan = client.post("/api/index/scan")
            self.assertEqual(no_folder_scan.status_code, 400)

    def test_api_key_switching_and_deletion(self) -> None:
        with TestClient(app) as client:
            k1 = client.post("/api/settings/api-keys", json={"name": "Key1", "key_value": "sec1"}).json()["id"]
            k2 = client.post("/api/settings/api-keys", json={"name": "Key2", "key_value": "sec2"}).json()["id"]

            sw = client.post("/api/settings/active-api-key", json={"key_id": k2})
            self.assertEqual(sw.status_code, 200)
            self.assertEqual(client.get("/api/settings").json()["active_api_key_id"], k2)

            client.delete(f"/api/settings/api-keys/{k2}")
            self.assertEqual(client.get("/api/settings").json()["active_api_key_id"], k1)

    def test_chat_endpoint_with_mocked_gemini_and_source_backfill(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            doc_file = Path(d) / "notes.txt"
            doc_file.write_text("Damages are based on actual loss.", encoding="utf-8")
            run_index_scan(d)

            with TestClient(app) as client:
                client.post("/api/settings/api-keys", json={"name": "K", "key_value": "fake-key"})
                mock_sources = [{"filename": "notes.txt", "page_number": None, "label": "notes.txt"}]
                with patch(
                    "backend.app.main.run_chat_turn",
                    return_value=("Damages reflect actual loss [notes.txt].", mock_sources),
                ):
                    chat_res = client.post("/api/chat", json={"question": "What are damages?"})
                self.assertEqual(chat_res.status_code, 200)
                cid = chat_res.json()["conversation_id"]

                # Simulate older saved message missing file_path and verify backfill
                conv = client.get(f"/api/conversations/{cid}").json()
                self.assertEqual(len(conv["messages"]), 2)
                assistant_sources = conv["messages"][1]["sources"]
                self.assertEqual(assistant_sources[0]["file_path"], str(doc_file.resolve()))

    def test_open_file_endpoint_validation(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            unindexed = Path(d) / "secret.txt"
            unindexed.write_text("not indexed", encoding="utf-8")
            with TestClient(app) as client:
                missing_res = client.post("/api/files/open", json={"file_path": str(Path(d) / "missing.txt")})
                self.assertEqual(missing_res.status_code, 404)

                unindexed_res = client.post("/api/files/open", json={"file_path": str(unindexed)})
                self.assertEqual(unindexed_res.status_code, 403)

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
