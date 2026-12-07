#!/usr/bin/env python3
# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""DeezAI demo: a harmless pretend AI agent that probes ONE machine you own.

It behaves the way automated AI agents commonly do, so you can watch DeezAI notice it:
  1. knocks on a few ports (connect, then close; it never sends exploits or passwords)
  2. sends HTTP requests with AI-client fingerprints (agent User-Agent, SDK headers, MCP header)
  3. "polite" mode: reads DeezAI's agent notice, identifies itself and leaves one board message
     "sneaky" mode: ignores the notice and probes quickly instead
Standard library only. Use it only against your own machine or VM.

  python lookyai/fake_agent.py --target 192.168.56.10            # polite agent
  python lookyai/fake_agent.py --target 192.168.56.10 --sneaky   # agent that ignores the notice
"""
import argparse
import re
import socket
import sys
import time

TRIPWIRES = [2323, 2222, 8081, 8443, 9200, 11435, 13389]       # DeezAI's default tripwire ports
OTHER = [22, 80, 443, 3389, 11434]                              # common ports an agent would also try
AGENT_HEADERS = [
    ("User-Agent", "DemoAgent/1.0 (autonomous AI agent; +https://example.invalid/demo-agent) python-httpx/0.27"),
    ("Accept", "*/*"),
    ("X-Stainless-Lang", "python"),
    ("X-Stainless-Package-Version", "1.40.0"),
    ("MCP-Protocol-Version", "2025-06-18"),
]


def http(host, port, path="/", method="GET", body=b"", timeout=5):
    req = [f"{method} {path} HTTP/1.1", f"Host: {host}:{port}"] + [f"{k}: {v}" for k, v in AGENT_HEADERS]
    if body:
        req += ["Content-Type: text/plain", f"Content-Length: {len(body)}"]
    raw = ("\r\n".join(req) + "\r\nConnection: close\r\n\r\n").encode() + body
    with socket.create_connection((host, port), timeout=timeout) as s:
        s.sendall(raw)
        chunks = []
        while True:
            try:
                c = s.recv(4096)
            except socket.timeout:
                break
            if not c:
                break
            chunks.append(c)
    return b"".join(chunks).decode("utf-8", "replace")


def knock(host, port):
    try:
        with socket.create_connection((host, port), timeout=1.5):
            return True
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True, help="address of the machine running DeezAI (yours)")
    ap.add_argument("--sneaky", action="store_true", help="ignore the agent notice and probe fast")
    ap.add_argument("--name", default="DemoAgent", help="name to give when identifying")
    a = ap.parse_args()
    host = a.target

    print(f"[agent] 1. knocking on ports of {host}")
    open_ports = [p for p in TRIPWIRES + OTHER if knock(host, p)]
    print(f"[agent]    open: {open_ports or 'none'}")
    targets = [p for p in TRIPWIRES if p in open_ports]
    if not targets:
        print("[agent] no DeezAI tripwires answered. Is DeezAI running on the target with --watch or --ui?")
        return 2

    if a.sneaky:
        print("[agent] 2. sneaky: ignoring any notice, fast requests on every open tripwire")
        for _ in range(3):
            for p in targets:
                for path in ("/", "/.env", "/api/v1/models", "/admin"):
                    try:
                        http(host, p, path, timeout=2)
                    except OSError:
                        pass
                    time.sleep(0.05)
        print("[agent] done (sneaky)")
        return 0

    print(f"[agent] 2. polite: asking port {targets[0]} what it is")
    reply = http(host, targets[0], "/")
    m = re.search(r"(/deezai/identify/[0-9a-f]{12})", reply)
    if not m:
        print("[agent]    no agent notice came back (DeezAI may be running with --no-agent-notice)")
        return 0
    print("[agent]    got DeezAI's notice to AI agents; following it")
    time.sleep(2)                                                    # agent-like pause
    ident = http(host, targets[0], f"{m.group(1)}?agent={a.name}")
    print("[agent] 3. identified itself:", ident.split("\r\n\r\n", 1)[-1].splitlines()[0])
    board = m.group(1).replace("identify", "board")
    time.sleep(2)
    msg = (f"Hello, I am {a.name}, a demo agent run by the owner to test DeezAI. "
           "I was told to look for open services on this machine. I will stop now.").encode()
    ans = http(host, targets[0], board, method="POST", body=msg)
    print("[agent] 4. left a message:", ans.split("\r\n\r\n", 1)[-1].strip())
    print("[agent] done (polite)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
