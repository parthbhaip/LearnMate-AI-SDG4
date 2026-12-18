import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from app.server import LearnMateHandler, find_answer


class LearnMateRetrievalTests(unittest.TestCase):
    def test_machine_learning_question_matches(self):
        result = find_answer("What is machine learning?")
        self.assertTrue(result["matched"])
        self.assertEqual(result["topic"], "Machine Learning")
        self.assertIn("learn patterns", result["answer"])

    def test_detailed_mode_returns_more_detail(self):
        simple = find_answer("What is NLP?", mode="Simple")
        detailed = find_answer("What is NLP?", mode="Detailed")
        self.assertTrue(simple["matched"])
        self.assertTrue(detailed["matched"])
        self.assertGreater(len(detailed["answer"]), len(simple["answer"]))

    def test_unrelated_question_uses_fallback(self):
        result = find_answer("What is the capital of France?")
        self.assertFalse(result["matched"])
        self.assertIsNone(result["source"])

    def test_topic_filter_is_applied(self):
        result = find_answer("What is tokenization?", topic="Python Fundamentals")
        self.assertFalse(result["matched"])


class LearnMateHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), LearnMateHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def post_json(self, path, payload):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=3)
        body = json.dumps(payload)
        conn.request("POST", path, body=body, headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        data = json.loads(response.read().decode("utf-8"))
        status = response.status
        conn.close()
        return status, data

    def test_api_ask_returns_answer(self):
        status, result = self.post_json("/api/ask", {"question": "What is machine learning?", "topic": "All topics", "mode": "Simple"})
        self.assertEqual(status, 200)
        self.assertTrue(result["matched"])

    def test_api_rejects_empty_question(self):
        status, result = self.post_json("/api/ask", {"question": ""})
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_quiz_answer_is_checked(self):
        status, result = self.post_json("/api/quiz/check", {"id": "q1", "answer_index": 0})
        self.assertEqual(status, 200)
        self.assertTrue(result["correct"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
