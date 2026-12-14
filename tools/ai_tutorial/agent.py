# agent.py - the agent loop: the model asks for a tool, we check it, run it, and hand back the result
import json
import os
import time

from llm import chat
from tools import ACTIONS, SPECS, TOOLS

MAX_STEPS = 5                 # an agent must always stop
LOG = os.environ.get("LABMATE_LOG", "agent_log.jsonl")   # in the sandbox, the only folder it can write


def log(event, **data):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **data}) + "\n")


def run(task, allow_actions=True):
    messages = [
        {"role": "system", "content": "You are LabMate. Use the tools to check facts before answering. "
                                      "Only suggest blocking an address when the evidence is clear."},
        {"role": "user", "content": task},
    ]
    specs = SPECS if allow_actions else [s for s in SPECS if s["function"]["name"] not in ACTIONS]
    allowed = {s["function"]["name"] for s in specs}
    log("task", task=task)
    for step in range(1, MAX_STEPS + 1):
        reply, _tokens = chat(messages, tools=specs, temperature=0)
        messages.append(reply)
        calls = reply.get("tool_calls") or []
        if not calls:
            log("answer", text=reply["content"])
            return reply["content"]
        for call in calls:
            name, args = call["function"]["name"], call["function"].get("arguments") or {}
            if name not in allowed:                                    # never trust the model's choice of tool
                result = f"refused: {name} is not allowed here"
            else:
                try:
                    result = TOOLS[name](**args)
                except TypeError:
                    result = "refused: wrong arguments"
            log("tool", step=step, name=name, args=args, result=result)
            print(f"  step {step}: {name}({args}) -> {result}")
            messages.append({"role": "tool", "tool_name": name, "content": result})
    log("stopped", reason="step limit")
    return "Stopped: too many steps. Check the log."


if __name__ == "__main__":
    print(run("Is anyone guessing passwords from 192.168.56.99? If so, suggest blocking it."))
