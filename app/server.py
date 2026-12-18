"""LearnMate AI - offline-first educational support chatbot.

This prototype uses a transparent TF-IDF/cosine-similarity retrieval engine
implemented with the Python standard library. It does not call an external
LLM or transmit student messages to a third party.
"""
from __future__ import annotations

import json
import math
import random
import re
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "app"
DATA_DIR = ROOT / "data"
INDEX_FILE = APP_DIR / "index.html"
CSS_FILE = APP_DIR / "styles.css"
JS_FILE = APP_DIR / "app.js"
KB_FILE = DATA_DIR / "knowledge_base.json"
QUIZ_FILE = DATA_DIR / "quiz_bank.json"
MAX_BODY_BYTES = 16_384
MIN_MATCH_SCORE = 0.12


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


KNOWLEDGE_BASE = load_json(KB_FILE)
QUIZ_BANK = load_json(QUIZ_FILE)


def tokenize(text: str) -> list[str]:
    """Lowercase tokenization with a small stop-word list."""
    stop_words = {
        "a", "an", "and", "are", "as", "at", "be", "by", "can", "do",
        "for", "from", "how", "i", "in", "is", "it", "me", "of", "on",
        "or", "please", "the", "to", "what", "when", "where", "which",
        "who", "why", "with", "you", "your", "explain", "tell", "about",
    }
    return [t for t in re.findall(r"[a-zA-Z0-9]+", text.lower()) if t not in stop_words]


def build_index(entries: list[dict[str, Any]]) -> tuple[list[Counter[str]], dict[str, float], list[str]]:
    """Build a compact TF-IDF index for the knowledge base."""
    documents: list[str] = []
    for entry in entries:
        searchable = " ".join([
            entry.get("title", ""),
            entry.get("topic", ""),
            entry.get("question", ""),
            " ".join(entry.get("keywords", [])),
        ])
        documents.append(searchable)

    tokenized = [tokenize(doc) for doc in documents]
    term_counts = [Counter(tokens) for tokens in tokenized]
    doc_frequency: Counter[str] = Counter()
    for tokens in tokenized:
        doc_frequency.update(set(tokens))

    total_docs = max(len(documents), 1)
    idf = {
        term: math.log((1 + total_docs) / (1 + count)) + 1.0
        for term, count in doc_frequency.items()
    }
    return term_counts, idf, documents


TERM_COUNTS, IDF, SEARCH_DOCUMENTS = build_index(KNOWLEDGE_BASE)


def vectorize(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    counts = Counter(tokens)
    if not counts:
        return {}
    total = sum(counts.values())
    return {term: (count / total) * idf.get(term, 1.0) for term, count in counts.items()}


def cosine_similarity(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    dot = sum(value * right.get(term, 0.0) for term, value in left.items())
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def find_answer(question: str, topic: str = "All topics", mode: str = "Simple") -> dict[str, Any]:
    query_vector = vectorize(tokenize(question), IDF)
    if not query_vector:
        return {
            "matched": False,
            "answer": "Please enter a question with a few meaningful words, such as 'What is machine learning?'",
            "source": None,
            "score": 0.0,
        }

    ranked: list[tuple[float, int]] = []
    for index, entry in enumerate(KNOWLEDGE_BASE):
        if topic not in ("All topics", "") and entry.get("topic") != topic:
            continue
        doc_vector = vectorize(tokenize(SEARCH_DOCUMENTS[index]), IDF)
        score = cosine_similarity(query_vector, doc_vector)
        ranked.append((score, index))

    if not ranked:
        return {"matched": False, "answer": "I do not have material for that topic yet. Choose another topic or ask a general question.", "source": None, "score": 0.0}

    score, best_index = max(ranked, key=lambda item: item[0])
    if score < MIN_MATCH_SCORE:
        return {
            "matched": False,
            "answer": "I could not find a reliable match in my study notes. Try rephrasing the question or choose one of the suggested topics. For course-specific guidance, check with your teacher.",
            "source": None,
            "score": round(score, 3),
        }

    entry = KNOWLEDGE_BASE[best_index]
    answer_key = "detailed_answer" if mode == "Detailed" else "simple_answer"
    answer = entry.get(answer_key) or entry.get("simple_answer", "")
    return {
        "matched": True,
        "answer": answer,
        "source": entry.get("title"),
        "topic": entry.get("topic"),
        "score": round(score, 3),
    }


class LearnMateHandler(BaseHTTPRequestHandler):
    server_version = "LearnMate/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        # Keep demo logs compact; HTTP errors still use standard status codes.
        print("[LearnMate] " + (fmt % args))

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _read_json(self) -> dict[str, Any] | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length <= 0 or length > MAX_BODY_BYTES:
            return None
        try:
            raw = self.rfile.read(length)
            value = json.loads(raw.decode("utf-8"))
            return value if isinstance(value, dict) else None
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler contract
        path = urlparse(self.path).path
        if path == "/":
            self._serve_file(INDEX_FILE, "text/html; charset=utf-8")
        elif path == "/styles.css":
            self._serve_file(CSS_FILE, "text/css; charset=utf-8")
        elif path == "/app.js":
            self._serve_file(JS_FILE, "application/javascript; charset=utf-8")
        elif path == "/api/topics":
            topics = sorted({entry["topic"] for entry in KNOWLEDGE_BASE})
            self._send_json(200, {"topics": topics})
        elif path == "/api/quiz":
            item = random.choice(QUIZ_BANK)
            public_item = {key: item[key] for key in ("id", "question", "options", "topic")}
            self._send_json(200, {"question": public_item})
        else:
            self._send_json(404, {"error": "Not found"})

    def _serve_file(self, path: Path, content_type: str) -> None:
        try:
            self._send(200, path.read_bytes(), content_type)
        except OSError:
            self._send_json(500, {"error": "Application file is missing"})

    def do_POST(self) -> None:  # noqa: N802 - stdlib handler contract
        path = urlparse(self.path).path
        payload = self._read_json()
        if payload is None:
            self._send_json(400, {"error": "Send a valid JSON object smaller than 16 KB."})
            return

        if path == "/api/ask":
            question = payload.get("question", "")
            topic = payload.get("topic", "All topics")
            mode = payload.get("mode", "Simple")
            if not isinstance(question, str) or not question.strip() or len(question) > 500:
                self._send_json(400, {"error": "Question must contain 1 to 500 characters."})
                return
            if not isinstance(topic, str) or len(topic) > 80:
                self._send_json(400, {"error": "Invalid topic."})
                return
            if mode not in ("Simple", "Detailed"):
                mode = "Simple"
            self._send_json(200, find_answer(question.strip(), topic, mode))
            return

        if path == "/api/quiz/check":
            quiz_id = payload.get("id")
            answer_index = payload.get("answer_index")
            item = next((q for q in QUIZ_BANK if q["id"] == quiz_id), None)
            if item is None or not isinstance(answer_index, int) or not 0 <= answer_index < len(item["options"]):
                self._send_json(400, {"error": "Invalid quiz answer."})
                return
            correct = answer_index == item["answer_index"]
            self._send_json(200, {
                "correct": correct,
                "feedback": item["explanation"] if correct else "Not quite. " + item["explanation"],
                "correct_option": item["options"][item["answer_index"]],
            })
            return

        self._send_json(404, {"error": "Not found"})


def main() -> None:
    host = "127.0.0.1"
    port = 8000
    server = ThreadingHTTPServer((host, port), LearnMateHandler)
    print(f"LearnMate AI is running at http://{host}:{port}")
    print("Press Ctrl+C to stop the local demo server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping LearnMate AI...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
