# What DeezAI can stream in

Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see [LICENSE](../LICENSE).

Live information DeezAI could show, sorted by whether it **should** (worth doing, fits the awareness-only promise),
**could** (useful, needs care or set-up) or **would only with care** (powerful but sensitive). Every source is read-only:
DeezAI watches and explains; it never changes servers, accounts or cloud settings.

## Already streaming (this release)

| Stream | Source | How often | Privacy |
| --- | --- | --- | --- |
| CPU, GPU, memory, drives, network speed, temperatures | This computer (psutil, nvidia-smi, sensors) | every 5 s | Stays on the computer |
| AI programs and their state (active / sleeping / stasis), code type | Process list | every 5 s | Names only, never content |
| Probes against this device | Tripwire ports | live | Address and self-description only |
| Your servers: up/down, response time, certificate expiry | One connection + HEAD request to servers you add | every 3 min | Nothing sent but the request |
| Cloud status: AWS, Azure, Google Cloud, Cloudflare, GitHub, OpenAI, Anthropic | Public status feeds | every 5 min when viewed (online mode) | No account; public pages only |
| Household devices | Paired family devices (encrypted) | every 10 min | Titles and levels only |

## Should add next

| Stream | Source | Why it fits |
| --- | --- | --- |
| Your own cloud account health | AWS Health API / EventBridge, Azure Service Health (read-only role) | Tells you when *your* resources are affected, not just wide outages. Needs a read-only key kept in the vault. |
| Cost and budget alerts | AWS Budgets, Azure Cost Management (read-only) | AI agents on a VPS or in the cloud can run up bills; Paperclip-style budgets show why this matters. |
| VPS vital signs | A small DeezAI on the server (same app) paired like a household device | CPU, memory, disk, open ports and AI programs on the server, without opening any admin port. |
| AI service status for the tools you use | Status feeds of the AI services DeezAI sees running | Explains "my agent stopped working" in one glance. |
| Certificate and domain expiry | Server watch + RDAP | Avoids surprise outages. |
| n8n / Paperclip run history | Their local APIs, read-only, only when the user adds an API key | Shows what agents did and when, alongside DeezAI's own findings. |

## Could add (needs set-up or care)

| Stream | Source | Care needed |
| --- | --- | --- |
| Router and switch health | SNMP or the router's API | Credentials; many home routers have no API. |
| Proxmox / hypervisor overview | Proxmox API token (read-only) | Shows VMs and containers; token must be read-only and stored in the vault. |
| Kubernetes / Docker events | Docker socket / kube API (read-only) | The Docker socket is powerful; only read, never write. |
| Security advisories for installed AI tools | CVE watch (already on demand) on a schedule | Rate limits on NVD. |
| Uptime from outside | A free external checker | Third party sees your server address. |

## Would only with great care (not planned by default)

| Stream | Why not by default |
| --- | --- |
| Contents of prompts, chats, emails or files | Breaks DeezAI's "metadata only, never content" promise. |
| Full network packet capture | Captures content and other people's data. |
| Cloud write access (stop/start servers) | DeezAI never acts on its own; the only action stays the user-pressed, reversible Freeze. |
| Screen recording of agents | Same reason as content: too much personal data. |

## Rules every new stream must follow

1. Read-only, with the narrowest permission the provider offers.
2. Keys live in the vault (AES-256-GCM), never in plain files or logs.
3. Online sources only when online lookups are switched on; public addresses only.
4. Bounded memory and a polite polling interval.
5. Shown as plain text, never as HTML from the source.
