<!-- Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. -->
# Reading list: sending links from your phone or tablet

Your phone sends links to DeezAI on your own computer, over your home Wi-Fi. Nothing goes through an outside service,
and each person's links go into their own list.

## What you need first

| | Android (Share menu) | iPhone and iPad (Shortcut) |
| --- | --- | --- |
| DeezAI hosted on your network | Yes, **with HTTPS**: way B in [hosting.md](hosting.md) (`host-linux.sh --lan`, Caddy) | Yes: way B (HTTPS), or a Windows PC with `host-windows.ps1` (plain HTTP with a network key) |
| The phone trusts DeezAI's certificate | Yes (once per phone, below) | Only with HTTPS (once per phone, below) |
| An account | Sign in on the phone once | A phone token, made on the Reading list page |

Android only offers "Install app" and the Share menu entry for pages served over HTTPS. That is a rule of the phone, not
of DeezAI. A Windows PC shared with `host-windows.ps1` uses plain HTTP, so on Android use the Reading list page's
**Save a link** box instead, or host DeezAI on a Raspberry Pi or VM with way B.

## Trust DeezAI's certificate (HTTPS only, once per phone)

On a home network Caddy makes its own certificate. Copy Caddy's root certificate from the server
(`/var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt`) to the phone, then:

- **Android:** Settings › Security and privacy › More security settings › Encryption and credentials ›
  Install a certificate › CA certificate. Choose `root.crt`. (Menus differ a little between makers; search Settings for
  "certificate".)
- **iPhone and iPad:** open `root.crt` (AirDrop or email it to yourself) › Settings › Profile Downloaded › Install. Then
  Settings › General › About › Certificate Trust Settings › turn on full trust for the Caddy root.

Only install the certificate from your own DeezAI server.

## Android: Share › DeezAI

1. On the phone, open your DeezAI address (for example `https://my-pi.local/reading`) in Chrome and sign in.
2. Chrome menu ⋮ › **Add to Home screen** or **Install app**.
3. In Google News, Chrome or any app, tap **Share** › **DeezAI**. Pick a slat, leave **Also save a clean offline copy**
   ticked if you want it, and tap **Save**.
4. PDFs too: in Files, Drive or a downloads list, share a PDF › **DeezAI**. It goes into **Manuals** unless you choose.

If DeezAI can't be reached (you are out, or the computer is asleep), the phone keeps the link and says so. It is added
the next time you open the Reading list on your home Wi-Fi.

## iPhone and iPad: a "Send to DeezAI" shortcut

1. On your computer, open **Reading list › Phone and tablet**, type a name (for example "My iPhone") and press
   **Make a phone token**. Copy the token: it is shown only once. The box also shows the address to use.
2. On the iPhone, open **Shortcuts** › **+** and name it **Send to DeezAI**.
3. Tap the **ⓘ** (details) button › turn on **Show in Share Sheet**. Under the Share Sheet types, keep **URLs** and
   **Safari web pages**.
4. Add **Get URLs from Input** (input: Shortcut Input).
5. Add **Get Contents of URL**:
   - URL: the address from step 1, for example `https://my-pi.local/api/clip` (from a Windows PC it ends in `?k=` and
     your network key).
   - Method: **POST**.
   - Headers: `Authorization` = `Bearer ` followed by your token (one space after Bearer).
   - Request Body: **JSON**, with
     - `url` (Text) = the **URLs** from step 4
     - `copy` (Boolean) = true, for a clean offline copy (needs Online lookups on at home)
     - `category` (Text) = a slat name such as `News` (optional; leave it out for Unsorted)
6. Add **Get Dictionary Value**: key `message` from **Contents of URL**, then **Show Notification** with it.
7. In Safari, Google News or any app, tap **Share** › **Send to DeezAI**.

A token saves links into your account only; it cannot read your list or anything else in DeezAI. Each token can send
30 links a minute. Lost the phone? Press **Revoke** next to its token.

## The DeezAI app (Android)

The app keeps your articles, recipes and manuals on the phone, so you can read them anywhere, even with no signal.

1. **Install it.** On the phone, open DeezAI's latest release on GitHub and download **DeezAI-vX.Y.Z.apk**. Open it; Android
   asks you to allow installs from your browser or Files app once. To check it is genuine, compare its SHA-256 with the
   `.sha256` file next to it.
2. **Make an app token.** On your computer: Reading list › **Phone and tablet** › choose **DeezAI app: can also read your
   list** › **Make a phone token**. Copy it (it is shown once).
3. **Connect.** In the app, type your DeezAI address (for example `https://my-pi.local`) and paste the token. For a
   Windows-hosted DeezAI, use the `http://…?k=…` address from the Host & accounts page and tick the plain http box.
   The phone must trust DeezAI's certificate first (above).
4. **Read.** The app syncs when you open it and every few hours, on Wi-Fi only unless you change it in Settings. Tap an
   article to read it (pictures included, no adverts, links open in your browser); tap a PDF to read the manual. **Keep**,
   **Remove** and **Mark unread** are sent home on the next sync. **Share › DeezAI** in other apps saves links, even when
   you're out.
5. **Lost the phone?** Revoke its app token on the Reading list page. In the app, **Settings › Forget this DeezAI** removes
   the token and everything it downloaded.

An app token can read your whole list, so only put it in the app on your own phone. Shortcut tokens can only add links.

What the app uses (for developers): `GET /api/sync/list?since=<time>`, `GET /api/sync/article?id=`,
`GET /api/sync/file?id=&n=`, `GET /api/sync/pdf?id=`, `POST /api/sync/status` `{ids, status}` and
`POST /api/sync/move` `{ids, category}`, each with `Authorization: Bearer <app token>`.

### For the owner: signing the APK (once)

GitHub builds the APK when you publish a release. To sign it (so updates install over the old version), make a keystore
once and add it as repository secrets:

1. On your computer (Java installed): `keytool -genkeypair -v -keystore deezai.keystore -alias deezai -keyalg RSA -keysize 4096 -validity 10000`
   and choose two passwords. Keep this file and the passwords safe and private: never put them in the repo.
2. Turn it into text: `base64 -w0 deezai.keystore > deezai.keystore.txt` (on Windows PowerShell:
   `[Convert]::ToBase64String([IO.File]::ReadAllBytes("deezai.keystore")) > deezai.keystore.txt`).
3. On GitHub: repository › Settings › Secrets and variables › Actions › New repository secret, four times:
   `ANDROID_KEYSTORE_B64` (the text from step 2), `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` (`deezai`) and
   `ANDROID_KEY_PASSWORD`.

Without these secrets the release APK is signed with the build's own test (debug) key: it installs, but each new release then needs the old app uninstalled first (your saved items come back on the next sync). With the secrets, updates install over the old version.

## Staying safe

- Keep DeezAI on your home network. Never forward a port on your router to it.
- The Windows script allows DeezAI only on **Private** networks from your own subnet. Keep your home Wi-Fi set to
  Private and public Wi-Fi set to Public.
- Want to send links from anywhere? Use a private VPN such as Tailscale (see hosting.md), not port forwarding.
- Emailing links to yourself or using cloud notes works too, but it sends your reading through other companies.

## What happens to a link

DeezAI checks it is an ordinary `http` or `https` web link and saves it into the slat you chose (Unsorted if none).
Sharing the same link again moves it back to the top instead of making a copy. With **copy** on and Online lookups on,
DeezAI fetches the page once, without your browser's sign-ins, and keeps the words and pictures only.
