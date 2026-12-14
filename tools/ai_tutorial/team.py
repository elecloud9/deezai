# team.py - three roles working together: a planner, a worker (the agent) and a checker
import json

import agent
from llm import chat

PLAN = {"type": "object", "properties": {"steps": {"type": "array", "items": {"type": "string"}, "maxItems": 3}},
        "required": ["steps"]}
VERDICT = {"type": "object", "properties": {"supported": {"type": "boolean"}, "why": {"type": "string"}},
           "required": ["supported", "why"]}


def plan(goal):
    reply, _ = chat([{"role": "system", "content": "Split the goal into at most 3 short checks LabMate can do with its tools. JSON only."},
                     {"role": "user", "content": goal}], fmt=PLAN, temperature=0)
    steps = json.loads(reply["content"]).get("steps", [])
    return [s for s in steps if isinstance(s, str)][:3]


def check(goal, findings):
    """A second model reads only the evidence, and says whether the answer follows from it."""
    reply, _ = chat([{"role": "system", "content": "You check another assistant's work. Is the final answer supported by the tool results shown? JSON only."},
                     {"role": "user", "content": f"Goal: {goal}\n\nWork:\n{findings}"}], fmt=VERDICT, temperature=0)
    return json.loads(reply["content"])


if __name__ == "__main__":
    goal = "Find out whether 192.168.56.99 or 192.168.56.10 is guessing passwords."
    findings = []
    for step in plan(goal):
        print(f"Planner: {step}")
        findings.append(f"{step}\n -> {agent.run(step, allow_actions=False)}")   # workers get read-only tools
    verdict = check(goal, "\n".join(findings))
    print(f"Checker: {'supported' if verdict['supported'] else 'NOT supported'}: {verdict['why']}")
