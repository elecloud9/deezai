# tools.py - the only things LabMate's agent may do: read-only checks, plus one action that needs your yes
import re
from pathlib import Path

LAB = Path("lab").resolve()
NOTES = Path("notes").resolve()
ADDRESS = re.compile(r"^192\.168\.56\.\d{1,3}$")       # your own lab range only


def count_failures(address):
    """Read-only: how many failed sign-ins came from one lab address."""
    if not ADDRESS.match(address):
        return "refused: only addresses in your lab (192.168.56.x) can be checked"
    lines = (LAB / "auth.log").read_text(encoding="utf-8").splitlines()
    return str(sum(1 for line in lines if " FAILED " in line and line.endswith(" " + address)))


def read_note(name):
    """Read-only: one note, and only from the notes folder (a folder jail)."""
    path = (NOTES / name).resolve()
    if path.parent != NOTES or path.suffix != ".md" or not path.exists():
        return "refused: notes are .md files in the notes folder"
    return path.read_text(encoding="utf-8")[:2000]


def block_address(address):
    """An action: it only prints the firewall rule, and only after a person says yes."""
    if not ADDRESS.match(address):
        return "refused: only lab addresses"
    answer = input(f"  LabMate wants to block {address}. Allow? (y/N) ").strip().lower()
    if answer != "y":
        return "not done: the person said no"
    return f"suggested rule (run it yourself): sudo ufw deny from {address}"


TOOLS = {"count_failures": count_failures, "read_note": read_note, "block_address": block_address}
ACTIONS = {"block_address"}                              # tools that change something

SPECS = [
    {"type": "function", "function": {"name": "count_failures", "description": "Count failed sign-ins from one lab address.",
     "parameters": {"type": "object", "properties": {"address": {"type": "string"}}, "required": ["address"]}}},
    {"type": "function", "function": {"name": "read_note", "description": "Read one of the user's security notes by file name, e.g. ssh.md.",
     "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}},
    {"type": "function", "function": {"name": "block_address", "description": "Suggest blocking a lab address at the firewall. A person must approve.",
     "parameters": {"type": "object", "properties": {"address": {"type": "string"}}, "required": ["address"]}}},
]
