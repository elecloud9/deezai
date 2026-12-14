# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The Python security tutorial on the Code editors page (/code, section #python), issue #73.

Edit the steps here, then run:  python tools/py_tutorial.py
It writes the steps as JSON into deezai/web/tutorials.html, between the PY-TUTORIAL markers.
Same body items as tools/bash_tutorial.py: p, code (one row per line with its meaning), out, tip, warn, q, table.

Windows + VS Code + Python 3. The learner types and runs everything in their own VS Code; DeezAI never runs it.
Defensive only, with made-up data (example.org, 192.168.56.x, my-laptop). The project that runs through it is LabWatch.
"""
import json
import pathlib
import re

PS = "Type in the VS Code terminal (PowerShell)"

STEPS = [
    # ------------------------------------------------------------------ part A
    {"id": "py-ready", "part": "A. Python basics", "title": "Get ready",
     "goal": "Install Python and VS Code, make a project folder with its own virtual environment, and run your first line.",
     "body": [
         ["p", "Python is a programming language that reads almost like English. Security teams use it every day to read logs, check files and tie tools together. In this tutorial you build LabWatch: a small toolkit that checks whether files have changed, reads a web server log for suspicious requests and writes a report."],
         ["code", PS, [
             ["winget search Python.Python", "List the Python versions winget can install. Pick the highest 3.x number."],
             ["winget install --id Python.Python.3.15 -e", "Install Python 3.15 (use the highest number the search showed). -e means exactly this id."],
             ["winget install --id Microsoft.VisualStudioCode -e", "Install VS Code, if you do not have it. Then add the Python extension from Microsoft inside VS Code."],
             ["mkdir $HOME\\labwatch; cd $HOME\\labwatch", "Make a project folder and go into it. Open it in VS Code with File > Open Folder."],
             ["py -m venv .venv", "Make a virtual environment: a private copy of Python for this project, so its packages don't mix with others."],
             [".venv\\Scripts\\Activate.ps1", "Switch it on. Your prompt now starts with (.venv)."],
             ["python -c \"print('LabWatch is ready')\"", "Run one line of Python to check it works."],
         ]],
         ["out", "LabWatch is ready"],
         ["warn", "If PowerShell says running scripts is disabled, run  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned  once, then activate again. It only affects your own account."],
         ["tip", "pip installs packages from pypi.org. Install only what you need, check the package's page first (name, author, downloads), and record versions in requirements.txt. Later, pip-audit checks those versions for known flaws."],
         ["q", "Why does each project get its own .venv instead of installing everything into one Python?"],
     ]},
    {"id": "py-vars", "part": "A. Python basics", "title": "Variables, types and input",
     "goal": "Ask for a port number and refuse anything that isn't one: never trust input.",
     "body": [
         ["code", "File: port.py", [
             ["# port.py - read a port number safely", "A comment: Python ignores everything after #."],
             ["text = input(\"Port number: \").strip()", "input() always gives text (a str). strip() removes spaces at the ends."],
             ["try:", "Try something that might fail..."],
             ["    port = int(text)", "...turn the text into a whole number (an int). Typing 'abc' makes this fail."],
             ["except ValueError:", "...and if it does, Python jumps here instead of crashing."],
             ["    print(\"That is not a number.\")", "Tell the person what went wrong, in plain words."],
             ["    raise SystemExit(1)", "Stop the program with exit code 1, meaning 'did not work'."],
             ["if not 0 <= port <= 65535:", "Ports only go from 0 to 65535. Anything else is a mistake or a trick."],
             ["    print(f\"{port} is out of range.\")", "An f-string: {port} is replaced by the value."],
             ["else:", ""],
             ["    print(f\"Port {port} looks valid.\")", ""],
         ]],
         ["code", PS, [["python port.py", "Run it. Try 443, then 70000, then hello."]]],
         ["out", "Port number: 70000\n70000 is out of range."],
         ["table", ["Type", "Example", "What it holds"], [["str", "\"my-laptop\"", "text"], ["int", "443", "whole numbers"], ["float", "0.5", "numbers with a point"], ["bool", "True", "yes or no"]]],
         ["q", "What would happen without the try/except if someone typed 44three?"],
     ]},
    {"id": "py-flow", "part": "A. Python basics", "title": "Choices and loops",
     "goal": "Sort ports into their kinds, and give three tries before stopping.",
     "body": [
         ["code", "File: kinds.py", [
             ["def kind(port):", "def makes a function: a named piece of code you can reuse. (More in step 6.)"],
             ["    if port < 1024:", "Python uses indentation (4 spaces) to show what belongs inside the if."],
             ["        return \"well-known (system services)\"", "Ports below 1024 belong to standard services: 22 SSH, 80 web, 443 secure web."],
             ["    elif port < 49152:", "elif means 'else if'."],
             ["        return \"registered (applications)\"", ""],
             ["    return \"dynamic (short-lived connections)\"", "Anything left over."],
             ["", ""],
             ["for attempt in range(3):", "Loop three times: attempt is 0, then 1, then 2."],
             ["    text = input(\"Port: \")", ""],
             ["    if text.isdigit() and int(text) <= 65535:", "isdigit() is True only for plain digits, so no minus signs or letters."],
             ["        print(text, \"is\", kind(int(text)))", ""],
             ["        break", "break leaves the loop early: we got a good answer."],
             ["    print(\"Try again.\")", ""],
             ["else:", "A for loop's else runs only if the loop never hit break."],
             ["    print(\"Three wrong tries: stopping.\")", "Limiting tries is the same idea as locking an account after too many failed passwords."],
         ]],
         ["q", "Which kind is 3389 (Windows Remote Desktop), and why is it a port worth watching?"],
     ]},
    # ------------------------------------------------------------------ part B
    {"id": "py-data", "part": "B. Working with data", "title": "Lists, dictionaries and sets",
     "goal": "Count requests per address and spot the one that knocks far too often.",
     "body": [
         ["code", "File: counts.py", [
             ["from collections import Counter", "Counter is a ready-made dictionary for counting things."],
             ["requests = [\"192.168.56.10\", \"192.168.56.21\", \"192.168.56.10\",", "A list: items in order, in square brackets. These are made-up lab addresses."],
             ["            \"192.168.56.99\", \"192.168.56.99\", \"192.168.56.99\", \"192.168.56.99\"]", ""],
             ["known_good = {\"192.168.56.10\", \"192.168.56.21\"}", "A set: no order, no repeats, very fast to ask 'is this in it?'."],
             ["counts = Counter(requests)", "Now counts[\"192.168.56.99\"] is 4."],
             ["for addr, n in counts.most_common():", "most_common() gives (address, count) pairs, biggest first."],
             ["    note = \"\" if addr in known_good else \"  <- not on the known list\"", "A one-line if: pick one text or the other."],
             ["    print(f\"{addr:15} {n:3}{note}\")", ":15 pads the address to 15 characters so the columns line up."],
         ]],
         ["out", "192.168.56.99     4  <- not on the known list\n192.168.56.10     2\n192.168.56.21     1"],
         ["table", ["Kind", "Looks like", "Use it for"], [["list", "[1, 2, 2]", "things in order, repeats allowed"], ["dict", "{\"user\": \"usera\"}", "looking up a value by its key"], ["set", "{\"a\", \"b\"}", "membership and removing repeats"], ["tuple", "(\"usera\", 3)", "a fixed group of values"]]],
         ["q", "Why is a set better than a list for known_good when the list has 10,000 addresses?"],
     ]},
    {"id": "py-regex", "part": "B. Working with data", "title": "Strings and regular expressions",
     "goal": "Read a made-up web server log and flag requests that look like attacks. Recognise them; never use them.",
     "body": [
         ["p", "Make a file access.log in the labwatch folder with these made-up lines (each is one request to a lab web server):"],
         ["code", "File: access.log (made up)", [
             ["192.168.56.10 - - [14/Dec/2026:09:01:12] \"GET /index.html HTTP/1.1\" 200", "A normal page."],
             ["192.168.56.99 - - [14/Dec/2026:09:01:15] \"GET /../../etc/passwd HTTP/1.1\" 404", "Path traversal: trying to climb out of the web folder."],
             ["192.168.56.99 - - [14/Dec/2026:09:01:16] \"GET /search?q=<script>alert(1)</script> HTTP/1.1\" 200", "Cross-site scripting (XSS): trying to get the page to run their script."],
             ["192.168.56.99 - - [14/Dec/2026:09:01:17] \"GET /login?user=admin'%20OR%201=1-- HTTP/1.1\" 500", "SQL injection: trying to change the database query."],
             ["192.168.56.21 - - [14/Dec/2026:09:02:03] \"GET /about.html HTTP/1.1\" 200", "Normal."],
         ]],
         ["code", "File: logscan.py", [
             ["import re", "re is Python's regular expression module: patterns for finding text."],
             ["from urllib.parse import unquote", "unquote turns %20 back into a space, so encoded tricks can't hide."],
             ["LINE = re.compile(r'^(\\S+) .*?\"(\\w+) (\\S+)')", "A pattern for one log line: address, method and path. r'' means backslashes stay as typed."],
             ["SIGNS = {\"path traversal\": r\"\\.\\./\",", "Each sign is a name and a pattern. \\. means a real dot."],
             ["         \"script in the address (XSS)\": r\"<script\",", ""],
             ["         \"SQL injection\": r\"'\\s*or\\s+1=1|union\\s+select\"}", "\\s* means 'any spaces'; | means 'or'."],
             ["with open(\"access.log\", encoding=\"utf-8\") as f:", "Open the file; 'with' closes it again however the block ends."],
             ["    for line in f:", "Read it one line at a time, so even a huge log uses little memory."],
             ["        m = LINE.match(line)", ""],
             ["        if not m:", ""],
             ["            continue", "Skip lines that don't fit the pattern instead of crashing."],
             ["        addr, method, path = m.groups()", ""],
             ["        path = unquote(path).lower()", ""],
             ["        for name, pattern in SIGNS.items():", ""],
             ["            if re.search(pattern, path):", "search() looks anywhere in the text."],
             ["                print(f\"{addr}: {name}: {path}\")", ""],
         ]],
         ["out", "192.168.56.99: path traversal: /../../etc/passwd\n192.168.56.99: script in the address (XSS): /search?q=<script>alert(1)</script>\n192.168.56.99: SQL injection: /login?user=admin' or 1=1--"],
         ["table", ["Sign", "The defence (on the server)"], [["../ in a path", "resolve the real path and check it stays inside the web folder"], ["<script", "escape everything you put into a page (step 11)"], ["' OR 1=1", "parameterised queries: never build SQL by joining text"]]],
         ["warn", "These patterns catch only the clumsy attempts. Real attackers vary their spelling. Use them to learn what to look for, and use the server's own protections as the real defence."],
         ["q", "Why does the script lower-case and unquote the path before searching it?"],
     ]},
    # ------------------------------------------------------------------ part C
    {"id": "py-funcs", "part": "C. Files and functions", "title": "Functions and modules",
     "goal": "Split LabWatch into small functions you can test and reuse.",
     "body": [
         ["code", "File: labwatch.py", [
             ["\"\"\"LabWatch: small checks for my own lab.\"\"\"", "A docstring: what this file is for."],
             ["import re", ""],
             ["", ""],
             ["def is_lab_address(addr):", "A function with one input (a parameter)."],
             ["    \"\"\"True if addr is in my lab range 192.168.56.0/24.\"\"\"", ""],
             ["    return addr.startswith(\"192.168.56.\")", "return hands a value back to whoever called it."],
             ["", ""],
             ["def main():", "Keep the 'do the work' part in main()."],
             ["    for a in [\"192.168.56.10\", \"203.0.113.5\"]:", "203.0.113.x is a range kept for examples in documents."],
             ["        print(a, is_lab_address(a))", ""],
             ["", ""],
             ["if __name__ == \"__main__\":", "Run main() only when this file is started directly, not when another file imports it."],
             ["    main()", ""],
         ]],
         ["tip", "Small functions with one job are easy to test. In a later step, try python -m pytest with a test that checks is_lab_address(\"203.0.113.5\") is False."],
         ["q", "What is the difference between print() inside a function and return?"],
     ]},
    {"id": "py-files", "part": "C. Files and functions", "title": "Read files safely",
     "goal": "Open files without crashing on missing files, wrong permissions or strange text, and never let input choose a path outside your folder.",
     "body": [
         ["code", "File: safe_read.py", [
             ["from pathlib import Path", "pathlib treats paths as objects, which is safer than joining text."],
             ["BASE = Path.home() / \"labwatch\"", "The only folder this tool may read."],
             ["", ""],
             ["def read_inside(name):", ""],
             ["    target = (BASE / name).resolve()", "resolve() works out the real path, following .. and links."],
             ["    if not target.is_relative_to(BASE.resolve()):", "Is it still inside BASE? If not, refuse."],
             ["        raise ValueError(f\"{name} is outside the lab folder\")", "This is the path-traversal defence from step 5."],
             ["    try:", ""],
             ["        return target.read_text(encoding=\"utf-8\", errors=\"replace\")", "errors='replace' swaps unreadable bytes for a marker instead of crashing."],
             ["    except FileNotFoundError:", ""],
             ["        return \"\"", "Missing file: treat it as empty and carry on."],
             ["    except PermissionError:", ""],
             ["        print(f\"No permission to read {target}\")", ""],
             ["        return \"\"", ""],
             ["", ""],
             ["print(len(read_inside(\"access.log\")), \"characters\")", ""],
             ["print(read_inside(\"../../Windows/win.ini\"))", "Try it: this should raise the ValueError, not open the file."],
         ]],
         ["q", "Why check the path after resolve() rather than just looking for '..' in the name?"],
     ]},
    {"id": "py-hash", "part": "C. Files and functions", "title": "Hashes and file integrity",
     "goal": "Record a SHA-256 fingerprint of every file in a folder, then find out what changed.",
     "body": [
         ["p", "A hash is a short fingerprint of a file. Change one letter and the hash changes completely. Security tools save hashes when all is well (a baseline) and compare later: that is how you notice a file that was changed when nobody meant to change it."],
         ["code", "File: integrity.py", [
             ["import hashlib, json, sys", ""],
             ["from pathlib import Path", ""],
             ["", ""],
             ["def sha256(path):", ""],
             ["    h = hashlib.sha256()", ""],
             ["    with open(path, \"rb\") as f:", "rb: read bytes, not text. Hashes work on the exact bytes."],
             ["        for block in iter(lambda: f.read(65536), b\"\"):", "Read 64 KB at a time so big files don't fill memory."],
             ["            h.update(block)", ""],
             ["    return h.hexdigest()", "The fingerprint as 64 hexadecimal characters."],
             ["", ""],
             ["def scan(folder):", ""],
             ["    return {str(p.relative_to(folder)): sha256(p) for p in Path(folder).rglob(\"*\") if p.is_file()}", "A dict comprehension: every file below folder, mapped to its hash."],
             ["", ""],
             ["folder = Path(sys.argv[1])", "The folder to check, given on the command line."],
             ["base_file = Path(\"baseline.json\")", ""],
             ["now = scan(folder)", ""],
             ["if not base_file.exists():", ""],
             ["    base_file.write_text(json.dumps(now, indent=1))", "First run: save the baseline."],
             ["    print(f\"Baseline saved: {len(now)} files.\")", ""],
             ["else:", ""],
             ["    old = json.loads(base_file.read_text())", ""],
             ["    for name in sorted(old.keys() | now.keys()):", "| joins two sets of names: everything in either."],
             ["        if name not in now: print(\"missing:\", name)", ""],
             ["        elif name not in old: print(\"new:    \", name)", ""],
             ["        elif old[name] != now[name]: print(\"changed:\", name)", ""],
         ]],
         ["code", PS, [
             ["mkdir watched; Set-Content watched\\notes.txt \"hello\"", "A small test folder with one file."],
             ["python integrity.py watched", "First run: saves baseline.json."],
             ["Add-Content watched\\notes.txt \"!\"", "Change the file."],
             ["python integrity.py watched", "Second run: reports the change."],
         ]],
         ["out", "changed: notes.txt"],
         ["tip", "Download pages often list a file's SHA-256. In PowerShell, Get-FileHash file.iso shows yours: if they match, the download arrived unchanged."],
         ["q", "An attacker who can change your files could also change baseline.json. Where would you keep the baseline to stop that?"],
     ]},
    # ------------------------------------------------------------------ part D
    {"id": "py-classes", "part": "D. Objects and secrets", "title": "Classes",
     "goal": "Give LabWatch a Finding class and a list of rules: the same idea as a class diagram, in code.",
     "body": [
         ["code", "File: findings.py", [
             ["from dataclasses import dataclass", "dataclass writes the boring parts of a class (the constructor, printing) for you."],
             ["", ""],
             ["@dataclass", ""],
             ["class Finding:", "A class is a plan; each Finding made from it is an object."],
             ["    level: str", "Attributes: the data each finding holds."],
             ["    title: str", ""],
             ["    detail: str = \"\"", "A default value: detail can be left out."],
             ["", ""],
             ["    def is_serious(self):", "A method: something a Finding can do. self is the object itself."],
             ["        return self.level == \"Needs a look\"", ""],
             ["", ""],
             ["if __name__ == \"__main__\":", "The guard from step 6: this demo runs only when you start findings.py itself, not when report.py imports Finding."],
             ["    f = Finding(\"Needs a look\", \"Path traversal from 192.168.56.99\")", "Make an object from the class."],
             ["    print(f, f.is_serious())", ""],
         ]],
         ["out", "Finding(level='Needs a look', title='Path traversal from 192.168.56.99', detail='') True"],
         ["tip", "Open the Index, go to C › Diagrams and open the Class diagram guide: draw Finding with its three attributes and one method, then the object f in an object diagram."],
         ["q", "Which attributes would a Rule class need so logscan.py could loop over rules instead of the SIGNS dictionary?"],
     ]},
    {"id": "py-secrets", "part": "D. Objects and secrets", "title": "Secrets done right",
     "goal": "Make unguessable tokens, ask for a password without showing it, and store only a salted hash.",
     "body": [
         ["code", "File: secrets_demo.py", [
             ["import getpass, hashlib, hmac, secrets", ""],
             ["", ""],
             ["token = secrets.token_urlsafe(32)", "secrets uses the operating system's secure randomness. The random module is predictable: fine for games, never for passwords or tokens."],
             ["print(\"A new token:\", token)", ""],
             ["", ""],
             ["pw = getpass.getpass(\"Choose a password: \")", "getpass doesn't show what you type and doesn't echo it to the screen."],
             ["salt = secrets.token_bytes(16)", "A salt: random bytes that make two equal passwords hash differently."],
             ["stored = hashlib.pbkdf2_hmac(\"sha256\", pw.encode(), salt, 600_000)", "PBKDF2 runs the hash 600,000 times, so guessing is slow. Store salt and stored, never pw."],
             ["", ""],
             ["again = getpass.getpass(\"Type it again: \")", ""],
             ["check = hashlib.pbkdf2_hmac(\"sha256\", again.encode(), salt, 600_000)", ""],
             ["print(\"Match\" if hmac.compare_digest(stored, check) else \"No match\")", "compare_digest takes the same time whether the first byte or the last differs, so timing gives nothing away."],
         ]],
         ["warn", "Never print, log or save a password, even while testing. Logs get copied, backed up and shared."],
         ["q", "Why is a plain SHA-256 of a password not good enough, even though SHA-256 is secure?"],
     ]},
    # ------------------------------------------------------------------ part E
    {"id": "py-report", "part": "E. Reports and your lab", "title": "A CSV and an HTML report",
     "goal": "Write findings to a CSV that is safe to open in a spreadsheet, and to an HTML page that can't be tricked into running code.",
     "body": [
         ["code", "File: report.py", [
             ["import csv, html", ""],
             ["from findings import Finding", "Reuse the class from step 9 (import works because both files are in the same folder)."],
             ["", ""],
             ["found = [Finding(\"Needs a look\", \"Path traversal from 192.168.56.99\", \"/../../etc/passwd\"),", "Made-up findings."],
             ["         Finding(\"Worth knowing\", \"=HYPERLINK(\\\"http://example.org\\\")\", \"a trick title\")]", "A title that starts with = would run as a formula in a spreadsheet."],
             ["", ""],
             ["def cell(text):", ""],
             ["    return \"'\" + text if text[:1] in \"=+-@\" else text", "Formula-injection guard: a leading ' makes the spreadsheet show it as text."],
             ["", ""],
             ["with open(\"report.csv\", \"w\", newline=\"\", encoding=\"utf-8-sig\") as f:", "utf-8-sig lets Excel read accents correctly. newline='' avoids blank rows on Windows."],
             ["    w = csv.writer(f)", "csv handles commas and quotes inside values for you."],
             ["    w.writerow([\"level\", \"title\", \"detail\"])", ""],
             ["    for x in found:", ""],
             ["        w.writerow([cell(x.level), cell(x.title), cell(x.detail)])", ""],
             ["", ""],
             ["rows = \"\".join(f\"<tr><td>{html.escape(x.level)}</td><td>{html.escape(x.title)}</td><td>{html.escape(x.detail)}</td></tr>\" for x in found)", "html.escape turns < > & \" into safe codes, so text from a log can never become a script on the page (stored XSS)."],
             ["page = f\"<!doctype html><html lang='en'><meta charset='utf-8'><title>LabWatch report</title><h1>LabWatch report</h1><table><tr><th>Level</th><th>Title</th><th>Detail</th></tr>{rows}</table></html>\"", "A plain page. The HTML and CSS tutorial makes it look good."],
             ["open(\"report.html\", \"w\", encoding=\"utf-8\").write(page)", ""],
             ["print(\"Wrote report.csv and report.html\")", ""],
         ]],
         ["q", "Remove html.escape from one cell and put <b>bold</b> in a title. What happens, and why is that dangerous with real log data?"],
     ]},
    {"id": "py-lab", "part": "E. Reports and your lab", "title": "Your own lab only",
     "goal": "Check politely whether a service answers on a machine in your own lab, and learn where the line is.",
     "body": [
         ["warn", "Only check machines you own, in your own lab (here 192.168.56.x, host-only). Checking other people's computers or networks without written permission is against the law in the UK (Computer Misuse Act 1990) and in most countries."],
         ["code", "File: answers.py", [
             ["import socket", "socket is Python's low-level network module."],
             ["from labwatch import is_lab_address", "Reuse the function from step 6."],
             ["", ""],
             ["def answers(host, port, wait=1.0):", ""],
             ["    if not is_lab_address(host):", "The guard comes first: refuse anything outside the lab range."],
             ["        raise ValueError(\"Only my own lab (192.168.56.x)\")", ""],
             ["    try:", ""],
             ["        with socket.create_connection((host, port), timeout=wait):", "Try to connect; give up after wait seconds."],
             ["            return True", "It answered."],
             ["    except OSError:", "Refused, no route or timed out."],
             ["        return False", ""],
             ["", ""],
             ["for port in (22, 80, 443):", "Three ports, one at a time, slowly: polite, and easy to read in the lab machine's logs."],
             ["    print(port, \"answers\" if answers(\"192.168.56.20\", port) else \"no answer\")", "192.168.56.20 stands for a VM in your own lab."],
         ]],
         ["tip", "On the lab VM, look at its own log (for example sudo journalctl -u ssh on Ubuntu): your check shows up there. Seeing your own footprints is how you learn what probing looks like from the defender's side."],
         ["q", "Why does the address check sit inside answers() rather than only in the for loop?"],
     ]},
    {"id": "py-all", "part": "E. Reports and your lab", "title": "Put it together",
     "goal": "Run LabWatch end to end on your own folder and log, then try an extension.",
     "body": [
         ["code", PS, [
             ["python integrity.py watched", "Files: changed, new, missing."],
             ["python logscan.py", "The log: suspicious requests."],
             ["python report.py", "The report: report.csv and report.html."],
             ["pip freeze > requirements.txt", "Record exactly which package versions this project uses (none yet, which is good)."],
         ]],
         ["table", ["Try next", "You will practise"], [["Make logscan.py create Finding objects and pass them to report.py", "classes and modules"], ["Add a --since date option with argparse", "command-line options"], ["Count requests per address per minute and flag bursts", "dictionaries and time"], ["Write a pytest test for is_lab_address and read_inside", "testing"]]],
         ["tip", "Next: the HTML and CSS tutorial styles report.html, and the SCADA tutorial reuses the hashing and the logger."],
     ]},
    # ------------------------------------------------------------------ reference
    {"id": "py-ref", "part": "Quick reference", "title": "Commands and errors",
     "goal": "The commands and error messages you will meet most.",
     "body": [
         ["table", ["Command (PowerShell)", "Does"], [["py -m venv .venv", "make a virtual environment"], [".venv\\Scripts\\Activate.ps1", "switch it on (deactivate switches it off)"], ["python file.py", "run a file"], ["python -m pip install name", "install a package into the active environment"], ["pip freeze > requirements.txt", "record versions"], ["python -m pip install pip-audit; pip-audit", "check installed versions for known flaws"]]],
         ["table", ["Error", "Usually means"], [["IndentationError", "the spaces at the start of a line don't match"], ["NameError: name 'x' is not defined", "a typo, or used before it was set"], ["ValueError: invalid literal for int()", "turning text that isn't a number into an int"], ["FileNotFoundError", "wrong file name or folder: check with dir"], ["ModuleNotFoundError", "package not installed in this .venv, or the .venv is not active"]]],
     ]},
]


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    page = root / "deezai" / "web" / "tutorials.html"
    data = json.dumps(STEPS, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")   # no <script or <!-- can end the block early
    block = f'<!-- PY-TUTORIAL (made by tools/py_tutorial.py: edit the steps there) -->\n<script type="application/json" id="pyData">{data}</script>\n<!-- /PY-TUTORIAL -->'
    html = page.read_text(encoding="utf-8")
    new, n = re.subn(r"<!-- PY-TUTORIAL .*?<!-- /PY-TUTORIAL -->", lambda m: block, html, flags=re.S)
    if n != 1:
        raise SystemExit("PY-TUTORIAL markers not found in tutorials.html")
    page.write_text(new, encoding="utf-8")
    print(f"{len(STEPS)} steps written to {page.relative_to(root)}")


if __name__ == "__main__":
    main()
