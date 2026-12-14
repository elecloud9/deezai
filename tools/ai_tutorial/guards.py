# guards.py - guard rails around every model call: check what goes in, check what comes out, cap the spend
import re
import time

from llm import chat

SECRETS = [re.compile(p) for p in (r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"ghp_[A-Za-z0-9]{36}",
                                     r"(?i)\b(password|passwd|pwd)\s*[:=]\s*\S+")]
RISKY = [re.compile(p) for p in (r"(?i)\brm\s+-rf\b", r"(?i)curl[^|\n]*\|\s*(ba)?sh", r"(?i)\bformat\s+[a-z]:", r"(?i)invoke-expression|\biex\b")]
LINKS = re.compile(r"https?://([^/\s]+)")
TRUSTED = {"owasp.org", "www.ncsc.gov.uk", "attack.mitre.org", "example.org"}
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class Budget:
    """Stop runaway agents: a cap on calls, tokens and time."""
    def __init__(self, calls=10, tokens=20_000, seconds=120):
        self.calls, self.tokens, self.deadline = calls, tokens, time.monotonic() + seconds

    def spend(self, used):
        self.calls -= 1
        self.tokens -= used["in"] + used["out"]
        if self.calls < 0 or self.tokens < 0 or time.monotonic() > self.deadline:
            raise RuntimeError("budget used up: stopping")


def check_input(text, limit=4000):
    """Before anything goes to a model: no secrets, no hidden control characters, not too long."""
    text = CONTROL.sub("", text)[:limit]
    for pattern in SECRETS:
        if pattern.search(text):
            raise ValueError("this looks like it contains a secret: remove it before asking")
    return text


def check_output(text):
    """Before anyone acts on an answer: hide secrets, flag risky commands and links to unknown sites."""
    flags = []
    for pattern in SECRETS:
        if pattern.search(text):
            text = pattern.sub("[hidden]", text)
            flags.append("a secret was hidden")
    if any(p.search(text) for p in RISKY):
        flags.append("contains a risky command: don't run it without reading it")
    for host in LINKS.findall(text):
        if host.lower() not in TRUSTED:
            flags.append(f"links to {host}, which is not on the trusted list")
    return text, flags


def guarded_chat(question, budget, system="You are LabMate, a careful security assistant."):
    question = check_input(question)
    reply, used = chat([{"role": "system", "content": system}, {"role": "user", "content": question}])
    budget.spend(used)
    return check_output(reply["content"])


if __name__ == "__main__":
    budget = Budget(calls=3)
    for q in ["How do I check who is signed in to my Linux lab server?",
              "Is my key AKIAABCDEFGHIJKLMNOP safe to share?"]:
        try:
            text, flags = guarded_chat(q, budget)
            print(f"Q: {q}\nA: {text}\n   flags: {flags or 'none'}\n")
        except ValueError as err:
            print(f"Q: {q}\n   refused: {err}\n")
