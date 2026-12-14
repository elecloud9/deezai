# labmate.py - the finished assistant: every level working together, with the guard rails on
import agent
from ask_notes import answer
from guards import Budget, check_input, check_output
from triage import triage

HELP = "Start with  alert:  to sort an alert,  notes:  to ask your notes, or just ask (read-only checks). Blank to stop."
budget = Budget(calls=20, tokens=50_000, seconds=600)
print(HELP)
while True:
    text = input("> ").strip()
    if not text:
        break
    try:
        text = check_input(text)
        budget.spend({"in": len(text) // 4, "out": 0})          # a rough count per question; the model calls are capped too
    except (ValueError, RuntimeError) as err:
        print(f"  refused: {err}")
        continue
    if text.lower().startswith("alert:"):
        result = triage(text[6:].strip())
        reply = f"{result['severity'].upper()}: {result['reason']} Next: {result['next_step']}"
    elif text.lower().startswith("notes:"):
        reply, sources = answer(text[6:].strip())
        reply += f"  (sources: {', '.join(sources) or 'none'})"
    else:
        reply = agent.run(text, allow_actions=False)              # read-only unless you change this on purpose
    reply, flags = check_output(reply)
    print(f"  {reply}")
    for flag in flags:
        print(f"  ! {flag}")
