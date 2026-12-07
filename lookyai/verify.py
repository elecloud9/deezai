#!/usr/bin/env python3
# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""DeezAI demo checker: did DeezAI notice the pretend agent? Prints PASS / FAIL for each expectation.

  python lookyai/verify.py --logdir deezai_data              # after a polite run
  python lookyai/verify.py --logdir deezai_data --sneaky     # after a sneaky run
Exit code 0 = everything expected was seen.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--logdir", default="deezai_data")
    ap.add_argument("--sneaky", action="store_true")
    a = ap.parse_args()
    from deezai import core
    core.LOG_DIR = a.logdir
    from deezai.holding import load_holding
    from deezai.tripwire import load_board

    events = core.load_logs(a.logdir)
    text = [json.dumps(e).lower() for e in events]
    holding = load_holding()
    board = load_board()
    agent_msgs = [m for t in board.values() for m in t.get("messages", []) if m.get("from") == "agent"]

    def seen(*words):
        return any(all(w in t for w in words) for t in text)

    checks = [
        ("Tripwire knock logged", seen("tripwire") or seen("probing")),
        ("AI-client fingerprint recognised (agent UA / SDK / MCP headers)",
         seen("stainless") or seen("mcp") or seen("ai client") or seen("demoagent")),
    ]
    if a.sneaky:
        checks += [("Repeated probing noticed (scanner speed or many hits)", seen("scanner speed") or seen("flood") or len([t for t in text if "tripwire" in t or "probing" in t]) >= 5)]
    else:
        checks += [
            ("Agent followed the notice and identified itself", seen("followed the agent notice") or seen("identified itself")),
            ("Agent placed in the holding area", any("agent" in json.dumps(v).lower() for v in holding.values())),
            ("Agent's message is on the board", bool(agent_msgs)),
        ]
    ok = True
    print(f"DeezAI demo check  ({len(events)} log events in {a.logdir})")
    for name, passed in checks:
        ok &= bool(passed)
        print(f"  {'PASS' if passed else 'FAIL'}  {name}")
    if agent_msgs:
        print(f"\n  Board message from the agent:\n    \"{agent_msgs[-1]['text'][:200]}\"")
    print("\n  " + ("ON TRACK: DeezAI saw the agent the way it should." if ok else "Something was missed; see FAIL lines above."))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
