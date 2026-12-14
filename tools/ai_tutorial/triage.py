# triage.py - ask for an answer in a fixed shape (JSON), check it, and retry if it's wrong
import json

from llm import chat

SCHEMA = {
    "type": "object",
    "properties": {
        "severity": {"type": "string", "enum": ["info", "low", "medium", "high"]},
        "reason": {"type": "string"},
        "next_step": {"type": "string"},
    },
    "required": ["severity", "reason", "next_step"],
}
SEVERITIES = SCHEMA["properties"]["severity"]["enum"]


def valid(answer):
    """Our own check: never trust that the model followed the schema."""
    return (isinstance(answer, dict) and answer.get("severity") in SEVERITIES
            and isinstance(answer.get("reason"), str) and isinstance(answer.get("next_step"), str)
            and 0 < len(answer["reason"]) <= 300 and len(answer["next_step"]) <= 300)


def triage(alert, tries=3):
    messages = [
        {"role": "system", "content": "You sort security alerts from a home lab. Reply only with JSON in the given shape."},
        {"role": "user", "content": f"Alert:\n{alert}"},
    ]
    for _ in range(tries):
        reply, _tokens = chat(messages, temperature=0, fmt=SCHEMA)
        try:
            answer = json.loads(reply["content"])        # json.loads only reads data; it never runs anything
        except json.JSONDecodeError:
            continue
        if valid(answer):
            return answer
    return {"severity": "medium", "reason": "the model's answer could not be checked", "next_step": "read the alert yourself"}


if __name__ == "__main__":
    for alert in ["6 failed sign-ins for admin from 192.168.56.99 in 10 seconds",
                  "userb signed in from 192.168.56.21 at 09:01"]:
        print(alert, "->", triage(alert))
