# chat_loop.py - a conversation with a role, memory and a limit on how much it remembers
from llm import chat

SYSTEM = ("You are LabMate, a security assistant for a home lab. Answer in plain English, briefly. "
          "If you are not sure, say so. Never give steps for attacking systems the user does not own.")
KEEP = 6                                      # remember the last 6 messages, so the context window never overflows

history = []
while True:
    question = input("You (blank to stop): ").strip()
    if not question:
        break
    history.append({"role": "user", "content": question})
    history = history[-KEEP:]
    reply, tokens = chat([{"role": "system", "content": SYSTEM}] + history, temperature=0.2)
    history.append({"role": "assistant", "content": reply["content"]})
    print(f"LabMate: {reply['content']}\n  [{tokens['in']} in / {tokens['out']} out]")
