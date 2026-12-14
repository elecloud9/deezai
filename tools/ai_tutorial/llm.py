# llm.py - talk to a model running on your own computer (Ollama), with only the standard library
import json
import os
import urllib.error
import urllib.request

HOST = os.environ.get("LABMATE_OLLAMA", "http://127.0.0.1:11434")   # your own computer (or the sandbox's model box): nothing leaves it
MODEL = "gemma4:e2b"                    # any model tagged "tools" on ollama.com works
EMBED_MODEL = "embeddinggemma"


def _post(path, body, timeout=120):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as err:
        raise SystemExit(f"Can't reach Ollama at {HOST}: is it running? ({err.reason})")


def chat(messages, model=MODEL, temperature=0.2, fmt=None, tools=None):
    """Send the conversation; return the model's message (a dict) and the token counts."""
    body = {"model": model, "messages": messages, "stream": False, "options": {"temperature": temperature}}
    if fmt is not None:
        body["format"] = fmt
    if tools:
        body["tools"] = tools
    reply = _post("/api/chat", body)
    return reply["message"], {"in": reply.get("prompt_eval_count", 0), "out": reply.get("eval_count", 0)}


def embed(texts, model=EMBED_MODEL):
    """Turn each text into a list of numbers (a vector) that captures its meaning."""
    return _post("/api/embed", {"model": model, "input": texts})["embeddings"]
