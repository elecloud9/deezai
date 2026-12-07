# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Cybersecurity AI: what is out there and what you can use lawfully (Security lab).

Reference data, checked December 2026. Products change fast: every entry links to its maker,
and the page shows the date the list was checked. Not legal advice.
"""

CHECKED = "December 2026"

INTRO = ("AI is now on both sides of security. Defenders use it to spot scams, review code, and sort alerts; "
         "attackers use it to write better phishing and to find weak spots faster. The tools below are the main "
         "ones you can actually get. Most are defensive. The ones that attack (red-teaming and pentesting) are legal "
         "only against systems you own or have written permission to test.")

# who: who it is for.  access: how you get it.  lawful: the short rule for using it.
TOOLS = [
    # ---- you and your family
    {"cat": "Scams and phishing (for everyone)", "name": "Bitdefender Scamio", "maker": "Bitdefender", "access": "Free (Bitdefender account)",
     "what": "AI chatbot that checks a message, link, screenshot or QR code and says whether it looks like a scam. Web, WhatsApp, Messenger and Discord.",
     "lawful": "Fine for anyone. What you paste is sent to Bitdefender: cover other people's personal details first (DeezAI's Safe paste helps).",
     "url": "https://scamio.bitdefender.com/chat"},
    {"cat": "Scams and phishing (for everyone)", "name": "Norton Genie", "maker": "Gen Digital (Norton)", "access": "Free",
     "what": "AI scam checks for texts, emails, websites and social posts.",
     "lawful": "Fine for anyone. Content is sent to Norton for checking.", "url": "https://us.norton.com/"},
    {"cat": "Scams and phishing (for everyone)", "name": "Malwarebytes Scam Guard", "maker": "Malwarebytes", "access": "Free tier; paid plans",
     "what": "Ask-it scam checker on iPhone and Android, built into Malwarebytes.", "lawful": "Fine for anyone.",
     "url": "https://www.malwarebytes.com/"},
    {"cat": "Scams and phishing (for everyone)", "name": "DeezAI message checker", "maker": "This app", "access": "Built in, offline",
     "what": "Warning signs in a pasted message (pressure, codes, gift cards, look-alike links), checked on this computer only.",
     "lawful": "Fine for anyone. Nothing leaves the computer.", "url": "/ctf"},
    # ---- your own code
    {"cat": "Find and fix bugs in your own code", "name": "Claude Security", "maker": "Anthropic", "access": "Claude Enterprise (public beta); Team and Max announced",
     "what": "Scans a codebase like a security researcher, checks each finding, rates confidence, and suggests patches that apply only with your approval.",
     "lawful": "Your own or your employer's code. Has built-in limits on high-risk cyber requests.", "url": "https://www.anthropic.com/product/security"},
    {"cat": "Find and fix bugs in your own code", "name": "Codex Security (was Aardvark)", "maker": "OpenAI", "access": "Research preview; ChatGPT Enterprise, Business and Edu",
     "what": "Agent that reads code, writes and runs tests in a sandbox to confirm a bug, then proposes a fix.",
     "lawful": "Your own or your employer's code.", "url": "https://openai.com/index/introducing-aardvark/"},
    {"cat": "Find and fix bugs in your own code", "name": "GitHub Copilot Autofix", "maker": "GitHub", "access": "Free for public repositories; GitHub Advanced Security for private",
     "what": "Explains code-scanning alerts in a pull request and suggests a fix.",
     "lawful": "Your own repositories.", "url": "https://docs.github.com/en/code-security"},
    {"cat": "Find and fix bugs in your own code", "name": "CodeMender and Big Sleep", "maker": "Google DeepMind", "access": "Research (not a product you can buy)",
     "what": "Agents that found real zero-day bugs in open-source software and patch them. Worth following; not available to download.",
     "lawful": "Read about them; nothing to run.", "url": "https://deepmind.google/blog/introducing-codemender-an-ai-agent-for-code-security/"},
    # ---- your own AI apps
    {"cat": "Test your own AI apps and agents", "name": "garak", "maker": "NVIDIA (open source)", "access": "Free, Apache 2.0",
     "what": "Command-line scanner that fires known attacks at a language model: prompt injection, jailbreaks, data leaks, encoding tricks.",
     "lawful": "Models and apps you run or have permission to test. Pointing it at someone else's chatbot breaks their terms and may be unlawful.",
     "url": "https://github.com/NVIDIA/garak"},
    {"cat": "Test your own AI apps and agents", "name": "PyRIT", "maker": "Microsoft (open source)", "access": "Free, MIT",
     "what": "Python kit for building multi-step red-team attacks against generative AI systems and scoring the results.",
     "lawful": "Your own systems or with written permission.", "url": "https://github.com/Azure/PyRIT"},
    {"cat": "Test your own AI apps and agents", "name": "Promptfoo", "maker": "Promptfoo (being bought by OpenAI; stays open source)", "access": "Free, MIT; paid cloud",
     "what": "Tests prompts and AI apps in your build pipeline, including red-team attacks, with pass/fail results.",
     "lawful": "Your own apps.", "url": "https://www.promptfoo.dev/"},
    # ---- guardrails
    {"cat": "Guard your own AI agents", "name": "LlamaFirewall, Prompt Guard 2, Llama Guard 4", "maker": "Meta (open source)", "access": "Free",
     "what": "Guardrails that check what goes into and out of an AI agent: jailbreaks, hijacked goals, unsafe code.",
     "lawful": "Fine to use in your own apps.", "url": "https://github.com/meta-llama/PurpleLlama"},
    {"cat": "Guard your own AI agents", "name": "NeMo Guardrails", "maker": "NVIDIA (open source)", "access": "Free, Apache 2.0",
     "what": "Rules for what a chatbot may talk about and do, checked on every turn.", "lawful": "Fine to use in your own apps.",
     "url": "https://github.com/NVIDIA/NeMo-Guardrails"},
    # ---- pentesting
    {"cat": "AI-assisted pentesting (permission only)", "name": "PentestGPT", "maker": "Research project (open source)", "access": "Free, MIT",
     "what": "Agent that plans and runs a penetration test with a language model. Published at USENIX Security 2024; good for CTF practice.",
     "lawful": "CTF targets, your own lab, or a signed scope. Never a system you were not given.", "url": "https://github.com/GreyDGL/PentestGPT"},
    {"cat": "AI-assisted pentesting (permission only)", "name": "mcp-kali-server", "maker": "Kali Linux package", "access": "Free: sudo apt install mcp-kali-server",
     "what": "Lets an AI app (for example Claude Desktop) run Kali tools in a terminal through MCP.",
     "lawful": "Only on your own VM against CTF or lab targets. The AI types real commands: you are responsible for every one.",
     "url": "https://www.kali.org/tools/mcp-kali-server/"},
    {"cat": "AI-assisted pentesting (permission only)", "name": "Strix and PentAGI", "maker": "Open source", "access": "Free, self-hosted",
     "what": "Self-hosted autonomous pentest agents with human-approval modes.", "lawful": "Lab and authorised targets only.",
     "url": "https://github.com/usestrix/strix"},
    {"cat": "AI-assisted pentesting (permission only)", "name": "XBOW", "maker": "XBOW", "access": "Commercial",
     "what": "Autonomous web-app pentesting; reached the top of HackerOne's leaderboard.", "lawful": "Bought by companies to test their own apps.",
     "url": "https://xbow.com/"},
    {"cat": "AI-assisted pentesting (permission only)", "name": "Burp AI", "maker": "PortSwigger", "access": "Burp Suite Professional",
     "what": "AI help inside the standard web-testing proxy: explains issues and suggests next tests.", "lawful": "In-scope targets only.",
     "url": "https://portswigger.net/burp"},
    # ---- organisations
    {"cat": "Security teams (businesses)", "name": "Microsoft Security Copilot", "maker": "Microsoft", "access": "Included with Microsoft 365 E5 and E7",
     "what": "AI agents inside Defender, Entra, Intune and Purview that triage alerts and investigate.", "lawful": "Your organisation's tenant.",
     "url": "https://learn.microsoft.com/copilot/security/security-copilot-inclusion"},
    {"cat": "Security teams (businesses)", "name": "Charlotte AI", "maker": "CrowdStrike", "access": "Commercial (Falcon platform)",
     "what": "Agentic security analyst that investigates and acts across the Falcon platform.", "lawful": "Your organisation's systems.",
     "url": "https://www.crowdstrike.com/en-gb/platform/charlotte-ai/"},
    {"cat": "Security teams (businesses)", "name": "Purple AI", "maker": "SentinelOne", "access": "Commercial (Singularity)",
     "what": "Agentic analyst for alert triage and investigation.", "lawful": "Your organisation's systems.",
     "url": "https://www.sentinelone.com/"},
]

LAW = [
    {"title": "Your own things", "text": "Your own computer, phone, router, code and AI apps: you may test them. A website account is not 'yours' in this sense: the service belongs to the provider, so testing it needs their permission (for example a bug bounty)."},
    {"title": "Anyone else's: written permission first", "text": "Before testing anything you do not own, get permission in writing that says what is in scope and when. CTF organisers' targets, an employer's signed scope, or a bug bounty's published rules all count. A friend saying 'go ahead' about their router is better in a message than in conversation."},
    {"title": "Computer Misuse Act 1990 (UK)", "text": "Unauthorised access, or changing data without permission, is a crime, whatever tool or AI does it. Making or supplying a tool believing it will be used for an offence is also an offence. Owning Kali or garak is legal; using them on the wrong target is not."},
    {"title": "The AI does it, you answer for it", "text": "An AI agent running commands (for example through mcp-kali-server) acts for you. Keep it in a VM, give it the scope in writing, and read commands before approving them."},
    {"title": "Personal data", "text": "Scam checkers and cloud AI tools upload what you give them. Cover other people's names, numbers and addresses first. Collecting other people's data during a test brings in UK GDPR."},
    {"title": "Terms of service", "text": "AI providers ban using their models to attack others, and many now block high-risk cyber requests. Breaking terms can close your account even when no law is broken."},
    {"title": "Work devices", "text": "Follow your employer's policy. Installing pentest tools on a work laptop without approval can be a disciplinary matter."},
]

LAW_LINKS = [
    {"name": "Computer Misuse Act 1990 (legislation.gov.uk)", "url": "https://www.legislation.gov.uk/ukpga/1990/18/contents"},
    {"name": "NCSC: vulnerability disclosure", "url": "https://www.ncsc.gov.uk/information/vulnerability-reporting"},
    {"name": "ICO: UK GDPR guidance", "url": "https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/"},
]


def catalogue():
    cats = []
    for t in TOOLS:
        if t["cat"] not in cats:
            cats.append(t["cat"])
    return {"checked": CHECKED, "intro": INTRO, "cats": cats, "tools": TOOLS, "law": LAW, "law_links": LAW_LINKS,
            "note": "Not legal advice. If in doubt, don't: ask the owner or a lawyer."}
