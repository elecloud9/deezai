# first.py - your first question to a local model
from llm import chat

messages = [{"role": "user", "content": "In one sentence: what is a brute-force attack?"}]
reply, tokens = chat(messages)
print(reply["content"])
print(f"({tokens['in']} tokens in, {tokens['out']} tokens out)")
