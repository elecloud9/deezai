# Changelog

All notable changes to DeezAI. Dates are UK time.

## Unreleased

### Added
- **Contact the maker**: an email address on the Is DeezAI safe? page, linked from the dashboard.
- **Code tutorials lab**: a new top button with ultraviolet speckles opens all seven tutorials on their own page, folded away on first look. Code editors is back to just the editors and agent managers. Old links still work (#118).
- **Text size slider** in the ⏻ menu (90% to 150%): the page reflows to fit your screen, and the bars stay the same. Every page was checked at four sizes and four widths (#118).
- **Hide the top menu** (▴, then the ▾ Menu tab or Alt+Shift+B to bring it back), and **hide the tutorials' left menu** (#118).
- A tutorial in its own window shows only "← Code tutorials" (#118).
- **Cabinets and racks** in the Hardware lab: rack units (1U, 2U, 5U…), 19-inch sizes, wall and floor cabinets, everything that goes in one (switches, routers, servers, KVM, console servers, serial-to-network converters, media converters, radio and satellite units, a time server, PDUs, UPS, ATS), dual A and B power, planning, security, makers such as Rittal, and a drawn 42U example. 21 rack words in the Index (#122).
- **AI security tutorial (LabMate)**: on the Code editors page, nine levels in Python with models on your own computer (Ollama): talk to a model, reliable JSON answers, your notes as knowledge (RAG), tools and agents, agents working together and over MCP, prompt injection attacked and defended, guard rails, sandboxes for model-written code and for the whole agent, training a tiny model from scratch (with data poisoning), and fine-tuning a small model with LoRA. Linked from the Dashboard's AI panels, the Hardware lab, the Security lab and the agent-in-a-box guide. Its code is in the Index, which also gains 25 AI words (#116).
- **JavaScript security tutorial**: on the Code editors page, learn JavaScript on Windows with VS Code and Node.js by building a password and link checker: password rules, lockouts, common and reused passwords, safe random passphrases, who can reach which folder, and spotting risky links without opening them. No packages needed. Its code is in the Index, and it opens in its own window (#73).
- **C# security tutorial**: on the Code editors page, learn C# on Windows with VS Code and .NET 10 by building LogonCheck: plan it with object-oriented analysis and a class diagram, then classes, lists and dictionaries, a family of alerts, safe file reading and safe password storage, spotting password guessing and odd-hour sign-ins in a made-up log. Its code is in the Index, and it opens in its own window (#73).
- **SCADA and ladder logic tutorial**: how PLCs, operator screens and SCADA work and how to defend them, with live traffic-light and water-tank demos, ladder rungs that light up, the main and control circuits, PLC makers, and a lab of throwaway VMs (OpenPLC, Node-RED, a monitor) for segmentation, hardening and an incident drill (#112).
- **Charts and plots in the Index**: a new section with guides to the charts data mining uses (bar, line, scatter, histogram, box plot, heat map, pie, network graph): when to use each, how to read it, how it can mislead, a drawn example with made-up security data, and how to make it in Python or Excel (#100).
- **A learning menu on Code editors**: a left margin with every tutorial and how many steps you have done, the parts of the one you are in, what is coming next and the tools; buttons at the top on narrow screens (#108).
- **Connectors and cables**: 50 plugs and sockets (USB-A, B and C, RJ45, RJ11, fibre, coax, HDMI, VGA, serial, kettle leads, the UK plug and more), each with a drawing, what it's for, its plug and socket, what it carries and a safety or security note; in the Hardware lab and in the Index (#110).
- **The Index opens at once**: its data is ready when DeezAI starts, and Chrome and Edge get the page ready while your mouse rests on the Index button. The **AI helper** is now on the Index too (#102).
- **Units in the Index and a Power supplies section**: volts, amps, ohms, watts, coulombs and more in plain words with formulas; and in the Hardware lab, what phones, laptops, PCs and lab boards need (USB-C Power Delivery up to 240 W, ATX rails, Raspberry Pi), Power over Ethernet, and how to find a power fault safely from the outside (#106).
- **Python security tutorial**: on the Code editors page, learn Python on Windows with VS Code by building LabWatch: read a log for suspicious requests, notice changed files with SHA-256, keep secrets safe and write safe CSV and HTML reports, checking only your own lab. Its code is in the Index, and it opens in its own window (#73).
- **The Index is filled**: the wheel's Glossary (about 140 plain-English meanings), Code snippets (every Bash tutorial block and every command in the lab guides, with Copy), Diagrams (every chart DeezAI shows, plus 13 diagram guides for UML visual modelling and design analysis, each with an example and Mermaid text for draw.io) and Examples sections now have entries. Search also finds words inside code. Both helpers have **Look it up in the Index**. **⧉ Own window** opens any entry (diagram guides fully open and larger), or the whole list, in a window of its own, and a Bash snippet can open the whole Bash tutorial in its own window (#90).
- **Speckled lab bar**: tiny yellow speckles on the top menu buttons (Dashboard, Security lab, Hardware lab, Index), in dark and light (#94).
- **Clear this list**: one press in the Needs a look, Worth knowing or For info list sets every finding there aside for 30 days. Nothing is deleted: they wait in Acknowledgement history, where Take back returns any of them (#78).
- **Bokeh background**: the small speckles are replaced by a still background of soft, glowing, blurred ovals like out-of-focus lights: bright on the dark theme, a gentle pastel on the light one. It is on every page; the lab tabs, the lab bar and the helper button have matching glows in their own colours. It does not move and is left out when printing (#52).
- **Act on many findings at once**: tick findings in the Needs a look, Worth knowing and For info lists (or Select all), then acknowledge them together with one reason and date, keep watching them, check how often each came back and why, or save a CSV log. Nothing on the computer is changed.
- **Bouncing logo behind sign-in**: the DeezAI logo drifts and bounces around behind the sign-in box, which is slightly frosted so it glows through. It is only decoration, and it stays still if your device is set to reduce motion (#54).
- **AI dial and news web on every page**: a faded DeezAI logo on the right edge of every page (just above the helper), in the colour of the lab you are in. Press it and the same floating AI dial and Reading list news web as on the dashboard come onto that page: drag them, shrink them to their icons, open them again, exactly as there, and they keep their place from page to page. They are on one page at a time; press the logo on another page to bring them there, and press it again to hide them (#57).
- **Opens full screen as a program**: starting `DeezAI.exe` by double-click (or `--ui --window`) opens the dashboard in its own full-screen window with no browser header (Chrome or Edge; F11 leaves). Without them it opens the normal browser. The sign-in page also suggests F11 for full screen while the browser bars show (#60).
- **Index**: a new Index lab and page. A dark obsidian sphere with stars inside, cut into slices, with a small solar system standing in each slice, pictures of galaxies inside the glass and real-looking planets made from the owner's own artwork, long lists that fold away (the inspected slice lights up and going inside opens a smaller sphere with that section's own slices), an A to Z list and a vertical rolodex, all in alphabetical order, (subject, word, query) lead to where things are in DeezAI and to every web link from every page. Built only from DeezAI's own pages and guides; the Security lab stays hidden until unlocked. It sits on a still night sky in the colours of the solar system and draws its circles in soft traditional Japanese colours from a new colour book. A main section opens a smaller sphere of its sub-menus, and a sub-menu opens as a solar system whose planets are its sub-sub menus, one planet on each ring, each solar system with its own sun colour, orbit size, tilt and mix of planets (27 planets cut from the owner's artwork), with a name card for each down both sides, joined by thin lines, so the names never run over each other. The sphere fills the screen with the night sky's stars behind it, and picking a slice opens its sub-menus on the sphere itself (a sub-menu opens the solar system of its sub-sub menus). The sphere moves off centre to make room for that menu, a full slightly see-through circle shows the whole sphere, and pointing at a menu item lights its planet. The slices list, A to Z and web links start folded away under the sphere; the rolodex, the plain direct way to search, stays open. Diagrams, pictures and videos join the types later (#62).
- **Full screen**: ⏻ › Full screen (or Alt+Shift+F) hides the browser's bars; Esc leaves. After opening another page a small pill offers to go back in with one tap. Where the browser cannot (iPhone Safari) it says so.
- **DashAI and DashMYi**: the dashboard is split in two. A switch under the verdict shows DashAI (the AI on this computer) or DashMYi (everything else); it remembers your choice and Alt+Shift+M flips it. Links to a window in the other half switch to it (#74).
- **Letter wheel and search in the Index**: inside the sphere, in place of the galaxy picture, a wheel with a spoke for each letter A to Z and a small galaxy at its hub. Scroll over the sphere or use the up and down arrow keys to turn it (or type a letter, or click one); the letter at the top lists everything filed under it beside the sphere. A search box above the sphere finds anything in the Index on the page itself. The rolodex panel below the sphere is gone (#71).

### Changed
- **The Dashboard's four boxes** (Needs a look, Worth knowing, For info, Acknowledged) now share the card's whole width evenly under the verdict, so their words fit (#120).
- **Lab bar speckles in four colours**: Dashboard yellow, Security lab red, Hardware lab green, Index purple (#104).
- Web links are no longer in the Index button's drop-down; they are in the wheel (#118).
- **Quieter design, step 1**: a plain lab bar with one clear active tab; one solid main action per page and quiet secondary buttons; one ⋯ menu per window instead of four corner icons; room for the bottom bar. On the Dashboard, Check now sits beside the last check, Download data and Make a report are under More ▾, the four counters look alike, and on wide screens the AI dial and news web snap full size to the right beside a slim rail with show/hide buttons, never over the cards. The side menu has Workspace and Explore headings, with sub-pages indented left behind a ⌄ (#88, from the Figma side panels).
- **The Index is now one full-screen wheel** (from the Figma "Index-wheel" prototype, in the night-sky look): a wedge for each letter, then a wheel of sections for the letter (Glossary, Diagrams, Code snippets, Web links, Examples, All entries), with search in the middle. The sphere and the lists under it are gone (#86).
- The Holding area is in DashAI, with the rest of the AI information (#82).
- Every long window can now be folded: the Code editors, agent managers, "What DeezAI's own code can do" and the temperature and core windows get Show all / Fold it away, and the Bash tutorial, the organisation builder (parts D and E) and Analyse data get **Fold away / Open** on their title line (#84).
- The findings list (Needs a look, Worth knowing, For info) has a clear ✕ Close button, closes with a click outside it, dims the page behind, and its "Select findings" bar is no longer white in dark mode (#76).
- The words in the lab bar's drop-down lists (Hardware lab, Security lab and the rest) are centred (#67).
- The small labels under Hardware lab and VMs, containers & cloud in the Dashboard's side menu (Node-RED, Firewall lab, Proxmox lab and the rest) sit hard right in the margin, with their stripe on the right (#69).
- The yellow plus dot on the shrunk news web and the shrunk AI dial is lighter and more see-through, so it sits more quietly on the icon (#56).

### Removed
- **Phone apps parked**: the Android app and its APK build are off main and kept whole on the `android-app` branch; no Android or iOS work for now. The Reading list's phone sharing in the browser still works (#97).

### Fixed
- **Every list now clears, and stays clear**: Clear this list puts findings away for good instead of moving them to Acknowledged (and Clear on Acknowledged no longer sends them back to Worth knowing). They stay in Acknowledgement history and come back in 30 days or if they get worse. For info always offers Clear, even when a long Worth knowing list crowded its findings off the page. Programs that open random ports, such as Spotify, now give one finding instead of one per port (#124).
- **Clear this list clears everything in it**: with more than 200 findings today, Worth knowing (and the other lists) only cleared the ones on screen; now the whole list clears. Findings with very long titles clear too. Acknowledged has its own Clear this list, which takes the acknowledgements back (#120).
- **Clear this list in Worth knowing**: the records the holding area writes when you press Freeze or Keep ("frozen by you") were left behind, and when they were the only ones the Clear button did not show. Now only a program still waiting for your decision stays in the holding area's hands (#91).

## 1.2.1 (9 December 2026)

Release notes: [docs/release-notes/v1.2.1.md](docs/release-notes/v1.2.1.md).

### Added
- Favourites: ☆ beside a window's pop-out button stars it; the window, its tab and its lab-menu button light up with small stars in the Dashboard button's gold, names still readable. ★ in the bottom bar opens the Favourites menu (open, remove, add this page). Kept in this browser only.
- **Tennis screensaver**: after 5 minutes without use (change it, or turn it off, from the game's own bar), an old-style tennis game in CRT green with yellow bats and ball plays itself. Join either side with W/S, the arrow keys, or by dragging; Esc to go back. Alt+Shift+T starts it straight away.
- **Screensaver from the ⏻ button, with players**: ⏻ in the bottom bar now opens a small menu: start the tennis screensaver (handy for showing it off), switch it starting by itself on or off and choose the wait, or sign out. In the game, scroll (or press M, or Players) to choose how to play: A automatic, L one player on the left, R one player on the right, 2 two players (left W/S, right ↑/↓).

### Fixed
- The page numbers under the side menu (1 to 4) are solid with orange numbers, so the speckled background no longer hides one (the 4 when page 3 is open).
- On a phone the bottom bar wraps onto two rows instead of running under the helper button.
- The Android release APK installs even when the signing secrets aren't set: it falls back to the build's debug key instead of being unsigned, which Android refuses.
- The AI dial no longer jumps towards the middle of the screen when you come back to the dashboard from another page (Hardware lab, Security lab and so on), shrunk or tidied.

## 1.2.0 (8 December 2026)

Release notes: [docs/release-notes/v1.2.0.md](docs/release-notes/v1.2.0.md).

### Added
- **Reading list** (`/reading`): save links to articles, recipes and manuals into 6 to 8 category slats per account. Empty slats stay a thin bar and filled ones drop open like a venetian blind. Drag articles between slats (a closed slat opens on hover), drag or arrow-key slats to reorder, Move to for people who cannot drag, select several to move, mark read, keep or remove. Removed items wait 30 days in a bin. Stored in your own data folder (not the app folder) with backed-up upgrades, so DeezAI updates never touch it. Only http/https links; nothing is fetched from the web yet.
- **News web** on the dashboard: a spider web built like the AI dial (256 px open, 64 px shrunk), one spoke per slat with unread articles as dew drops. Starts shrunk at the bottom left; the hub opens the Reading list and a spoke opens that slat.
- **Offline copies without adverts**: save a clean copy of an article (words and pictures only) to read with no internet, in a new Reader view with text size, reading time and a ready-made reference (OSCOLA style) for citing it. Fetched once, only when you ask and Online lookups is on, without your browser's sign-ins, never from a private address; paywalled pages keep just the link. Built with Python's standard library only.
- **Manuals and instructions (PDF)**: upload a PDF on the Reading list, share one from an Android app, or save a link that turns out to be a PDF. Kept in your data folder (in Manuals unless you choose), opened in your browser, searchable with `pypdf` (now in requirements.txt), up to 50 MB.
- **Summaries with a reference**: ✨ Summarise in the reader (and for PDF manuals) asks the helper for 3 to 5 key points from your saved copy, each with the paragraph it came from, labelled with which AI wrote it; Copy summary with reference for quoting or citing. Local model by default.
- **Share from your phone or tablet**: on Android, install DeezAI from Chrome and pick **DeezAI** in the Share menu (needs HTTPS hosting); on iPhone and iPad, a **Send to DeezAI** Shortcut with a personal phone token (shown once, stored hashed, revocable, 30 links a minute). Links shared while DeezAI can't be reached wait on the phone and are added when you are home. Guide: [docs/reading-list.md](docs/reading-list.md).
- **Phone app sync** (for the DeezAI Android app): app tokens that can also read your list, and `/api/sync/*` to fetch changes since the last sync, saved copies, pictures and PDFs, and send back read/kept/removed/moved. Shortcut tokens stay add-only.
- **DeezAI Android app** (`android/`): your Reading list on the phone, readable anywhere, synced with DeezAI at home over your own network: blinds, search, offline articles and PDFs, Keep/Remove, Share › DeezAI. Built by GitHub and attached to each release as an APK.
- **Import and export**: bring in your Chrome bookmarks (folders become tags), export your whole reading list as a ZIP and import it again, and download any slat as one readable page. The data export gains an off-by-default Reading list group.
- **Weekly news sift** (optional, off by default): add RSS feeds or import them from Inoreader (OPML); once a week DeezAI collects the headlines into one tray to Keep or Skip. No notifications, just a small spider on the dashboard web while a sift is waiting.
- **Tidy button** (bottom right, above ⋯): shrinks the Reading list web and the AI dial and docks them in a column above the quick-action buttons, and folds every section that can fold. Press again to put everything back.

### Changed
- Side menu and main screen: extra-large speckles in a contrasting colour behind the margin, the main screen and the function cube (navy and teal in light mode; yellow, cyan and white in dark). The menu buttons are solid and hide the big speckles, keeping their own small light-blue flecks; the helper links keep their pink.
- The small section labels in the side menu (Node-RED, Firewall lab, …) start at the tabs' left edge and are only as wide as their words plus a tenth.
- `pypdf` added to requirements.txt (searching PDF manuals).

## 1.1.1 (8 December 2026)

Release notes: [docs/release-notes/v1.1.1.md](docs/release-notes/v1.1.1.md).

### Fixed
- The AI dial on the dashboard was empty in 1.1.0, and the AI models and learning lists below it did not fill in: the page stopped at the Security lab counter that left the side menu. A test now checks every element a page looks up exists.
- The dial's legend now runs smoothly around the outside of the rim, and hides when the dial is shrunk to the logo.

## 1.1.0 (7 December 2026)

Release notes: [docs/release-notes/v1.1.0.md](docs/release-notes/v1.1.0.md).

### Added
- Airplane mode button in the Activity bar on every page (with `GET /api/airplane` for its state); bigger screenshot camera.
- VMs, containers & cloud page (`/cloud`), with tabs for virtual machines and ISOs, a hands-on containers (Docker and Podman) tutorial with an "AI agent in a box" section that tries OpenClaw safely and a cloud computing tutorial (a private cloud on Proxmox, IaaS/PaaS/SaaS, public cloud safely). Every VM program, ISO download and the Proxmox lab are now in one place; the CTF corner and Hardware lab link to it, and Kali stays in the CTF corner.
- Check for a new version (Is DeezAI safe? page), only when you press it and Online lookups is on; the dashboard then shows "New version available". DeezAI still never updates or downloads anything itself.
- `Start DeezAI.bat`: double-click start on Windows. Uses `DeezAI.exe` if it is beside it or in Downloads, otherwise installs Python if needed and sets DeezAI up on first run; always opens the dashboard.

### Fixed
- Release notes links (licence, install guide, how-to) gave 404 on the GitHub Releases page because they were relative; they are now full links.

### Changed
- The lab bar stays at the top while you scroll, with thinner tabs and a bright menu arrow; menus stand out. Sticky tabs and side menus sit under it.
- Dashboard side menu: no Dashboard or Security lab links (they are in the lab bar), words centred, light blue speckles. Verdict counts centred; Acknowledged shows as a light red radar-style ACK. The dial legend follows the dial's curve.
- Security lab menu: In this lab, Learn and practise and Your data in three shades of eggshell; the Dashboard button at the bottom is gone (it is in the lab bar).
- Releases: only the newest 5 are kept. Publishing a release deletes older releases and their tags (drafts are left alone).
- Install notes (README, `docs/install-deezai.html`, `docs/install-windows-laptop.md`) lead with the double-click start on Windows, and say what to do if `DeezAI.exe` shows only a text report.
- CI: one check named `test` that passes only when all four test runs pass, for branch protection.

## 1.0.0 (7 December 2026): first public release

First public release, free for personal, study and research use under the PolyForm Noncommercial License 1.0.0.
Release notes: [docs/release-notes/v1.0.0.md](docs/release-notes/v1.0.0.md).

### Added
- Dashboard: AI programs and agents, tripwires and message board, holding area with Freeze, what AI programs take,
  usage meter, free and paid AI, what's normal, cookies and site permissions, permissions log, Is DeezAI safe?
- Acknowledging findings ("I know about this") with a reason, a review date and a full history.
- The helper on every page: a map of DeezAI's pages, answers from every page and lab guide, Go to buttons, one shared
  conversation across windows, a full-window view; "who are you?" answered from the settings.
- Free helper set-up with one button (Ollama and a small model sized to the computer); specialists for the dashboard,
  Security lab and Hardware lab; optional Cisco Foundation-sec-8B for the Security helper; cloud AI with your own key
  (Claude, Gemini, ChatGPT, Grok) under More options, with step-by-step key guides and plain-English errors.
- Hardware lab: XR, compute silicon and AI limits, Raspberry Pi and HATs, Node-RED, IoT and ICS hacking, ICS and PLCs,
  Proxmox lab and clustering, firewall lab, small models and guard rails, pentest hardware field guide.
- Security lab: security tools, CVE watch, OWASP Top 10 for LLMs, security analytics, CTF corner and Sandbox,
  red/blue/SOC with Wazuh, Kali and VMs.
- Learning pages: code editors and a Bash course to an Active Directory-style organisation with a Sandbox;
  cryptography and post-quantum key sizes with a public-key checker; data lab.
- Accounts and roles (owner, user, viewer); hosted mode; host scripts for Linux (with Node-RED and Caddy) and Windows.
- Lab bar on every page, light/dark on every page, a movable Activity bar, online lookups switch in the top bar.

### Removed
- Mistral as a helper choice (its free plan would not answer API calls). DeezAI still notices Mistral traffic.
