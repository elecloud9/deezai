# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Known AI tools, services, ports and device IDs (built-in defaults; see signature_store for updates)."""
import re



# name/cmdline substring (lower case) -> (label, category)
PROCESS_SIGNATURES = {
    # AI assistants / desktop apps
    "claude": ("Claude (Anthropic)", "assistant"),
    "chatgpt": ("ChatGPT desktop (OpenAI)", "assistant"),
    "copilot": ("Microsoft / GitHub Copilot", "assistant"),
    "gemini": ("Google Gemini", "assistant"),
    "perplexity": ("Perplexity", "assistant"),
    "recall": ("Windows Recall (screen capture AI)", "screen-capture"),
    "aixhost": ("Windows Recall / AI host", "screen-capture"),
    "rewind": ("Rewind / Limitless (screen recorder AI)", "screen-capture"),
    "screenpipe": ("Screenpipe (screen recorder AI)", "screen-capture"),
    # AI coding agents (can run commands and read files)
    "cursor": ("Cursor AI editor", "coding-agent"),
    "windsurf": ("Windsurf AI editor", "coding-agent"),
    "codeium": ("Codeium", "coding-agent"),
    "tabnine": ("Tabnine", "coding-agent"),
    "aider": ("Aider coding agent", "coding-agent"),
    "codex": ("OpenAI Codex CLI", "coding-agent"),
    "open-interpreter": ("Open Interpreter (runs code)", "autonomous-agent"),
    "interpreter": ("Open Interpreter (runs code)", "autonomous-agent"),
    # Autonomous agent frameworks
    "autogpt": ("AutoGPT", "autonomous-agent"),
    "agentgpt": ("AgentGPT", "autonomous-agent"),
    "babyagi": ("BabyAGI", "autonomous-agent"),
    "crewai": ("CrewAI agent", "autonomous-agent"),
    "langchain": ("LangChain agent", "autonomous-agent"),
    "langgraph": ("LangGraph agent", "autonomous-agent"),
    "autogen": ("Microsoft AutoGen agent", "autonomous-agent"),
    "openhands": ("OpenHands agent", "autonomous-agent"),
    "superagi": ("SuperAGI agent", "autonomous-agent"),
    "goose": ("Goose AI agent (Block)", "autonomous-agent"),
    "comfyui": ("ComfyUI image AI", "local-llm"),
    "stable-diffusion-webui": ("Stable Diffusion web UI", "local-llm"),
    "invokeai": ("InvokeAI image AI", "local-llm"),
    "fooocus": ("Fooocus image AI", "local-llm"),
    "msty": ("Msty local AI app", "local-llm"),
    "anythingllm": ("AnythingLLM", "local-llm"),
    "anything-llm": ("AnythingLLM", "local-llm"),
    "open-webui": ("Open WebUI (local AI chat)", "local-llm"),
    "openwebui": ("Open WebUI (local AI chat)", "local-llm"),
    "cline": ("Cline coding agent", "coding-agent"),
    "mcp-server": ("MCP tool server (gives AI tools)", "agent-tooling"),
    "modelcontextprotocol": ("MCP tool server (gives AI tools)", "agent-tooling"),
    # Agent managers / orchestrators (run or coordinate many agents)
    "paperclipai": ("Paperclip agent manager", "autonomous-agent"),
    "@paperclipai": ("Paperclip agent manager", "autonomous-agent"),
    "openclaw": ("OpenClaw personal AI agent", "autonomous-agent"),
    "clawdbot": ("OpenClaw personal AI agent", "autonomous-agent"),
    "moltbot": ("OpenClaw personal AI agent", "autonomous-agent"),
    "hermes-agent": ("Hermes Agent", "autonomous-agent"),
    "n8n": ("n8n workflow automation (AI agent nodes)", "automation"),
    "flowise": ("Flowise AI workflow builder", "automation"),
    "langflow": ("Langflow AI workflow builder", "automation"),
    "dify": ("Dify AI app platform", "automation"),
    "activepieces": ("Activepieces automation", "automation"),
    "lifeos": ("LifeOS AI life harness", "agent-tooling"),
    "claude-squad": ("Claude Squad (parallel agents in tmux)", "agent-tooling"),
    "dmux": ("dmux (parallel agents in tmux panes)", "agent-tooling"),
    "ccmux": ("ccmux (agent sessions in tmux)", "agent-tooling"),
    "tmux-ide": ("tmux-ide (agent team in tmux panes)", "agent-tooling"),
    "workmux": ("workmux (agents in worktrees and tmux)", "agent-tooling"),
    "git-paw": ("git-paw (parallel AI worktrees)", "agent-tooling"),
    "tumuxi": ("tumuxi (parallel coding agents)", "agent-tooling"),
    "tenex": ("Tenex (agent multiplexer)", "agent-tooling"),
    "opencode": ("OpenCode coding agent", "coding-agent"),
    # Local model runtimes
    "ollama": ("Ollama local LLM", "local-llm"),
    "lm studio": ("LM Studio local LLM", "local-llm"),
    "lmstudio": ("LM Studio local LLM", "local-llm"),
    "llama-server": ("llama.cpp server", "local-llm"),
    "llama.cpp": ("llama.cpp", "local-llm"),
    "gpt4all": ("GPT4All", "local-llm"),
    "koboldcpp": ("KoboldCpp", "local-llm"),
    "text-generation": ("text-generation-webui", "local-llm"),
    "vllm": ("vLLM server", "local-llm"),
    "jan": ("Jan local AI", "local-llm"),
    "localai": ("LocalAI", "local-llm"),
    # Browser / desktop automation often driven by AI agents
    "playwright": ("Playwright browser automation", "automation"),
    "puppeteer": ("Puppeteer browser automation", "automation"),
    "selenium": ("Selenium browser automation", "automation"),
    "chromedriver": ("ChromeDriver automation", "automation"),
    "--headless": ("Headless browser (no window)", "automation"),
    "--remote-debugging-port": ("Browser with remote control port open", "automation"),
    "pyautogui": ("PyAutoGUI mouse/keyboard control", "automation"),
    # Recon / attack tools (could be AI-driven, e.g. PentestGPT)
    "nmap": ("Nmap network scanner", "recon"),
    "masscan": ("Masscan network scanner", "recon"),
    "pentestgpt": ("PentestGPT (AI hacking assistant)", "recon"),
    "nuclei": ("Nuclei vulnerability scanner", "recon"),
    "sqlmap": ("sqlmap injection tool", "recon"),
    "hydra": ("Hydra password guesser", "recon"),
    # AI security testing tools (lawful on your own systems or with permission; shown in the Security lab)
    "garak": ("garak LLM vulnerability scanner (NVIDIA)", "recon"),
    "pyrit": ("PyRIT AI red-teaming kit (Microsoft)", "recon"),
    "promptfoo": ("Promptfoo LLM red-team tests", "recon"),
    "kali-server-mcp": ("Kali MCP server (AI runs Kali tools)", "recon"),
    "mcp-kali-server": ("Kali MCP server (AI runs Kali tools)", "recon"),
    "pentagi": ("PentAGI autonomous pentest agent", "recon"),
    "strix": ("Strix AI pentest agent", "recon"),
}


# Short names that need whole-word matching to avoid false positives
WHOLE_WORD = {"strix", "garak", "pyrit", "n8n", "dify", "dmux", "tenex", "lifeos", "jan", "codex", "recall", "interpreter", "hydra", "claude", "aider", "goose", "msty", "cline"}


# AI service endpoints - used to label outbound connections
AI_DOMAINS = {
    "api.anthropic.com": "Anthropic API", "claude.ai": "Claude",
    "api.openai.com": "OpenAI API", "chatgpt.com": "ChatGPT", "chat.openai.com": "ChatGPT",
    "generativelanguage.googleapis.com": "Google Gemini API", "gemini.google.com": "Gemini",
    "copilot.microsoft.com": "Microsoft Copilot",
    "api.githubcopilot.com": "GitHub Copilot", "copilot-proxy.githubusercontent.com": "GitHub Copilot",
    "api.mistral.ai": "Mistral API", "api.cohere.ai": "Cohere API", "api.cohere.com": "Cohere API",
    "api.groq.com": "Groq API", "api.together.xyz": "Together AI", "api.perplexity.ai": "Perplexity API",
    "api.deepseek.com": "DeepSeek API", "api.x.ai": "xAI Grok API",
    "openrouter.ai": "OpenRouter", "api-inference.huggingface.co": "Hugging Face",
    "api.replicate.com": "Replicate", "api2.cursor.sh": "Cursor", "api.cursor.sh": "Cursor",
    "server.codeium.com": "Codeium", "api.tabnine.com": "Tabnine",
}


# Family AI audit: consumer AI services children commonly use.
# category: assistant | companion (role-play / "friend" bots) | search | built-in (inside another app)
# controls: where the provider's own parental controls live (check current details before relying on them)
FAMILY_SERVICES = {
    "ChatGPT (OpenAI)": {"cat": "assistant", "domains": ["chatgpt.com", "chat.openai.com", "api.openai.com", "ab.chatgpt.com"],
                         "controls": "ChatGPT parental controls (link a parent account in ChatGPT settings)"},
    "Google Gemini": {"cat": "assistant", "domains": ["gemini.google.com", "bard.google.com", "generativelanguage.googleapis.com"],
                      "controls": "Google Family Link"},
    "Microsoft Copilot": {"cat": "assistant", "domains": ["copilot.microsoft.com", "sydney.bing.com", "copilot.cloud.microsoft"],
                          "controls": "Microsoft Family Safety"},
    "Meta AI": {"cat": "assistant", "domains": ["meta.ai", "www.meta.ai"],
                "controls": "Meta Family Center (also covers Meta AI inside Instagram, WhatsApp and Messenger)"},
    "Claude (Anthropic)": {"cat": "assistant", "domains": ["claude.ai", "api.anthropic.com"], "controls": "Anthropic requires users to be 18+"},
    "Perplexity": {"cat": "search", "domains": ["perplexity.ai", "www.perplexity.ai", "api.perplexity.ai"], "controls": "Account settings"},
    "Grok (xAI)": {"cat": "assistant", "domains": ["grok.com", "api.x.ai"], "controls": "X / Grok account settings"},
    "DeepSeek": {"cat": "assistant", "domains": ["chat.deepseek.com", "api.deepseek.com"], "controls": "No dedicated parental controls known"},
    "Poe": {"cat": "assistant", "domains": ["poe.com"], "controls": "Account settings"},
    "Character.AI": {"cat": "companion", "domains": ["character.ai", "beta.character.ai", "neo.character.ai"],
                     "controls": "Character.AI Parental Insights"},
    "Replika": {"cat": "companion", "domains": ["replika.com", "replika.ai", "my.replika.ai"], "controls": "Intended for adults"},
    # Built-in AI that travels inside the main app's traffic: only the app's use can be seen
    "WhatsApp (may include Meta AI)": {"cat": "built-in", "domains": ["web.whatsapp.com", "g.whatsapp.net"], "controls": "Meta Family Center"},
    "Instagram (may include Meta AI)": {"cat": "built-in", "domains": ["www.instagram.com", "i.instagram.com"], "controls": "Meta Family Center / Instagram Teen Accounts"},
    "Snapchat (may include My AI)": {"cat": "built-in", "domains": ["web.snapchat.com", "app.snapchat.com"], "controls": "Snapchat Family Center"},
}


# Ports commonly used by local AI servers / agent control channels
AI_PORTS = {
    11434: "Ollama API", 1234: "LM Studio API", 8080: "llama.cpp / LocalAI (common)",
    5001: "KoboldCpp", 7860: "Gradio AI web UI", 7861: "Gradio AI web UI",
    8188: "ComfyUI image AI", 3000: "Open WebUI / agent UI (common)",
    6333: "Qdrant vector DB", 8000: "vLLM / FastAPI agent (common)",
    9222: "Browser remote-debugging (agent control)", 4444: "Selenium WebDriver",
    1337: "Jan local AI", 39281: "Jan / Cortex",
}


# Known AI crawler / agent User-Agents (seen by the tripwire)
AI_USER_AGENTS = ["gptbot", "chatgpt-user", "oai-searchbot", "claudebot", "claude-web",
                  "anthropic-ai", "claude-user", "perplexitybot", "google-extended",
                  "bytespider", "ccbot", "cohere-ai", "amazonbot", "applebot-extended",
                  "python-requests", "aiohttp", "httpx", "go-http-client", "curl",
                  "nmap", "masscan", "zgrab", "nuclei", "headlesschrome"]


# Ports we open as tripwires - nothing legitimate should connect to them.
# They mimic services attackers / AI recon agents probe first.
TRIPWIRE_PORTS = [2323, 2222, 8081, 8443, 9200, 11435, 3389 + 10000]


# --------------------------------------------------------------------------
# 1. AI processes on this device
# --------------------------------------------------------------------------
def match_signature(text):
    hits = []
    for sig, (label, cat) in PROCESS_SIGNATURES.items():
        if sig in WHOLE_WORD:
            if re.search(rf"(^|[\\/\s._-]){re.escape(sig)}($|[\s._-]|\.exe)", text):
                hits.append((label, cat))
        elif sig in text:
            hits.append((label, cat))
    return hits


CRAWLER_RDNS = {"googlebot": (".googlebot.com", ".google.com"), "bingbot": (".search.msn.com",),
                "applebot": (".applebot.apple.com",)}


CLOUD_RDNS = {"amazonaws.com": "AWS", "googleusercontent.com": "Google Cloud", "cloudapp.net": "Azure",
              "azure.com": "Azure", "linode.com": "Akamai/Linode", "digitalocean.com": "DigitalOcean",
              "hetzner": "Hetzner", "ovh": "OVH", "vultr": "Vultr", "oraclecloud": "Oracle Cloud"}


CLIENT_HINTS = [("python-requests", "Python (requests)"), ("python-httpx", "Python (httpx)"), ("aiohttp", "Python (aiohttp)"),
                ("python-urllib", "Python (urllib)"), ("node-fetch", "Node.js"), ("undici", "Node.js"), ("axios", "Node.js (axios)"),
                ("go-http-client", "Go"), ("curl/", "curl"), ("wget", "wget"), ("headlesschrome", "Headless Chrome"),
                ("playwright", "Playwright"), ("puppeteer", "Puppeteer"), ("java/", "Java"), ("okhttp", "Android/Java (okhttp)"),
                ("openai/", "OpenAI SDK"), ("anthropic/", "Anthropic SDK")]


ROUTER_ADMIN_PORTS = {23: "Telnet (insecure)", 22: "SSH", 80: "Web admin (HTTP)",
                      443: "Web admin (HTTPS)", 161: "SNMP", 7547: "TR-069 ISP management",
                      8291: "MikroTik Winbox", 1900: "UPnP", 8080: "Alt web admin"}


# --------------------------------------------------------------------------
# 6. Nearby Bluetooth devices (optional, passive, with permission)
# Listens to adverts devices already broadcast; never connects or pairs.
# Flags AI wearables that can record. Needs:  pip install bleak
# --------------------------------------------------------------------------
AI_WEARABLES = {"ray-ban": "Ray-Ban Meta smart glasses (camera, AI)", "meta glasses": "Meta smart glasses (camera, AI)",
                "oakley meta": "Oakley Meta glasses (camera, AI)", "humane": "Humane AI Pin", "rabbit": "Rabbit r1 AI device",
                "limitless": "Limitless AI pendant (records audio)", "plaud": "Plaud AI voice recorder",
                "bee": "Bee AI wearable (records audio)", "friend": "Friend AI pendant (listens)",
                "omi": "Omi AI wearable (records audio)", "frame": "Brilliant Labs Frame AI glasses",
                "even g1": "Even Realities G1 AI glasses"}


# --------------------------------------------------------------------------
# 7. Devices connected by USB / serial cable (read-only)
# Lists ports; with permission, LISTENS for a few seconds (never sends).
# Needs:  pip install pyserial
# --------------------------------------------------------------------------
USB_IDS = {"0403": "FTDI USB-serial (common console cable)", "10c4": "Silicon Labs CP210x USB-serial",
           "1a86": "WCH CH340 USB-serial", "067b": "Prolific PL2303 USB-serial", "2341": "Arduino",
           "303a": "Espressif (ESP32)", "2e8a": "Raspberry Pi (Pico)", "0483": "STMicroelectronics",
           "1366": "SEGGER J-Link debugger", "05ac": "Apple", "18d1": "Google / Android (ADB)",
           "04e8": "Samsung", "2c7c": "Quectel cellular modem", "1199": "Sierra Wireless modem"}


# --------------------------------------------------------------------------
# Free and paid AI: who costs money, usage gauges and daily limits.
# Prompts are encrypted, so other programs' tokens can't be counted; DeezAI
# counts requests (new connections) and connected minutes instead.
# --------------------------------------------------------------------------
PAY_PER_USE = {"Anthropic API", "OpenAI API", "Google Gemini API", "Mistral API", "Cohere API", "Groq API",
               "Together AI", "Perplexity API", "DeepSeek API", "xAI Grok API", "OpenRouter", "Hugging Face", "Replicate"}


SUBSCRIPTION = {"Claude", "ChatGPT", "Gemini", "Microsoft Copilot", "GitHub Copilot", "Cursor", "Codeium", "Tabnine"}


KEY_NAMES = re.compile(r"^(OPENAI|ANTHROPIC|GEMINI|GOOGLE(_GENAI)?|MISTRAL|GROQ|TOGETHER|OPENROUTER|DEEPSEEK|XAI|COHERE|"
                       r"PERPLEXITY|HF|HUGGINGFACE|REPLICATE)_(API_)?(KEY|TOKEN)$")
