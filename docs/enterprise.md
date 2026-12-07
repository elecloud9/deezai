# DeezAI Enterprise: design

Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.

Requirement: **FR-101**. Status: planned. This is the design to build from.

## Purpose
Give an organisation a clear, honest picture of the AI used on its computers, thin clients and virtual machines: what AI is there, how much it is used, what it costs, and whether anything is probing the estate. It does this **without monitoring people**. DeezAI's principles stay the same:
- metadata, never content
- awareness, not control
- people are told and can see what is collected

## Structure
```
Organisation
 └── Site (office, region, data centre)
      └── Department (Finance, Engineering…)
           └── Device (laptop, desktop, thin client, VM, VDI session)
```
- Each device runs the normal DeezAI agent in **enrolled mode**.
- Each device reports to the organisation's **hub** (self-hosted; no DeezAI cloud).

## Enrolment and trust
1. The admin creates an **enrolment code** per department (time-limited, single- or multi-use).
2. On first run, the device makes its own **Ed25519 key pair** and enrols with the code. The hub records the public key.
3. Every report is **signed by the device key** and sent over TLS to the hub. The hub rejects unsigned, replayed or unknown-key reports.
4. Revoking a device deletes its key on the hub. The device then falls back to personal mode.

## What a device sends (and never sends)
| Sent | Never sent |
|---|---|
| AI programs and extensions present, versions | Prompts, chats, documents, screens, keystrokes |
| Minutes each AI was in use (usage meter) | Browsing history, page content |
| Which AI services were contacted, and how often | Message or file names |
| Tripwire and probe events, holding-area items | Passwords, vault contents, API key values (only "key present for provider X") |
| GPU/NPU busy %, training jobs (framework only) | Full command lines (masked, shortened) |
| Training-on-your-data records (status per service) | |

## Admin console
- **Overview:** AI in use across the organisation, by site and department. Top AI services. Probing events this week.
- **Usage and cost:** minutes per AI per department. Paid services with seat counts and estimated spend from the organisation's own price list. Over-use alerts.
- **Risk:** devices with AI that can act on its own, AI with screen access, local model servers open to the network, containers with risky settings, new AI since last week.
- **Probing:** tripwire hits across the estate, grouped by source address. Likely AI agents and their board messages.
- **Policies:** see below.
- **People and roles:** Owner, Admin, Department viewer, Auditor (read-only, sees the audit log).
- **Audit log:** every admin action, kept for one year and exportable.

## Policies (awareness first)
Policies decide **what is flagged and who is told**. They never block anything. Examples:
- "Flag any AI that can act on its own in Finance."
- "Alert if a local model server is reachable from the network."
- "Remind staff every 90 days to check training-on-your-data settings for approved services."
- "List of approved AI services": anything else shows as "not on the approved list".

## Thin clients, VMs and VDI
- **Thin-client window:** a small always-available window (the existing mini window) shows the person what DeezAI sees on their session, what is sent to the hub, and the opt-out.
- **VDI/multi-session hosts:** one agent per host reports per session, labelled by session, never by keystrokes or screen.
- **Golden images:** the agent installs in enrolled mode from a deployment command with the enrolment code. Device keys are created on first boot, never baked into the image.

## Transparency and opt-out (UK GDPR)
- **Notice:** on first run, every enrolled device shows what is collected, why, who sees it, and how long it is kept. The same notice is always reachable from the tray and the mini window.
- **Opt-out:** where the organisation's lawful basis allows it, a person can opt their device out of usage minutes. Security events (probing) may still be reported under legitimate interests; the notice says so.
- **DPIA template** (to complete per organisation): purpose, lawful basis (usually legitimate interests), data map (table above), necessity and proportionality, risks (for example, the feeling of being monitored, or misuse for performance management), mitigations (metadata only, aggregation by department, no individual league tables by default, access roles, retention), sign-off.
- **Retention:** 90 days by default, set per organisation. Deleted on the hub and on devices.
- **No individual performance use:** by default the console shows departments, not people. Showing per-person data needs an explicit Owner setting, and that is written to the audit log.

## Building blocks already in DeezAI
- Usage meter (FR-88), AI tracker (FR-90–92), holding area and tripwires, signed signature updates (Ed25519), encrypted data mode, the mini window, retention.
- **New work:**
  - hub service: HTTPS, signed reports, SQLite or Postgres
  - enrolment and device keys
  - admin console pages
  - policy engine (rules on findings)
  - roles and audit log
  - deployment command (MSI/PKG with enrolment code)

## Milestones
1. Hub plus signed reports from 2 devices (LookyAI VMs as test devices).
2. Admin console overview, usage and cost.
3. Policies and alerts; roles and audit log.
4. Thin-client window plus a VDI multi-session test.
5. DPIA template, notice text, pilot with one department.
