import json
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
KNOWLEDGE_DIR = ROOT / "knowledge"
INDEX_FILE = ROOT / "rag_index.json"
STOP_WORDS = {"the", "a", "an", "and", "or", "to", "of", "for", "with", "in", "on"}


def tokenize(text):
    return [
        word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if word not in STOP_WORDS
    ]


def rebuild_index():
    documents = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        frequencies = {}
        for token in tokenize(text):
            frequencies[token] = frequencies.get(token, 0) + 1
        documents.append({"title": path.stem, "path": str(path), "text": text, "tf": frequencies})
    INDEX_FILE.write_text(json.dumps(documents, ensure_ascii=False, indent=2), encoding="utf-8")
    return documents


def retrieve(query, limit=2):
    documents = rebuild_index()
    query_terms = set(tokenize(query))
    if not query_terms:
        return []

    ranked = []
    for document in documents:
        frequency = document["tf"]
        score = sum(frequency.get(term, 0) for term in query_terms)
        if score:
            title_match = sum(term in document["title"] for term in query_terms)
            ranked.append((score + title_match, document))
    ranked.sort(key=lambda item: item[0], reverse=True)

    return [
        {
            "title": document["title"],
            "path": document["path"],
            "excerpt": document["text"][:700],
            "score": score,
        }
        for score, document in ranked[:limit]
    ]


DEVELOPMENT_PROMPT = """
Develop the IoT dashboard using app.py. Configure MQTT broker 192.168.232.253,
port 1883, and subscribe to arduino/thermo, arduino/distance, arduino/knob,
arduino/movement, and arduino/buttons. Use Flask, thread-safe sensor storage,
JSON API polling, and pytest unit tests. Do not require physical hardware in tests.
"""


CONFIG = {
    "application": "iot-monitoring-dashboard",
    "source_files": ["app.py", "test_app.py", "knowledge/", "Dockerfile", "Jenkinsfile"],
    "mqtt": {"broker": "192.168.232.253", "port": 1883, "topics": [
        "arduino/thermo",
        "arduino/distance",
        "arduino/knob",
        "arduino/movement",
        "arduino/buttons",
    ]},
    "test_command": "python -m pytest -v",
    "syntax_command": "python -m py_compile app.py agent.py test_app.py",
    "publish_require_approval": True,
}


if __name__ == "__main__":
    print(json.dumps(CONFIG, indent=2))
