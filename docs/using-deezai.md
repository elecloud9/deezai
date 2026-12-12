<!-- Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. -->
# What DeezAI is and how to use it

A short guide for colleagues, lecturers and testers who have been sent a link or a copy. About 15 minutes; no
technical background needed.

---

## 1. What it is

**DeezAI is an AI awareness app.** AI is now built into the computers we use every day: assistants, agents that act
on their own, apps that can see the screen, models that run locally, and programs that quietly send data to cloud AI
services. Most people cannot see any of this. DeezAI shows it, in plain English:

- **What AI is on this device?** Programs, local model servers and the cloud AIs they talk to.
- **What is it talking to?** Connections, by service and country, without reading any content.
- **Is anything probing me?** Harmless "tripwires" note anything that knocks, and ask AI agents to identify themselves.
- **What is it taking?** Which kinds of folders AI programs read, and how much.

It runs on the computer it is installed on, keeps its findings there, and never blocks or attacks anything. The only
action it takes is **Freeze**, which pauses an AI program on your own computer when you press it (and **Unfreeze**
undoes it).

**Around that core are the labs.** AI does not live on its own: it sits on chips, headsets, small boards, home and
industrial networks, and it is attacked and defended like any other technology. The **Security lab** and **Hardware
lab** are the author's personal investigations into that wider field (XR headsets, AI chips, Raspberry Pi and
Node-RED, IoT and industrial control, firewalls and home labs, pentest hardware, encryption, Active Directory with
Bash, capture-the-flag practice), shared so that others can learn from them and comment. They are reference and
learning material, not professional advice, and nothing in them scans or changes anything.

> DeezAI is an early-stage personal project. It is provided as is, for testing and feedback.

---

## 2. Getting in

You will have one of two things:

| You were sent | Do this |
| --- | --- |
| **A web link** (for example `https://deezai.…`) | Open it in Chrome, Edge, Firefox or Safari. Sign in with the username and PIN you were given. The first time, your browser may ask you to trust the site's certificate if it is on a private network: the person who sent the link will tell you. |
| **The code** (GitHub access) | Follow [install-deezai.html](install-deezai.html) (Windows, macOS, Linux) or [install-windows-laptop.md](install-windows-laptop.md). Then `python deezai.py --ui` and create your own owner account. |

**Your account has a role:**

- **viewer**: look at everything, change nothing. Most reviewers get this.
- **user**: use every feature; the Security lab only if the owner allows it.
- **owner**: everything, and managing accounts.

You can change your PIN from the sign-in page. Five wrong tries pause sign-in for 5 minutes.

**Important when using a shared (hosted) copy:** DeezAI watches the computer it runs on. On a shared server, the
Dashboard shows the *server's* AI, not your laptop's. To see your own computer, install your own copy. The labs and
learning pages are the same either way.

---

## 3. A ten-minute tour

The bar across the top of every page has three buttons: **Dashboard**, **Security lab** and **Hardware lab**. The one
you are on lights up; each **▾** opens a menu of its sections. **Ctrl+K** searches everything.

1. **Dashboard → Overview.** Today's findings sorted into **Needs a look**, **Worth knowing** and **For info**. Click
   any finding for a plain-English explanation and what you could do.
2. **Dashboard → AI on this device** and **AI agents.** Each agent is **Active**, **Sleeping** or **In stasis**.
3. **Dashboard → Holding area → Practise Freeze safely.** Try the one action DeezAI can take, on a harmless test
   program.
4. **Dashboard → Is DeezAI safe?** DeezAI reads its own code and shows every program it runs and every network part it
   has. A good place to start if you are sceptical.
5. **Hardware lab → How IoT and ICS get hacked.** Who, what, why, where, when and how, with real incidents and a
   ten-minute home check.
6. **Hardware lab → Compute silicon.** Which AI models fit on which GPU or NPU, and how fast they write.
7. **Hardware lab → Node-RED** and **Proxmox lab.** Build a dashboard on a Raspberry Pi; build a small home lab.
8. **Security lab → CTF corner.** People and scams awareness, a locked-down Sandbox, pentest hardware and how to
   spot it, Red/blue/SOC with Wazuh. (Viewers can read it; the Sandbox needs a user account.)
9. **Code editors → Bash course.** From a first script to an Active Directory-style organisation: users, groups,
   logon hours, backups and a tested restore, with **Try it in the Sandbox**.
10. **Cryptography.** Key sizes in plain terms (RSA-4096, P-384, SHA-384, post-quantum ML-KEM and ML-DSA) and when the
    standards retire the older ones. Paste a *public* key to check it (never a private key).
11. **Reading list** (the spider web at the bottom left of the dashboard, or Dashboard → Reading list). Save links to
    articles, recipes and manuals into up to 8 slats. Slats with something in them drop open like a venetian blind;
    drag an article onto another slat to move it. Tick **Also save a clean offline copy** (with Online lookups on) to
    read it later with no internet and no adverts, with a reference for citing it and a ✨ Summarise button. Mark it read, then **Keep** it or **Remove** it (the bin empties
    after 30 days). Upload PDF manuals with **📄 Upload a PDF manual**; bring in your Chrome bookmarks, or export everything, under **Import and export**; and, if you like, collect your RSS feeds once a week into a tray to sift. Send links from your phone with the Share button: see [reading-list.md](reading-list.md). Your list is yours alone and lives in your own data folder, so DeezAI updates never touch it.

Want the browser's bars out of the way? **⏻ › Full screen** (or Alt+Shift+F) fills the screen; Esc leaves it. Browsers drop full
screen when you open another page, so DeezAI shows a small "Tap to return to full screen" at the top of the next one. For
full screen that stays put, press **F11** (Windows and Linux) or Ctrl+Cmd+F (Mac), or install DeezAI as an app from your
browser's menu, which has no bars at all. iPhone Safari cannot hide its bars from a page; use Add to Home Screen.

Away for a few minutes? DeezAI's screensaver is a game of tennis from the old days: join in with W/S or the arrow
keys, or press Esc to come back (Alt+Shift+T, or ⏻ › Screensaver in the bottom bar, starts it any time; turn it on or off,
or change the wait, from ⏻ or the game's own bar). It is not a lock: anyone can press Esc to come back. Scroll on the game, or press M, to choose how to play: **A** automatic (the machine
plays itself), **L** or **R** one player on that side against the machine, or **2** two players (left W/S, right ↑/↓).

Busy screen? The **Tidy** button (bottom right, above ⋯) docks the web and the AI dial in a column and folds the long
sections; press it again to put everything back.

**The AI dial and news web on every page.** On every page except the dashboard you will see a faded DeezAI logo on the right
edge, just above the helper. Its colour matches the lab you are in (red in the Security lab, green in the Hardware lab, teal
elsewhere). Press it and the same two floating widgets as on the dashboard come onto the page: the AI dial and the Reading list
news web. Drag them anywhere, press − to shrink one to its small icon and the icon to open it again. They remember their place,
so one you moved on one page is in the same place on the next. They are on one page at a time: go to another page and they stay
behind until you press that page's logo. Press the logo again to hide them."

Use some windows a lot? Press **☆** at the top right of any window (beside ⧉) to make it a favourite. The window, its
tab and its button in the lab menus get small gold stars, and **★** in the bottom bar (next to Screenshot and Airplane
mode) lists your favourites to jump straight to them. It can also add the whole page. Favourites are kept in this
browser only.

---

## 4. What DeezAI will and will not do

| It will | It will not |
| --- | --- |
| Record program names, addresses and amounts | Read messages, web pages, files or keystrokes |
| Keep findings on the computer it runs on | Send findings anywhere (online lookups are off until switched on) |
| Ask before anything touches your network, and only on a remembered home network | Scan university, work or public networks |
| Pause an AI program when *you* press Freeze | Block, delete or attack anything |
| Explain attacks and defences so you can recognise them | Provide attack code, payloads or shopping links |

---

## 5. Giving feedback

Your comments are the point of sharing it. Anything helps: what was confusing, what was wrong, what was missing,
what you would use in teaching.

- **Easiest:** reply to the email or Teams message you were sent.
- **On GitHub** (if you have access): **Issues → New issue → Suggestion** or **Problem**. See
  [CONTRIBUTING.md](../CONTRIBUTING.md).
- Useful to include: which page, what you expected, what happened, your browser.
- Please do not include personal data, passwords, keys, or screenshots that show them.

Thank you for taking a look.
