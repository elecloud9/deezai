# Your next steps (the ones only you can do)

Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.

Everything else on the list is being built in the repo. These steps need your accounts, your computer or your money.

## 1. Test LookyAI on your Windows PC
1. Open `docs/install-lookyai-windows.html` (or the published "LookyAI lab on Windows" page) and follow steps 1–10.
2. If anything shows red text, copy the **whole** message and send it to Claude in the DeezAI project. Mention the step number and whether you chose VirtualBox or Hyper-V.
3. Success looks like **ON TRACK** at step 9, and DemoAgent on the dashboard's message board.

## 2. Publish the CV showcase (public, no code)
1. On GitHub: **New repository** → name `deezai-showcase` → **Public** → leave it empty (no README).
2. Upload the contents of `deezai-showcase.zip`, or the `showcase/` folder plus `docs/media/DeezAI_promo.mp4` into `media/`. Use **Add file → Upload files**, then commit.
3. **Pin** it on your GitHub profile (Profile → Customize your pins).
4. On your CV, write it as: *DeezAI: an AI awareness app (Python, cryptography, web UI, Figma) · github.com/elecloud9/deezai-showcase*.
5. The main repository is public from v1.0 (free for personal, study and research use), so the showcase can link to github.com/elecloud9/deezai.
6. Before publishing, check the screenshots show nothing personal. They show the demo machine names ("vm", "my-laptop") and private test addresses (192.168.56.x, 172.30.0.x), which are safe.

## 3. Rename the repo to `deezai` (part of the v1.0 launch: see docs/launch.md)
1. GitHub → `ai-watch` → **Settings → General → Repository name** → `deezai` → **Rename**. GitHub redirects the old address.
2. The docs already use the new name. On each computer: `git remote set-url origin https://github.com/elecloud9/deezai.git`.

## 4. Music or voice-over for YouTube
- **Music:** in YouTube Studio → your video → **Editor → Audio**, pick a track from the free Audio Library. It's licence-cleared for YouTube.
- **Voice-over:** record about 50 seconds on your phone. Script suggestion: *"AI is on every device now. Some of it acts on its own. DeezAI shows you what AI is here, what it talks to, and whether anything is probing you, in plain English. Here a pretend AI agent probes a test machine. DeezAI spots it, asks it to identify itself and holds it for review. Awareness, not control. DeezAI."* Send the recording to Claude to mix it under the video.
- **LinkedIn:** upload the square or vertical version. Most people watch muted, so the on-screen words carry the story.

## 5. Trade mark "DeezAI" (UK)
*General information, not legal advice.*
1. Search first: GOV.UK → **"Search for a trade mark"** (UK IPO). Look for DeezAI and close variants (Deez AI, DeesAI) in classes 9 and 42.
2. Apply online: GOV.UK → **"Apply to register a trade mark"**. Online filing costs £205 for one class plus £60 per extra class.
   - Class 9: downloadable software.
   - Class 42: software as a service, IT security consultancy.
3. Consider filing **LookyAI** as well later, if you will show it publicly.
4. A trade mark attorney can do the search and filing if you'd rather; many offer a free first call.

## 6. Domain name
1. Check `deezai.com`, `deezai.co.uk`, `deezai.app` and `deezai.ai` at any registrar (Cloudflare, Namecheap, 123-reg, Porkbun).
2. Buy the best one you can get and keep it on auto-renew. Turn on WHOIS privacy.
3. Buy it **after** the trade mark search, in case the search changes the name.

## 7. Website hosting with a real sign-up form
The website design is on the "DeezAI website" canvas. Simple, low-cost options:
- **GitHub Pages** (free) for the site, plus a form service for sign-ups (for example Tally, Google Forms or Formspree). Emails are kept by the form service; link it from the "Notify me" button.
- **Netlify** or **Cloudflare Pages** (free tiers) with their built-in forms. Connect your domain in their settings.
- **Before collecting any email addresses:** add a short privacy notice (what you collect, why, how long, how to be removed). Under UK GDPR, a sign-up list is personal data. Only email people about DeezAI.

Tell Claude which host you pick, and it will export the site and wire up the form.
