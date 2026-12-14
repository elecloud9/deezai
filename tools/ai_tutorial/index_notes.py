# index_notes.py - turn your notes into vectors once, and save them (the "index")
import json
from pathlib import Path

from llm import embed

chunks = []
for path in sorted(Path("notes").glob("*.md")):
    for part in path.read_text(encoding="utf-8").split("\n\n"):   # one paragraph = one chunk
        if part.strip():
            chunks.append({"source": path.name, "text": part.strip()})

vectors = embed([c["text"] for c in chunks])
for chunk, vector in zip(chunks, vectors):
    chunk["vector"] = vector
Path("index.json").write_text(json.dumps(chunks), encoding="utf-8")
print(f"Indexed {len(chunks)} chunks from {len({c['source'] for c in chunks})} notes.")
