"""API smoke tests for student-safe exam endpoints (no LLM required)."""

import unittest

from fastapi.testclient import TestClient

from src.api.app import app, store
from src.api.services import to_student_exam


class TestExamIQAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["status"], "online")
        self.assertGreaterEqual(body["papers_on_disk"], 0)

    def test_list_papers(self):
        r = self.client.get("/api/papers")
        self.assertEqual(r.status_code, 200)
        self.assertIsInstance(r.json(), list)

    def test_student_exam_hides_answers(self):
        summaries = store.list_summaries()
        if not summaries:
            self.skipTest("No papers on disk")

        paper_id = summaries[0]["paper_id"]
        full = store.get(paper_id)
        self.assertIsNotNone(full)
        self.assertTrue(any(q.correct_answer for q in full.questions))

        r = self.client.get(f"/api/exams/{paper_id}")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["paper_id"], paper_id)
        self.assertGreater(len(body["questions"]), 0)

        q0 = body["questions"][0]
        self.assertIn("options", q0)
        self.assertIn("question", q0)
        self.assertNotIn("correct_answer", q0)
        self.assertNotIn("verification", q0)
        self.assertNotIn("correctOption", q0)
        self.assertNotIn("explanation", q0)
        self.assertNotIn("answer_key", body)

        # Diagram URLs rewritten for static mount when present
        student = to_student_exam(full)
        for sq in student.questions:
            if sq.diagram and sq.diagram.url:
                self.assertTrue(sq.diagram.url.startswith("/static/diagrams/"))
                break

    def test_submit_scores_deterministically(self):
        summaries = store.list_summaries()
        if not summaries:
            self.skipTest("No papers on disk")

        paper_id = summaries[0]["paper_id"]
        paper = store.get(paper_id)
        answers = {str(q.q_number): q.correct_answer for q in paper.questions}

        r = self.client.post(
            "/api/exams/submit",
            json={
                "student_id": "api_test_student",
                "paper_id": paper_id,
                "answers": answers,
            },
        )
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["correct_count"], paper.total_questions)
        self.assertEqual(body["score_percentage"], 100.0)

    def test_latest_exam(self):
        summaries = store.list_summaries()
        if not summaries:
            self.skipTest("No papers on disk")
        r = self.client.get("/api/exams/latest")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["paper_id"], summaries[0]["paper_id"])

    def test_export_requires_secret_when_configured(self):
        summaries = store.list_summaries()
        if not summaries:
            self.skipTest("No papers on disk")

        from src.config import AI_ENGINE_SECRET

        paper_id = summaries[0]["paper_id"]
        if not AI_ENGINE_SECRET:
            r = self.client.get(f"/api/papers/{paper_id}/export")
            self.assertEqual(r.status_code, 200)
            body = r.json()
            self.assertIn("correct_answer", body["questions"][0])
            return

        denied = self.client.get(f"/api/papers/{paper_id}/export")
        self.assertEqual(denied.status_code, 401)

        ok = self.client.get(
            f"/api/papers/{paper_id}/export",
            headers={"X-AI-Engine-Secret": AI_ENGINE_SECRET},
        )
        self.assertEqual(ok.status_code, 200)
        body = ok.json()
        self.assertEqual(body["paper_id"], paper_id)
        self.assertGreater(len(body["questions"]), 0)
        self.assertIn("correct_answer", body["questions"][0])
        self.assertNotIn("correct_answer", self.client.get(f"/api/exams/{paper_id}").json()["questions"][0])


if __name__ == "__main__":
    unittest.main()
