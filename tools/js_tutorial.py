# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The JavaScript security tutorial on the Code editors page (/code, section #javascript), issue #73.

Edit the steps here, then run:  python tools/js_tutorial.py
It writes the steps as JSON into deezai/web/tutorials.html, between the JS-TUTORIAL markers.

Windows + VS Code + Node.js (LTS). The project is a password and link checker that runs in the terminal. It uses only what
comes with Node (no npm packages). Topic order follows the owner's course (used as a topic map only); every line here is
written fresh. All data is made up. DeezAI never runs this code.
"""
import json
import pathlib
import re

PS = "Type in the VS Code terminal (PowerShell)"
INPUT = """import * as readline from 'node:readline/promises';
import { stdin as input, stdout as output } from 'node:process';
"""


def C(code, notes=None):
    """Code rows: each line with its meaning. notes maps a piece of a line to the meaning shown beside the first line containing it."""
    notes = dict(notes or {})
    rows = []
    for line in code.strip("\n").splitlines():
        hit = next((k for k in notes if k in line), None)
        rows.append([line, notes.pop(hit) if hit else ""])
    assert not notes, f"notes not used: {list(notes)}"
    return rows


HELLO = """// main.mjs - your first program
console.log('Hello from Node.js');
console.log(`Node version: ${process.version}`);"""

USERNAME = """// main.mjs - ask for a username and check it before using it
""" + INPUT + """
const rl = readline.createInterface({ input, output });
const name = (await rl.question('Username: ')).trim();
rl.close();

const allowed = /^[a-z0-9._-]{3,20}$/i;
if (allowed.test(name)) {
  console.log(`Hello, ${name}. That username looks fine.`);
} else {
  console.log('Usernames are 3 to 20 letters, digits, dots, dashes or underscores.');
}
console.log(`It is ${name.length} characters long.`);"""

RULES = """// main.mjs - check a practice password against five rules (never type a real one)
""" + INPUT + """
const rl = readline.createInterface({ input, output });
const pw = await rl.question('Practice password: ');
rl.close();

let passed = 0;
if (pw.length >= 12) passed++; else console.log('- use at least 12 characters');
if (/[0-9]/.test(pw)) passed++; else console.log('- add a digit');
if (/[A-Z]/.test(pw)) passed++; else console.log('- add a capital letter');
if (/[a-z]/.test(pw)) passed++; else console.log('- add a small letter');
if (/[^A-Za-z0-9]/.test(pw)) passed++; else console.log('- add a symbol');

let risk;
if (passed === 5) risk = 'low';
else if (passed >= 3) risk = 'medium';
else risk = 'high';

switch (risk) {
  case 'low':
    console.log('Risk: low. Long and varied.');
    break;
  case 'medium':
    console.log('Risk: medium. Close: fix the points above.');
    break;
  default:
    console.log('Risk: high. Easy to guess.');
}"""

LOOPS = """// main.mjs - count each kind of character, slow down guessing, allow three tries
""" + INPUT + """
const PRACTICE = 'Blue-Kettle-Rain-42';   // made up, for this demo only
const counts = { letters: 0, digits: 0, symbols: 0 };
for (const ch of PRACTICE) {
  if (/[a-z]/i.test(ch)) counts.letters++;
  else if (/[0-9]/.test(ch)) counts.digits++;
  else counts.symbols++;
}
console.log(counts);

const waits = [];
let wait = 1;
while (wait <= 32) {
  waits.push(wait);
  wait *= 2;
}
console.log(`Wait after each wrong try (seconds): ${waits.join(', ')}`);

const rl = readline.createInterface({ input, output });
let tries = 0;
let ok = false;
do {
  tries++;
  ok = (await rl.question(`Try ${tries} of 3: `)) === PRACTICE;
  if (!ok) console.log('Wrong.');
} while (!ok && tries < 3);
rl.close();
console.log(ok ? 'Signed in.' : 'Locked out after three tries: wait, or ask an admin.');"""

ARRAYS = """// main.mjs - spot common and reused passwords (all made up)
const common = ['123456', 'password', 'qwerty', '111111', 'letmein', 'admin', 'welcome', 'iloveyou'];
const accounts = [
  { site: 'mail', password: 'Blue-Kettle-Rain-42' },
  { site: 'shop', password: 'letmein' },
  { site: 'bank', password: 'Blue-Kettle-Rain-42' },
  { site: 'forum', password: 'Sunny-Fox-Table-7' },
];

for (const a of accounts) {
  if (common.includes(a.password.toLowerCase())) console.log(`${a.site}: a very common password`);
}

for (let i = 0; i < accounts.length; i++) {
  for (let j = i + 1; j < accounts.length; j++) {
    if (accounts[i].password === accounts[j].password) {
      console.log(`${accounts[i].site} and ${accounts[j].site} share a password`);
    }
  }
}"""

RANDOM = """// main.mjs - dice with Math.random; a passphrase and a token with crypto
import { randomInt, randomBytes } from 'node:crypto';

const dice = Math.floor(Math.random() * 6) + 1;
console.log(`Dice: ${dice}`);

const words = ['apple', 'river', 'kettle', 'cloud', 'tiger', 'pencil', 'garden', 'rocket',
               'violin', 'harbour', 'lemon', 'meadow', 'copper', 'falcon', 'velvet', 'island'];
const pick = () => words[randomInt(words.length)];
const phrase = [pick(), pick(), pick(), pick()].join('-');
console.log(`Passphrase: ${phrase}`);
console.log(`Possible passphrases: ${words.length ** 4}`);

console.log(`Reset token: ${randomBytes(16).toString('hex')}`);"""

GRID = """// main.mjs - who can reach which folder: a grid of users by folders (made up)
const folders = ['Public', 'Projects', 'Payroll', 'Backups'];
const users = ['usera', 'userb', 'admin', 'intern'];
const access = [
  ['R',  'RW', '-',  '-'],
  ['R',  'R',  'RW', '-'],
  ['RW', 'RW', 'RW', 'RW'],
  ['R',  'RW', 'RW', '-'],
];

console.log(''.padEnd(8) + folders.map(f => f.padEnd(10)).join(''));
for (let u = 0; u < users.length; u++) {
  console.log(users[u].padEnd(8) + access[u].map(a => a.padEnd(10)).join(''));
}

for (let u = 0; u < users.length; u++) {
  let writes = 0;
  for (let f = 0; f < folders.length; f++) {
    if (access[u][f] === 'RW') writes++;
  }
  if (writes >= 3) console.log(`${users[u]} can change ${writes} of ${folders.length} folders: check that's needed`);
}
console.log(`Payroll can be changed by: ${users.filter((_, u) => access[u][2] === 'RW').join(', ')}`);"""

CHECKS = """// checks.mjs - each check returns a list of findings: { severity, message }
export function checkPassword(pw) {
  const findings = [];
  if (pw.length < 12) findings.push({ severity: 'high', message: `only ${pw.length} characters: use 12 or more` });
  if (!/[^A-Za-z0-9]/.test(pw) && pw.length < 16) findings.push({ severity: 'medium', message: 'no symbol: add one, or make it longer' });
  return findings;
}

export function checkLink(text) {
  let url;
  try {
    url = new URL(text);
  } catch {
    return [{ severity: 'medium', message: 'not a valid link' }];
  }
  const findings = [];
  if (url.protocol === 'http:') findings.push({ severity: 'medium', message: 'http, not https: anyone on the network can read or change it' });
  if (/^\\d{1,3}(\\.\\d{1,3}){3}$/.test(url.hostname)) findings.push({ severity: 'high', message: `the host is a bare address (${url.hostname}), not a name` });
  if (url.hostname.split('.').some(p => p.startsWith('xn--'))) findings.push({ severity: 'high', message: `${url.hostname} uses letters from another alphabet: it may be a look-alike` });
  if (url.username) findings.push({ severity: 'high', message: `the part before @ (${url.username}) is not the site: the real host is ${url.hostname}` });
  return findings;
}"""

TRY_LINKS = """// main.mjs - try the link check on made-up links
import { checkLink } from './checks.mjs';

const links = [
  'https://example.org/account',
  'http://example.org/login',
  'https://192.168.56.20/reset',
  'https://exаmple.org/login',
  'https://example.org@192.168.56.99/',
  'example.org/no-scheme',
];
for (const link of links) {
  const found = checkLink(link);
  console.log(link);
  if (!found.length) console.log('  no problems found');
  for (const f of found) console.log(`  [${f.severity}] ${f.message}`);
}"""

FINAL = """// main.mjs - the finished checker: a practice password and every link in links.txt
""" + INPUT + """import { readFile, writeFile } from 'node:fs/promises';
import { checkPassword, checkLink } from './checks.mjs';

const rl = readline.createInterface({ input, output });
const pw = await rl.question('Practice password (not a real one): ');
rl.close();

const report = [`Checker report, ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC`];
const add = (what, findings) => {
  for (const f of findings) report.push(`[${f.severity}] ${what}: ${f.message}`);
};
add('password', checkPassword(pw));

let text = '';
try {
  text = await readFile('links.txt', 'utf8');
} catch (err) {
  console.log(err.code === 'ENOENT' ? 'No links.txt: only the password was checked.' : `Could not read links.txt (${err.code}).`);
}
const links = text.split(/\\r?\\n/).map(l => l.trim()).filter(l => l && !l.startsWith('#'));
for (const link of links) add(link, checkLink(link));

const high = report.filter(l => l.startsWith('[high]')).length;
report.push(`${links.length} links checked, ${high} high findings.`);
await writeFile('report.txt', report.join('\\n') + '\\n');
console.log(report.join('\\n'));"""

LINKS_TXT = """# made-up links to check, one per line
https://example.org/account
http://example.org/login
https://example.org@192.168.56.99/
https://exаmple.org/login"""

# what each program is fed when tested, and the files it needs beside it
PROGRAMS = {"hello": (HELLO, ""), "username": (USERNAME, "  usera  \n"), "rules": (RULES, "summer2026\n"),
            "loops": (LOOPS, "blue-kettle-rain-42\nBlue-Kettle-Rain-42\n"), "arrays": (ARRAYS, ""), "random": (RANDOM, ""),
            "grid": (GRID, ""), "links": (TRY_LINKS, ""), "final": (FINAL, "letmein\n")}
FILES = {"checks.mjs": CHECKS, "links.txt": LINKS_TXT}

STEPS = [
    # ------------------------------------------------------------------ A
    {"id": "js-ready", "part": "A. Basics", "title": "Get ready",
     "goal": "Install Node.js and VS Code, make a project and run your first program.",
     "body": [
         ["p", "JavaScript runs every web page, and with Node.js it runs on your computer too. In this tutorial you build a checker that runs in the terminal: it rates a practice password, spots common and reused passwords, makes strong passphrases, finds who has too much access, and flags risky links."],
         ["code", PS, [
             ["winget install OpenJS.NodeJS.LTS", "Node.js, long-term support version (Node 26 at the end of 2026). Close and reopen the terminal afterwards."],
             ["winget install --id Microsoft.VisualStudioCode -e", "VS Code, if you don't have it."],
             ["mkdir checker; cd checker", "a folder for the project; open it in VS Code (File > Open Folder)"],
             ["npm init -y", "make package.json, the project's description"],
             ["node main.mjs", "run main.mjs (make it first, below)"],
             ["git init", "keep every version (Git), so you can always go back"],
         ]],
         ["code", "File: main.mjs (new file)", C(HELLO, {".mjs": ".mjs: a JavaScript module, so import and await work at the top level", "console.log": "print a line in the terminal", "${process.version}": "`...${x}...` (backticks) puts a value into text"})],
         ["out", "Hello from Node.js\nNode version: v26.13.1"],
         ["tip", "This tutorial needs no npm packages: everything comes with Node. When you do add one: install only what you need, read its page on npmjs.com first (who publishes it, how many use it, when it last changed), keep package-lock.json in Git, use npm install --ignore-scripts when you can, and run npm audit now and then. Look-alike package names are a real trick (typosquatting)."],
         ["q", "Why is keeping package-lock.json in Git safer than not keeping it?"],
     ]},
    {"id": "js-input", "part": "A. Basics", "title": "Variables and input",
     "goal": "Ask for a username and check it before using it: never trust input.",
     "body": [
         ["code", "File: main.mjs (replace what's there)", C(USERNAME, {"import * as readline": "readline comes with Node: it reads what you type", "createInterface": "connect it to the keyboard (input) and the screen (output)", "await rl.question": "await: wait for the answer; .trim() removes spaces at each end", "rl.close();": "finished reading: let the program end", "const allowed = /^": "a pattern: 3 to 20 letters, digits, dots, dashes or underscores, and nothing else (^ start, $ end, i any case)", "allowed.test(name)": "true if the whole name fits the pattern", "${name.length}": ".length: how many characters"})],
         ["out", "Username:   usera  \nHello, usera. That username looks fine.\nIt is 5 characters long."],
         ["table", ["Keyword", "Means"], [["const", "a name that always points to the same value: use it by default"], ["let", "a name whose value will change"], ["var", "the old way: avoid it"]]],
         ["p", "Try <b>bob</b> or a name with a space: it's refused. Checking against a list of what's allowed (an allow-list) is safer than trying to list everything that's bad."],
         ["q", "What would Number('42') and Number('42abc') give, and why does that matter for input?"],
     ]},
    {"id": "js-if", "part": "A. Basics", "title": "Conditions",
     "goal": "Check a practice password against five rules, then grade its risk with switch.",
     "body": [
         ["warn", "Only ever type made-up practice passwords into programs you're learning with. The terminal shows what you type."],
         ["code", "File: main.mjs", C(RULES, {"let passed = 0;": "let: this number will change", "pw.length >= 12": "if ... else on one line: count a pass, or say what's missing", "/[0-9]/.test(pw)": "is there a digit anywhere?", "/[^A-Za-z0-9]/": "[^...] means anything not in the list: a symbol", "passed === 5": "=== means exactly equal (avoid ==, which converts types first)", "switch (risk)": "switch: pick one case by value", "break;": "stop here, don't fall into the next case", "default:": "anything else"})],
         ["out", "Practice password: summer2026\n- use at least 12 characters\n- add a capital letter\n- add a symbol\nRisk: high. Easy to guess."],
         ["tip", "Length matters most. The UK's National Cyber Security Centre suggests three random words: long and easy to remember. Step 6 makes one safely."],
         ["q", "Is 'Password1!' strong? It passes four rules, so what makes it weak?"],
     ]},
    {"id": "js-loops", "part": "A. Basics", "title": "Loops",
     "goal": "Count each kind of character, show how waits slow guessing down, and lock out after three tries.",
     "body": [
         ["code", "File: main.mjs", C(LOOPS, {"const PRACTICE": "made up for the demo: real programs never keep passwords in code", "for (const ch of PRACTICE)": "for ... of: once for each character", "counts.letters++": "++ adds one", "while (wait <= 32)": "while: repeat as long as this is true", "wait *= 2;": "double the wait each time (back-off)", "do {": "do ... while: runs at least once, then checks", "} while (!ok && tries < 3);": "! means not, && means and: keep going while wrong and under 3 tries"})],
         ["out", "{ letters: 14, digits: 2, symbols: 3 }\nWait after each wrong try (seconds): 1, 2, 4, 8, 16, 32\nTry 1 of 3: blue-kettle-rain-42\nWrong.\nTry 2 of 3: Blue-Kettle-Rain-42\nSigned in."],
         ["p", "Waits and lockouts are how real sign-ins stop someone guessing thousands of passwords. Lock out too easily, though, and an attacker can lock everyone out on purpose, so many systems slow down rather than lock."],
         ["q", "Type three wrong answers. Which line runs, and why is the do ... while right for this?"],
     ]},
    # ------------------------------------------------------------------ B
    {"id": "js-arrays", "part": "B. Data", "title": "Arrays and nested loops",
     "goal": "Spot very common passwords, and use a loop inside a loop to find reused ones.",
     "body": [
         ["code", "File: main.mjs", C(ARRAYS, {"const common = [": "an array: a list in order, counted from 0", "{ site: 'mail'": "an object: named values (more in step 8)", "common.includes(": "is it in the list?", "for (let i = 0; i < accounts.length; i++)": "the outer loop: each account in turn", "let j = i + 1": "the inner loop starts after i: no comparing with itself, no pair twice"})],
         ["out", "shop: a very common password\nmail and bank share a password"],
         ["p", "Reuse is the bigger risk: when one site leaks, attackers try the same email and password everywhere else (credential stuffing). A password manager makes a different one for every site."],
         ["q", "With 4 accounts the inner check runs 6 times. How many times with 10 accounts?"],
     ]},
    {"id": "js-random", "part": "B. Data", "title": "Random numbers",
     "goal": "See why Math.random is fine for dice but never for secrets, and make a passphrase with crypto.",
     "body": [
         ["code", "File: main.mjs", C(RANDOM, {"import { randomInt, randomBytes }": "crypto comes with Node: random numbers safe for secrets", "Math.random()": "Math.random: quick but predictable; fine for games, never for passwords, tokens or keys", "randomInt(words.length)": "a secure random whole number from 0 up to (not including) 16", "words.length ** 4": "** means to the power of: 16 × 16 × 16 × 16", "randomBytes(16)": "16 secure random bytes, shown as 32 hex characters: a one-time link or token"})],
         ["out", "Dice: 4\nPassphrase: copper-meadow-tiger-river\nPossible passphrases: 65536\nReset token: 3f9c0b7e5a21d84c6e19b0a7f2d4c853"],
         ["p", "Your output will differ every run: that's the point. 65,536 is far too few for a real passphrase; real word lists have 7,776 words, giving about 3.7 thousand million million four-word phrases."],
         ["q", "Why is a passphrase made with Math.random weaker even if it looks just as random?"],
     ]},
    {"id": "js-grid", "part": "B. Data", "title": "2D arrays",
     "goal": "Hold who-can-reach-what as a grid, print it, and find too much access.",
     "body": [
         ["code", "File: main.mjs", C(GRID, {"const access = [": "an array of arrays: one row per user, one column per folder", "padEnd(10)": "pad with spaces to 10 characters, so columns line up", "access[u][f]": "row u, column f", "users.filter((_, u)": "keep the users whose Payroll column (2) is RW"})],
         ["out", "        Public    Projects  Payroll   Backups\nusera   R         RW        -         -\nuserb   R         R         RW        -\nadmin   RW        RW        RW        RW\nintern  R         RW        RW        -\nadmin can change 4 of 4 folders: check that's needed\nPayroll can be changed by: userb, admin, intern"],
         ["p", "The intern can change Payroll. That's what this kind of check is for: give each account only the access its job needs (least privilege), and review it when people join, move or leave. The Bash tutorial's Part E does the same for a whole organisation."],
         ["q", "Add a check that lists every user who can change Backups. Who should normally be on that list?"],
     ]},
    # ------------------------------------------------------------------ C
    {"id": "js-functions", "part": "C. Functions and objects", "title": "Functions and objects",
     "goal": "Put the checks in functions that return findings as objects, and check links with new URL().",
     "body": [
         ["code", "File: checks.mjs (new file)", C(CHECKS, {"export function checkPassword": "a function other files can import; it returns a list of findings", "findings.push({ severity": "an object with two named values", "new URL(text)": "let Node take the link apart properly: never split it by hand", "catch {": "a bad link throws an error: catch it and report it", "url.protocol === 'http:'": "http, not https", "\\d{1,3}(\\.\\d{1,3}){3}": "four numbers with dots: an address instead of a name", "startsWith('xn--')": "xn-- is how a name with other alphabets' letters is written underneath (punycode)", "url.username": "anything before @ in a link is a user name, not the site"})],
         ["code", "File: main.mjs", C(TRY_LINKS, {"import { checkLink }": "use the function from checks.mjs", "exаmple": "this 'а' is Cyrillic, not the English 'a': it looks the same", "for (const f of found)": "print each finding"})],
         ["out", "https://example.org/account\n  no problems found\nhttp://example.org/login\n  [medium] http, not https: anyone on the network can read or change it\nhttps://192.168.56.20/reset\n  [high] the host is a bare address (192.168.56.20), not a name\nhttps://exаmple.org/login\n  [high] xn--exmple-4nf.org uses letters from another alphabet: it may be a look-alike\nhttps://example.org@192.168.56.99/\n  [high] the host is a bare address (192.168.56.99), not a name\n  [high] the part before @ (example.org) is not the site: the real host is 192.168.56.99\nexample.org/no-scheme\n  [medium] not a valid link"],
         ["p", "These are the tricks phishing emails use: a link that looks like a real site but isn't. This checker only reads the text of a link; it never opens it. Recognise, then defend: hover before you click, and type addresses you know yourself."],
         ["q", "Why is new URL() safer than checking whether a link 'contains example.org'?"],
     ]},
    {"id": "js-all", "part": "C. Functions and objects", "title": "Put it together",
     "goal": "Check a practice password and every link in a file, and write a report.",
     "body": [
         ["code", "File: links.txt (new file, made up)", [[ln, ""] for ln in LINKS_TXT.splitlines()]],
         ["code", "File: main.mjs (the finished program)", C(FINAL, {"import { readFile, writeFile }": "read and write files; the /promises version works with await", "toISOString()": "the time in UTC, cut to minutes", "const add = (what, findings)": "an arrow function: a short way to write a function", "add('password'": "only the findings go in the report, never the password itself", "try {": "the file might not be there...", "err.code === 'ENOENT'": "ENOENT: no such file", "split(/\\r?\\n/)": "split into lines (Windows or not), trim each, skip empty lines and # comments", "await writeFile('report.txt'": "save the report"})],
         ["code", PS, [["node main.mjs", "type a made-up password when asked"]]],
         ["out", "Practice password (not a real one): letmein\nChecker report, 2026-12-14 11:37 UTC\n[high] password: only 7 characters: use 12 or more\n[medium] password: no symbol: add one, or make it longer\n[medium] http://example.org/login: http, not https: anyone on the network can read or change it\n[high] https://example.org@192.168.56.99/: the host is a bare address (192.168.56.99), not a name\n[high] https://example.org@192.168.56.99/: the part before @ (example.org) is not the site: the real host is 192.168.56.99\n[high] https://exаmple.org/login: xn--exmple-4nf.org uses letters from another alphabet: it may be a look-alike\n4 links checked, 4 high findings."],
         ["table", ["Try next", "You will practise"], [["Add the common-password and reuse checks from step 5 to checks.mjs", "functions"], ["Read the file name from the command line (process.argv)", "input, safely"], ["Write the report as an HTML page, escaping every value", "output encoding (see the HTML and CSS tutorial)"], ["Test your checks with node --test", "testing"], ["Hide the password as it's typed", "reading the keyboard key by key"]]],
     ]},
    # ------------------------------------------------------------------ reference
    {"id": "js-ref", "part": "Quick reference", "title": "Commands and errors",
     "goal": "The commands and errors you'll meet most.",
     "body": [
         ["table", ["Command", "Does"], [["node main.mjs", "run a program"], ["node --watch main.mjs", "run it again every time you save"], ["npm init -y", "make package.json"], ["npm install name --ignore-scripts", "add a package without running its install scripts"], ["npm ci", "install exactly what package-lock.json says"], ["npm audit", "check packages for known flaws"], ["node --test", "run test files"]]],
         ["table", ["Error", "Usually means"], [["ReferenceError: x is not defined", "a typo, or it was never declared with const or let"], ["TypeError: Cannot read properties of undefined", "something you expected isn't there: check it first"], ["TypeError: x is not a function", "a misspelt name, or a value that isn't a function"], ["SyntaxError: Cannot use import statement outside a module", "name the file .mjs (or add \"type\": \"module\" to package.json)"], ["TypeError: Invalid URL (ERR_INVALID_URL)", "new URL() was given something that isn't a full link: catch it"], ["Error: ENOENT: no such file or directory", "the file isn't where the program looked: check the folder you're in"]]],
     ]},
]


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    page = root / "deezai" / "web" / "tutorials.html"
    data = json.dumps(STEPS, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")   # no <script or <!-- can end the block early
    block = f'<!-- JS-TUTORIAL (made by tools/js_tutorial.py: edit the steps there) -->\n<script type="application/json" id="jsData">{data}</script>\n<!-- /JS-TUTORIAL -->'
    html = page.read_text(encoding="utf-8")
    new, n = re.subn(r"<!-- JS-TUTORIAL .*?<!-- /JS-TUTORIAL -->", lambda m: block, html, flags=re.S)
    if n != 1:
        raise SystemExit("JS-TUTORIAL markers not found in tutorials.html")
    page.write_text(new, encoding="utf-8")
    print(f"{len(STEPS)} steps written to {page.relative_to(root)}")


if __name__ == "__main__":
    main()
