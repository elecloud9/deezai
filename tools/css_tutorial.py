# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The HTML and CSS security tutorial on the Code editors page (/code, section #htmlcss), issue #73.

Edit the steps here, then run:  python tools/css_tutorial.py
It writes the steps as JSON into deezai/web/tutorials.html, between the CSS-TUTORIAL markers.
Same body items as tools/bash_tutorial.py: p, code (one row per line with its meaning), out, tip, warn, q, table.

Windows + VS Code + a browser. The project: style the security report that LabWatch (the Python tutorial) writes, so it is
clear, accessible, printable and safe. Nothing goes online: the page opens from the learner's own folder. Made-up data only.
Clickjacking and CSS injection are taught as recognise and defend, with no attack pages.
"""
import json
import pathlib
import re

PS = "Type in the VS Code terminal (PowerShell)"

STEPS = [
    # ------------------------------------------------------------------ part A
    {"id": "css-ready", "part": "A. HTML first", "title": "Get ready",
     "goal": "Set up VS Code to edit and preview a page, and meet the browser's developer tools.",
     "body": [
         ["p", "HTML says what is on a page: headings, tables, links. CSS says how it looks: colours, spacing, layout. In this tutorial you turn LabWatch's plain report into one that is easy to read on a laptop, a phone and on paper, for everyone, and that can't be tricked by the text inside it. CSS needs a page to style, so you start with enough HTML."],
         ["code", PS, [
             ["winget install --id Microsoft.VisualStudioCode -e", "VS Code, if you don't have it yet."],
             ["mkdir $HOME\\labwatch\\site; cd $HOME\\labwatch\\site", "A folder for the report page. Open it in VS Code with File > Open Folder."],
             ["code report.html style.css", "Make and open the two files you will build: the page and its style sheet."],
         ]],
         ["tip", "Add the Live Preview extension (by Microsoft) in VS Code: right-click report.html > Show Preview, and the page updates as you type. Or just double-click the file to open it in your browser."],
         ["table", ["In the browser, press", "To"], [["F12", "open the developer tools"], ["Ctrl + Shift + C", "pick an element on the page and see its HTML and CSS"], ["Ctrl + Shift + M", "pretend to be a phone (device toolbar)"]]],
         ["q", "In the developer tools, which panel shows the CSS rules that apply to the element you picked?"],
     ]},
    {"id": "css-skeleton", "part": "A. HTML first", "title": "A page's skeleton",
     "goal": "Write the report as proper HTML: a title, headings in order, a summary and a table of made-up findings.",
     "body": [
         ["code", "File: report.html", [
             ["<!doctype html>", "Tells the browser this is modern HTML."],
             ["<html lang=\"en-GB\">", "The page's language: screen readers then pronounce it properly."],
             ["<head>", "Information about the page, not shown in it."],
             ["  <meta charset=\"utf-8\">", "The text encoding, so accents and symbols show correctly."],
             ["  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">", "On a phone, use the phone's real width instead of pretending to be a desktop."],
             ["  <title>LabWatch report</title>", "The text on the browser tab."],
             ["  <link rel=\"stylesheet\" href=\"style.css\">", "Use the CSS in style.css (next to this file)."],
             ["</head>", ""],
             ["<body>", "Everything you see goes in the body."],
             ["  <header class=\"top\">", "The page's header: a landmark screen-reader users can jump to."],
             ["    <h1>LabWatch report</h1>", "One h1 per page: its main heading."],
             ["    <p class=\"when\">my-laptop · 14 December 2026</p>", "Made-up computer name and date."],
             ["  </header>", ""],
             ["  <main>", "The main content: another landmark."],
             ["    <section class=\"counts\" aria-label=\"Summary\">", "A group of counters, labelled for screen readers."],
             ["      <p class=\"count high\"><b>1</b> Needs a look</p>", "Classes (high, mid, low) let CSS style each kind."],
             ["      <p class=\"count mid\"><b>2</b> Worth knowing</p>", ""],
             ["      <p class=\"count low\"><b>5</b> For info</p>", ""],
             ["    </section>", ""],
             ["    <h2>Findings</h2>", "Headings go in order: h1, then h2, never skipping to h4."],
             ["    <div class=\"scroll\">", "A wrapper so a wide table can scroll sideways on a phone."],
             ["      <table>", ""],
             ["        <caption>Today's findings, most serious first</caption>", "A caption says what the table is."],
             ["        <thead><tr><th scope=\"col\">Level</th><th scope=\"col\">What</th><th scope=\"col\">Where</th></tr></thead>", "scope=\"col\" tells screen readers these are column headings."],
             ["        <tbody>", ""],
             ["          <tr><td><span class=\"lvl high\">Needs a look</span></td><td>Path traversal attempt</td><td>192.168.56.99</td></tr>", "One finding per row. Made-up lab addresses."],
             ["          <tr><td><span class=\"lvl mid\">Worth knowing</span></td><td>notes.txt changed</td><td>watched folder</td></tr>", ""],
             ["          <tr><td><span class=\"lvl low\">For info</span></td><td>Baseline saved: 12 files</td><td>watched folder</td></tr>", ""],
             ["        </tbody>", ""],
             ["      </table>", ""],
             ["    </div>", ""],
             ["  </main>", ""],
             ["</body>", ""],
             ["</html>", ""],
         ]],
         ["tip", "LabWatch's report.py writes a page like this. Change its page = line so it includes the <head> above, with the link to style.css, and every report it makes gets your styling."],
         ["q", "Why is the level written as words (Needs a look) and not only shown as a colour?"],
     ]},
    {"id": "css-links", "part": "A. HTML first", "title": "Links and forms, carefully",
     "goal": "Add a link that opens safely in a new tab and a search box with a proper label, and learn to spot a fake sign-in page.",
     "body": [
         ["code", "Add to report.html, after the table", [
             ["<p>Read more: <a href=\"https://example.org/advice\" target=\"_blank\" rel=\"noopener noreferrer\">security advice (example.org)</a></p>", "target=\"_blank\" opens a new tab; rel=\"noopener noreferrer\" stops that tab reaching back to change your page, and doesn't tell it where you came from."],
             ["<form class=\"find\" role=\"search\" action=\"#\">", "A form. action=\"#\" keeps it on this page: nothing is sent anywhere."],
             ["  <label for=\"q\">Find in this report</label>", "Every input needs a label. for=\"q\" joins it to the input with id=\"q\"."],
             ["  <input id=\"q\" type=\"search\" autocomplete=\"off\">", ""],
             ["</form>", ""],
         ]],
         ["table", ["Clue on a sign-in page", "What it can mean"], [["The address isn't the real site's (examp1e.org, example.org.login-check.net)", "a look-alike page"], ["It asks for a password after you clicked a link in a message", "phishing: go to the site yourself instead"], ["The padlock is there", "only that the connection is encrypted, not that the site is honest"], ["The page looks perfect", "copying a page's look takes seconds, so looks prove nothing"]]],
         ["warn", "Never build a page that asks for passwords, even as practice, unless it is your own app on your own computer. Copying a real site's sign-in page is how phishing kits work."],
         ["q", "Why is rel=\"noopener\" needed on links that open a new tab?"],
     ]},
    # ------------------------------------------------------------------ part B
    {"id": "css-selectors", "part": "B. CSS basics", "title": "Selectors and the cascade",
     "goal": "Write your first rules and see how the browser decides which rule wins.",
     "body": [
         ["code", "File: style.css (start)", [
             ["/* style.css - the look of the LabWatch report */", "A CSS comment."],
             ["body {", "A selector (body) and a block of declarations in { }."],
             ["  font-family: system-ui, \"Segoe UI\", sans-serif;", "Use the computer's own font: no download, and nothing sent to a font website."],
             ["  line-height: 1.5;", "Space between lines: 1.5 times the text size, easier to read."],
             ["  margin: 0;", ""],
             ["}", ""],
             ["h1, h2 { line-height: 1.2; }", "One rule for two selectors, separated by a comma."],
             [".count { font-weight: 600; }", "A class selector: every element with class=\"count\"."],
             ["th[scope=\"col\"] { text-align: left; }", "An attribute selector: th elements whose scope is col."],
             ["table td { padding: 8px 10px; }", "A descendant selector: td elements anywhere inside a table."],
         ]],
         ["table", ["Selector", "Specificity (who wins)"], [["td", "low: element"], [".lvl", "medium: class or attribute"], ["#q", "high: id"], ["style=\"...\" on the element", "higher still (and blocked by a strict CSP, step 9)"]]],
         ["tip", "When two rules clash, the more specific one wins; if they are equal, the later one wins. Reaching for !important to win is a sign the selectors need tidying."],
         ["q", "Which wins for a <span class=\"lvl high\">: .lvl { color: black } or .lvl.high { color: red }? Why?"],
     ]},
    {"id": "css-box", "part": "B. CSS basics", "title": "The box model and spacing",
     "goal": "Understand margin, border and padding, and make sizes behave.",
     "body": [
         ["code", "Add to style.css", [
             ["*, *::before, *::after { box-sizing: border-box; }", "Make width include padding and border. Without this, adding padding makes boxes wider than you asked."],
             ["main, .top { max-width: 1000px; margin: 0 auto; padding: 16px; }", "Limit the line length and centre the page: margin: 0 auto means no top or bottom margin, equal left and right."],
             [".count {", ""],
             ["  margin: 0;", "Outside the border: space from neighbours."],
             ["  padding: 12px 14px;", "Inside the border: space around the text (top and bottom, left and right)."],
             ["  border: 1px solid #c9d3d3;", "The line around the box."],
             ["  border-top: 4px solid var(--lvl, #16606b);", "A thicker top edge in the level's colour (variables come in step 7)."],
             ["  border-radius: 10px;", "Rounded corners."],
             ["}", ""],
             [".count b { display: block; font-size: 28px; }", "The number on its own line, big."],
         ]],
         ["tip", "In the developer tools, pick a counter: the Computed tab draws its box model with each size, so you can see margin, border and padding."],
         ["q", "With box-sizing: border-box, how wide is a box with width 200px, padding 20px and a 2px border?"],
     ]},
    {"id": "css-layout", "part": "B. CSS basics", "title": "Layout with flexbox and grid",
     "goal": "Lay out the header, the summary counters and the table so they fit any screen.",
     "body": [
         ["code", "Add to style.css", [
             [".top { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 8px; }", "Flexbox: children in a row, spread out; wrap onto a new line when there is no room."],
             [".counts {", ""],
             ["  display: grid;", "Grid: rows and columns."],
             ["  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));", "As many columns of at least 150px as fit; they share the spare space."],
             ["  gap: 12px;", "Space between the cells."],
             ["}", ""],
             [".scroll { overflow-x: auto; }", "If the table is wider than the screen, scroll it, instead of making the whole page scroll sideways."],
             ["table { border-collapse: collapse; width: 100%; min-width: 520px; }", "One line between cells instead of two."],
             ["caption { text-align: left; font-weight: 600; padding: 6px 0; }", ""],
             ["tbody tr { border-top: 1px solid #c9d3d3; }", ""],
         ]],
         ["table", ["Use", "When"], [["flexbox", "one row or one column of things (a header, a toolbar)"], ["grid", "rows and columns together (cards, counters, a page layout)"]]],
         ["q", "Press Ctrl + Shift + M and choose a phone. How many counters fit per row, and why?"],
     ]},
    # ------------------------------------------------------------------ part C
    {"id": "css-colour", "part": "C. Readable for everyone", "title": "Colour, contrast and dark mode",
     "goal": "Keep colours in variables, give the report a dark mode that follows the computer, and never use colour alone.",
     "body": [
         ["code", "Add to style.css", [
             [":root {", ":root is the whole page: variables set here work everywhere."],
             ["  --bg: #ffffff; --ink: #10201f; --line: #c9d3d3; --link: #0b5cad;", "Custom properties (variables) start with --."],
             ["  --high: #ba0c2f; --mid: #a35f00; --low: #16606b;", "One colour per level, dark enough to read on white."],
             ["}", ""],
             ["@media (prefers-color-scheme: dark) {", "Only when the computer is set to dark mode..."],
             ["  :root { --bg: #11181a; --ink: #e9eef0; --line: #33444a; --link: #8ec5ff; --high: #ff7b8f; --mid: #f0b35c; --low: #7fd3dc; }", "...swap the values. Every rule that uses the variables changes at once."],
             ["}", ""],
             ["body { background: var(--bg); color: var(--ink); }", "var(--bg) reads the variable."],
             ["a { color: var(--link); }", "The browser's own link blue is too dark on a dark page, so links get a variable too."],
             [".count { border-color: var(--line); border-top-color: var(--lvl); }", "Swap the fixed #c9d3d3 from step 5 for the variable, keeping the coloured top edge."],
             ["tbody tr { border-top-color: var(--line); }", "The same for the table's lines from step 6."],
             ["input { background: var(--bg); color: var(--ink); border: 1px solid var(--line); border-radius: 8px; padding: 6px 8px; font: inherit; }", "Form boxes don't follow the page's colours on their own."],
             [".count.high, .lvl.high { --lvl: var(--high); }", "Each level sets --lvl, used by the counter's top edge (step 5)."],
             [".count.mid, .lvl.mid { --lvl: var(--mid); }", ""],
             [".count.low, .lvl.low { --lvl: var(--low); }", ""],
             [".lvl { color: var(--lvl); font-weight: 700; }", "The level keeps its words and gets its colour, so it reads even without colour."],
             [".lvl.high::before { content: \"● \"; }", "A shape as well as a colour, for anyone who can't tell red from green."],
         ]],
         ["table", ["Text", "Minimum contrast (WCAG AA)"], [["normal text", "4.5 : 1"], ["large text (24px, or 19px bold)", "3 : 1"]]],
         ["tip", "In the developer tools, pick some text: the colour picker in Styles shows its contrast ratio and a tick when it passes."],
         ["q", "Turn your computer to dark mode (Windows: Settings > Personalisation > Colours). What changed, without you editing the page?"],
     ]},
    {"id": "css-print", "part": "C. Readable for everyone", "title": "Responsive and print",
     "goal": "Make the report adjust on small screens and print cleanly on paper.",
     "body": [
         ["code", "Add to style.css", [
             ["@media (max-width: 600px) {", "Only on screens 600px wide or less."],
             ["  h1 { font-size: 22px; }", "A smaller heading on a phone."],
             ["  .find { width: 100%; }", ""],
             ["}", ""],
             ["@media print {", "Only when printing (or saving as PDF)."],
             ["  :root { --bg: #fff; --ink: #000; }", "Black on white, whatever the screen used: saves ink and reads well."],
             ["  .find { display: none; }", "No search box on paper."],
             ["  .scroll { overflow: visible; }", "Show the whole table, not a scroll box."],
             ["  tr { break-inside: avoid; }", "Don't split a row across two pages."],
             ["  a[href]::after { content: \" (\" attr(href) \")\"; font-size: 90%; }", "Print each link's address after it, because paper can't be clicked."],
             ["}", ""],
         ]],
         ["tip", "Press Ctrl + P in the browser to see the print preview without printing."],
         ["q", "Why does the print style write out the link addresses?"],
     ]},
    # ------------------------------------------------------------------ part D
    {"id": "css-csp", "part": "D. CSS and security", "title": "Content Security Policy",
     "goal": "Tell the browser which styles, scripts and pictures this page may use, so injected code is refused.",
     "body": [
         ["p", "A Content Security Policy (CSP) is a list of what a page is allowed to load. If an attacker manages to slip a <script> or a <style> into the page (for example through text in a log), the browser refuses it. DeezAI's own pages use a strict CSP: that is why they have no style=\"...\" or onclick=\"...\" in their HTML."],
         ["code", "Add to report.html, inside <head>, before the stylesheet link", [
             ["<meta http-equiv=\"Content-Security-Policy\"", "A CSP written into the page. (A web server can also send it as a header, which is stronger.)"],
             ["      content=\"default-src 'none'; style-src 'self'; img-src 'self'; form-action 'none'; base-uri 'none'\">", "Nothing is allowed unless named: styles and pictures only from this page's own folder, no scripts at all, forms go nowhere, and no <base> tag can redirect links."],
         ]],
         ["table", ["Then this", "Is refused"], [["<p style=\"color:red\">", "inline styles (no 'unsafe-inline')"], ["<script>alert(1)</script>", "every script (default-src 'none')"], ["<link rel=\"stylesheet\" href=\"https://fonts.example.org/f.css\">", "styles from another site"]]],
         ["tip", "Fonts and style sheets from other websites tell those websites every time someone opens your page. Keep files in your own folder, or, if you must load one, add integrity=\"sha384-...\" (Subresource Integrity) so a changed file is refused."],
         ["warn", "frame-ancestors (step 10) does nothing in a <meta> CSP: browsers only obey it when the web server sends it as a header."],
         ["q", "Add style=\"color:red\" to the h1 and reload. What does the developer tools' Console say?"],
     ]},
    {"id": "css-frames", "part": "D. CSS and security", "title": "Clickjacking: recognise and defend",
     "goal": "Understand how a page can trick you into clicking something hidden, and how sites stop it.",
     "body": [
         ["p", "Clickjacking puts a real site inside an invisible frame (opacity: 0) on top of a harmless-looking button. You think you are clicking 'Play'; you are really clicking 'Delete account' on the hidden site underneath. CSS makes the frame invisible; the defence is for the real site to refuse to be framed at all."],
         ["table", ["Defence", "Where it goes", "Says"], [["Content-Security-Policy: frame-ancestors 'none'", "a header the web server sends", "no other page may put me in a frame"], ["X-Frame-Options: DENY", "a header (older browsers)", "the same, the old way"], ["SameSite cookies", "how the site sets its sign-in cookie", "a framed copy isn't signed in"]]],
         ["code", "Check a page you own in the developer tools: Console", [
             ["document.querySelectorAll(\"iframe\").length", "How many frames are on this page? Most pages need none."],
             ["[...document.querySelectorAll(\"iframe\")].map(f => [f.src, getComputedStyle(f).opacity])", "Each frame's address and how see-through it is. A frame at opacity 0 over a button is the warning sign."],
         ]],
         ["tip", "On DeezAI itself: open the developer tools' Network tab, reload, pick the page and look at its Response Headers. You will see its Content-Security-Policy."],
         ["q", "Why can't the page being attacked stop clickjacking with its own CSS?"],
     ]},
    {"id": "css-inject", "part": "D. CSS and security", "title": "CSS injection: recognise and defend",
     "goal": "Learn why letting outsiders add CSS to your page is risky, and what stops it.",
     "body": [
         ["p", "CSS can't run programs, but injected CSS can still do harm: cover the page with a fake message (\"Your session expired, call this number\"), hide a warning, or move a button. Some old tricks even used attribute selectors with background pictures to leak what is typed into a field, one character at a time."],
         ["table", ["Risk", "Defence"], [["Text from a log or a user lands in the page as HTML or <style>", "escape it (Python: html.escape, the LabWatch report step)"], ["An inline style attribute sneaks in", "a CSP without 'unsafe-inline' (step 9)"], ["A style sheet from another site is changed", "keep files local, or Subresource Integrity"], ["Users may pick their own theme", "offer a fixed list of themes, never free CSS"]]],
         ["warn", "Practise only on your own report page in your own folder. Never paste styles or scripts into websites you don't own."],
         ["q", "LabWatch puts log text into the report. Which one line in report.py stops that text becoming a <style> on your page?"],
     ]},
    {"id": "css-all", "part": "D. CSS and security", "title": "Put it together",
     "goal": "Check the finished report for readability, accessibility and safety, then try an extension.",
     "body": [
         ["code", "A quick check in the developer tools", [
             ["Lighthouse > Accessibility > Analyse page load", "A score and a list of problems: missing labels, low contrast, headings out of order."],
             ["Ctrl + Shift + M, then pick a phone", "No sideways scrolling except inside the table."],
             ["Ctrl + P", "The print preview: black on white, links written out, rows not split."],
             ["Console", "No CSP errors left from your own files."],
         ]],
         ["table", ["Try next", "You will practise"], [["A 'jump to Needs a look' link at the top (href=\"#...\")", "ids and in-page links"], ["Sticky table headings (position: sticky)", "positioning"], ["A focus style for the search box (:focus-visible)", "keyboard users"], ["Make report.py write this whole page with your CSS link and the CSP", "joining the Python and HTML tutorials"]]],
         ["tip", "Next: the SCADA tutorial's monitoring report uses this same page."],
     ]},
    # ------------------------------------------------------------------ reference
    {"id": "css-ref", "part": "Quick reference", "title": "Selectors, units and common mistakes",
     "goal": "The selectors, units and mistakes you will meet most.",
     "body": [
         ["table", ["Selector", "Picks"], [["p", "every p"], [".lvl", "class=\"lvl\""], ["#q", "id=\"q\""], ["a[href^=\"https\"]", "links starting https"], ["tr:nth-child(even)", "every second row"], ["a:focus-visible", "a link reached with the keyboard"]]],
         ["table", ["Unit", "Means"], [["px", "screen pixels"], ["rem", "times the page's base text size (usually 16px)"], ["%", "of the parent's size"], ["fr", "a share of the spare space in a grid"], ["vw / vh", "a hundredth of the window's width / height"]]],
         ["table", ["Mistake", "Fix"], [["the style doesn't apply", "check the class name's spelling and that the file is linked"], ["the page scrolls sideways on a phone", "add the viewport meta tag; give wide tables a scroll wrapper"], ["colour alone shows meaning", "add words or a shape"], ["a CSP error in the Console", "move the inline style into style.css"]]],
     ]},
]


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    page = root / "deezai" / "web" / "tutorials.html"
    data = json.dumps(STEPS, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")   # no <script or <!-- can end the block early
    block = f'<!-- CSS-TUTORIAL (made by tools/css_tutorial.py: edit the steps there) -->\n<script type="application/json" id="cssData">{data}</script>\n<!-- /CSS-TUTORIAL -->'
    html = page.read_text(encoding="utf-8")
    new, n = re.subn(r"<!-- CSS-TUTORIAL .*?<!-- /CSS-TUTORIAL -->", lambda m: block, html, flags=re.S)
    if n != 1:
        raise SystemExit("CSS-TUTORIAL markers not found in tutorials.html")
    page.write_text(new, encoding="utf-8")
    print(f"{len(STEPS)} steps written to {page.relative_to(root)}")


if __name__ == "__main__":
    main()
