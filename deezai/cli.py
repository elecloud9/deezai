# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Command line entry point, one-time quick check and encrypted data set-up."""
import argparse
import datetime as dt
import os
import socket
import sys

from . import core
from .agents import agent_states, greeting, installed_agents, local_models, scan_processes
from .core import RISK, _jdump, _jload, add, col, findings, header, load_logs, now
from .devices import scan_nearby, scan_serial
from .helper import helper
from .network import scan_network, survey_lan, watch
from .online import update_whoiswho
from .reports import export_data, new_report_path, report_folder, verdict, write_report, write_spreadsheet


def once_mode(a):
    import shutil
    import tempfile
    core.LOG_DIR = tempfile.mkdtemp(prefix="deezai_logs_")
    print(col("DeezAI - one-time quick check", "B"), f"  {socket.gethostname()}  {now()}")
    print("  Nothing is installed and nothing is sent anywhere. A report is saved, then the app can remove itself.")
    ai = scan_processes()
    scan_network(ai)
    header("Agent states")
    for ag in agent_states():
        add("agents", RISK[ag["kind"]], f"{ag['name']} is {ag['state']}",
            f"kind={ag['kind']}  since {ag['since']}  PIDs {ag['pids'][:5]}")
    if a.lan:
        survey_lan(a.yes)
    if a.nearby:
        scan_nearby(assume_yes=a.yes)
    if a.watch:
        watch(a.watch, ai)

    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    dest = report_folder()
    html_path = os.path.join(dest, f"DeezAI_Quick_Report_{stamp}.html")
    write_report(html_path)
    xlsx = write_spreadsheet(os.path.join(dest, f"DeezAI_Quick_Report_{stamp}.xlsx"), load_logs(core.LOG_DIR))
    status, reason = verdict(findings)
    header("Quick report")
    print(f"  {status}: {reason}")
    print(f"  Saved:  {html_path}\n          {xlsx}")

    # Clean up: temporary logs and libraries always; the app itself only with permission
    shutil.rmtree(core.LOG_DIR, ignore_errors=True)
    if core.ONCE_TMP:
        shutil.rmtree(core.ONCE_TMP, ignore_errors=True)
    import shutil as _sh
    pkg_dir = os.path.dirname(os.path.abspath(__file__))
    target = sys.argv[0] if sys.argv[0].endswith(".pyz") else os.path.dirname(pkg_dir)
    if os.path.isdir(os.path.join(target, ".git")):
        print("  This is a development copy (git repo), so the app was not removed.")
        return
    ok = a.yes
    if not ok:
        try:
            ok = input("  Remove DeezAI from this computer now? The report stays. [y/N] ").strip().lower() in ("y", "yes")
        except EOFError:
            ok = False
    if ok:
        if target.endswith(".pyz"):
            os.remove(target)
        else:
            _sh.rmtree(pkg_dir, ignore_errors=True)
            launcher = os.path.join(target, "deezai.py")
            if os.path.exists(launcher):
                os.remove(launcher)
        print("  DeezAI has been removed. Only your report remains.")
    else:
        print(f"  DeezAI was kept at {target}")


def setup_encryption(convert=False):
    """Ask for the data passphrase (slow on purpose) and switch on encrypted data mode."""
    import getpass
    try:
        from . import secure_store as ss
    except ImportError:
        sys.exit("Encrypted data mode needs:  pip install cryptography")
    c = ss.DataCipher(core.LOG_DIR)
    if c.exists():
        for _ in range(3):
            try:
                print("Unlocking encrypted data (this takes a moment on purpose)...")
                c.unlock(getpass.getpass("Data passphrase: "))
                break
            except ValueError as e:
                print(f"  {e}")
        else:
            sys.exit("Could not unlock the data.")
    else:
        p1 = getpass.getpass("Choose a data passphrase (12+ characters): ")
        if p1 != getpass.getpass("Type it again: "):
            sys.exit("The passphrases did not match.")
        try:
            c.create(p1)
        except ValueError as e:
            sys.exit(str(e))
        print("Encrypted data mode is on. Keep the passphrase safe: without it the data cannot be read.")
    core.CIPHER = c
    if convert:
        for name in sorted(os.listdir(core.LOG_DIR)):
            p = os.path.join(core.LOG_DIR, name)
            if name.startswith("deezai_") and name.endswith(".jsonl"):
                lines = open(p, encoding="utf-8").read().splitlines()
                with open(p + ".tmp", "w", encoding="utf-8") as fh:
                    for ln in lines:
                        fh.write((ln if ln.startswith("enc1:") or not ln.strip() else c.encrypt(ln)) + "\n")
                os.replace(p + ".tmp", p)
            elif name.startswith("deezai_") and name.endswith(".log"):
                os.remove(p)        # plain-text copy of the same records
            elif name in ("holding.json", "board.json", "choices.json"):
                _jdump(p, _jload(p, {}))
        print("Existing data converted to encrypted form; plain-text copies removed.")


def main():
    ap = argparse.ArgumentParser(description="See what AI is running on, talking from, "
                                 "or probing this device and network.")
    ap.add_argument("--encrypt-data", action="store_true", help="encrypt all kept data with a passphrase (AES-256-GCM, slow scrypt)")
    ap.add_argument("--encrypt-existing", action="store_true", help="with --encrypt-data: convert existing plain logs to encrypted and remove plain copies")
    ap.add_argument("--full-mac", action="store_true", help="show full hardware (MAC) addresses in spreadsheets")
    ap.add_argument("--update-whoiswho", action="store_true", help="refresh known AI models from Hugging Face (needs --online)")
    ap.add_argument("--retention", type=int, default=90, metavar="DAYS", help="delete kept data older than this (default 90, 0 = keep)")
    ap.add_argument("--change-data-passphrase", action="store_true", help="change the encrypted-data passphrase")
    ap.add_argument("--add-tool", metavar="MATCH|LABEL|KIND", help="add an AI tool to your own list, e.g. 'superagent|SuperAgent|autonomous-agent'")
    ap.add_argument("--signatures", action="store_true", help="show where the list of known AI tools comes from")
    ap.add_argument("--online", action="store_true", help="allow online lookups on request (ISP of an address, web pages for the helper)")
    ap.add_argument("--once", action="store_true", help="one-time quick check: save a report, then remove the app")
    ap.add_argument("--lan", action="store_true", help="survey your local network and router (asks permission)")
    ap.add_argument("--serial", action="store_true", help="list devices connected by USB/serial cable (pip install pyserial)")
    ap.add_argument("--ai-content", metavar="PATH", help="check a file or folder for evidence of AI-made content (labels, AI tool traces); read-only")
    ap.add_argument("--ai-text", action="store_true", help="check text from the keyboard or a pipe for traces of AI chats")
    ap.add_argument("--notify", action="store_true", help="calm desktop notifications for 'Needs a look' only (max one per 10 minutes, quiet 22:00-07:00)")
    ap.add_argument("--install-service", action="store_true", help="start DeezAI in the background when you sign in (dashboard on this computer, notifications on)")
    ap.add_argument("--uninstall-service", action="store_true", help="stop starting DeezAI in the background")
    ap.add_argument("--service-status", action="store_true", help="is the background service installed?")
    ap.add_argument("--pair", nargs=2, metavar=("HUB_URL", "CODE"), help="pair this device with a household hub (code from the hub's dashboard)")
    ap.add_argument("--hub-send", action="store_true", help="send this check's finding titles and levels to the paired hub")
    ap.add_argument("--tracker", action="store_true", help="AI tracker: AI over time, training on this computer, and whether your data trains AI")
    ap.add_argument("--gpu", action="store_true", help="AI hardware gauge: GPU/NPU use and which programs use it (nvidia-smi first)")
    ap.add_argument("--inapp", action="store_true", help="AI inside your apps: editor and browser extensions, apps with built-in AI")
    ap.add_argument("--containers", action="store_true", help="check containers (Docker/Podman/WSL) and virtual machines")
    ap.add_argument("--ports", action="store_true", help="port safety check: what is listening and what is risky")
    ap.add_argument("--nearby", action="store_true", help="listen for nearby Bluetooth devices / AI wearables (asks permission)")
    ap.add_argument("--yes", action="store_true", help="answer yes to permission questions (only for your own network)")
    ap.add_argument("--ui", action="store_true", help="open the dashboard in your browser")
    ap.add_argument("--ui-host", default="127.0.0.1", help="dashboard address (0.0.0.0 = reachable from phone/tablet, key-protected)")
    ap.add_argument("--ui-port", type=int, default=8765)
    ap.add_argument("--public-url", metavar="URL", help="hosted behind a web server (Caddy/nginx) at this address, e.g. https://deezai.example.org (comma-separate other names or IPs it is reached by): "
                                                       "listens on 127.0.0.1 only and treats every visitor as remote")
    ap.add_argument("--ui-key", metavar="KEY", help="with --ui-host 0.0.0.0: a fixed network key (default: a new one each start). Or set DEEZAI_UI_KEY")
    ap.add_argument("--add-account", metavar="NAME", help="add a dashboard account (asks for the PIN; or DEEZAI_NEW_PIN for scripts)")
    ap.add_argument("--role", choices=("owner", "user", "viewer"), default="user", help="with --add-account: owner, user (default) or viewer")
    ap.add_argument("--lab", action="store_true", help="with --add-account: allow the Security lab (owners always may)")
    ap.add_argument("--list-accounts", action="store_true", help="list dashboard accounts and roles")
    ap.add_argument("--remove-account", metavar="NAME", help="remove a dashboard account")
    ap.add_argument("--mini", action="store_true", help="with --ui: also open the small quick-actions window")
    ap.add_argument("--window", action="store_true", help="with --ui: open the dashboard full screen with no browser header (Chrome or Edge; F11 leaves full screen). The built program does this by itself")
    ap.add_argument("--watch", type=int, metavar="SECONDS", help="keep watching, with tripwire ports")
    ap.add_argument("--report", metavar="FILE", help="also save an HTML or JSON report")
    ap.add_argument("--logdir", default="deezai_data", help="folder where the data is kept (default deezai_data)")
    ap.add_argument("--reportdir", default="deezai_reports", help="folder for spreadsheets made on request")
    ap.add_argument("--spreadsheet", action="store_true", help="also build the conclusive spreadsheet after this check")
    ap.add_argument("--export", metavar="ZIP", help="export all kept data to a zip file and stop")
    ap.add_argument("--xlsx", metavar="FILE", help="spreadsheet path (default <reportdir>/DeezAI_Report_<date>.xlsx)")
    ap.add_argument("--place", choices=["auto", "home", "away", "campus"],
                    help="auto: recognise your home router; away/campus: keep to this computer (no scans, silent tripwires)")
    ap.add_argument("--reset-signin", action="store_true", help="forget the dashboard username and PIN (the next visit sets new ones)")
    ap.add_argument("--self-check", action="store_true", help="check DeezAI itself: read its own code for risky calls and compare its files with the release manifest")
    ap.add_argument("--remember-home", action="store_true", help="treat the network you are on now as home, then stop")
    ap.add_argument("--forget-homes", action="store_true", help="stop treating any network as home, then stop")
    ap.add_argument("--no-agent-notice", action="store_true",
                    help="tripwires stay silent instead of replying with the agent notice")
    ap.add_argument("--explain", action="store_true", help="built-in helper explains the findings")
    ap.add_argument("--ask", metavar="QUESTION", help="ask the helper a question (uses a local AI model if present)")
    ap.add_argument("--summarise-only", action="store_true",
                    help="don't scan - just build the spreadsheet from the kept data")
    a = ap.parse_args()
    core.harden_process()

    core.LOG_DIR = a.logdir
    core.ONLINE = a.online
    if not a.online and core.LOG_DIR:          # the person's own last choice from the dashboard switch
        saved = core._jload(os.path.join(core.LOG_DIR, "online.json"), {})
        core.ONLINE = bool(isinstance(saved, dict) and saved.get("on"))
    core.AGENT_NOTICE = not a.no_agent_notice
    if a.update_whoiswho:
        print(update_whoiswho())
        return
    if a.once:
        once_mode(a)
        return
    core.private_dir(core.LOG_DIR)
    if a.self_check:
        from . import selfcheck
        raise SystemExit(selfcheck.main())
    if a.add_account or a.list_accounts or a.remove_account:
        from . import signin as _signin
        if a.add_account:
            pin = os.environ.get("DEEZAI_NEW_PIN")
            if not pin:
                import getpass
                pin = getpass.getpass(f"PIN or password for {a.add_account}: ")
                if getpass.getpass("Again: ") != pin:
                    print("The two did not match. Nothing changed.")
                    return
            ok, msg = _signin.add_account(a.add_account, pin, a.role, a.lab or a.role == "owner")
            print(msg)
            if not ok:
                raise SystemExit(1)
        if a.remove_account:
            print(_signin.remove_account(a.remove_account)[1])
        if a.list_accounts or a.add_account:
            for x in _signin.accounts():
                print(f"  {x['user']:<24} {x['role']:<7} {'Security lab' if x['lab'] else ''}")
        return
    if a.reset_signin:
        from . import signin as _signin
        if not a.yes and input("Forget the dashboard sign-in? Next time you open DeezAI on this computer you set a new one. [y/N] ").strip().lower() != "y":
            print("Nothing changed.")
            return
        _signin.reset()
        print("Sign-in forgotten. Open the dashboard on this computer to create a new one.")
        return
    from . import place as _place
    if a.remember_home or a.forget_homes:
        if a.forget_homes:
            _place.forget_homes()
            print("No network is treated as home now. Away rules apply everywhere when you use --place auto.")
            return
        fp = _place.fingerprint()
        print(f"This network: Wi-Fi {fp['wifi'] or '(none / cable)'}, router {fp['gateway'] or '?'}"
              + (f" ({fp['gateway_mac']})" if fp['gateway_mac'] else ""))
        if not a.yes and input("Treat it as your home network, so network features are allowed here? [y/N] ").strip().lower() != "y":
            print("Nothing changed.")
            return
        r = _place.remember_home(fp)
        print(f"Remembered '{r['label']}' as home." if r["ok"] else r["message"])
        return
    if a.place:
        where, why = _place.apply(a.place)
        if where == "away":
            print(col(f"Away mode ({why}): ", "B") + "tripwires answer only on this computer and stay silent; network scans, "
                  "router, Bluetooth and household features are off; the dashboard stays on this computer.")
            if a.ui_host not in ("127.0.0.1", "localhost"):
                print(f"  --ui-host {a.ui_host} ignored away from home: the dashboard stays on 127.0.0.1.")
                a.ui_host = "127.0.0.1"
            if a.lan or a.nearby:
                print("  --lan / --nearby skipped away from home.")
                a.lan = a.nearby = False
        else:
            print(col(f"At home ({why}): ", "B") + "all features available; each still asks before it touches your network.")
    if a.install_service or a.uninstall_service or a.service_status:
        from . import service
        if a.service_status:
            print("Background service:", service.status())
            return
        if a.install_service and not a.yes:
            if input("Start DeezAI in the background each time you sign in? It stays on this computer. [y/N] ").strip().lower() != "y":
                print("Nothing changed.")
                return
        ok, msg = service.install() if a.install_service else service.uninstall()
        print(("Done. " if ok else "Could not do that: ") + (msg or ""))
        return
    if a.notify:
        from . import notify
        notify.enable()
    if a.change_data_passphrase:
        import getpass
        from . import secure_store as ss
        ds = ss.DataCipher(core.LOG_DIR)
        if not ds.exists():
            sys.exit("Encrypted data mode is not set up here.")
        old = getpass.getpass("Current data passphrase: ")
        new = getpass.getpass("New data passphrase (12+ characters): ")
        if new != getpass.getpass("Type the new one again: "):
            sys.exit("The new passphrases did not match.")
        try:
            print("Re-wrapping the data key (this takes a moment on purpose)...")
            ds.change_passphrase(old, new)
        except ValueError as e:
            sys.exit(str(e))
        print("Data passphrase changed. Your records did not need re-encrypting.")
        return
    core.RETENTION_DAYS = a.retention
    gone = core.apply_retention()
    if gone:
        print(f"Retention: removed {gone} log file(s) older than {a.retention} days.")
    from . import signature_store
    signature_store.load()
    if a.add_tool:
        try:
            m, label, kind = (a.add_tool.split("|") + ["", ""])[:3]
            print("Added:", signature_store.add_local_tool(m.strip(), label.strip() or m.strip(), kind.strip()))
        except ValueError as e:
            print(f"Not added: {e}")
        return
    if a.signatures:
        from .signatures import PROCESS_SIGNATURES as _ps
        print(f"Known AI tools: {len(_ps)}; signed update: {signature_store.LOADED['update'] or 'none'}; "
              f"your additions: {signature_store.LOADED['local'] or 'none'}")
        for e in signature_store.LOADED["errors"]:
            print("  !", e)
        return
    core.FULL_MAC = a.full_mac
    if a.encrypt_data or os.path.exists(os.path.join(core.LOG_DIR, "datakey.bin")):
        setup_encryption(a.encrypt_existing)
    core.REPORT_DIR = a.reportdir
    if a.ai_content or a.ai_text:
        from . import aicontent
        if a.ai_content:
            header("AI-made content check")
            aicontent.check_path(a.ai_content)
        if a.ai_text:
            r = aicontent.check_text(sys.stdin.read())
            print(f"\n  {r['words']}. {r['note']}")
            for e in r["evidence"]:
                print(f"    - {e['what']}: {e['detail']}")
        return
    if a.pair:
        from . import hub
        print(hub.pair(a.pair[0], a.pair[1]))
        return
    xlsx = a.xlsx or new_report_path()
    if a.export:
        print(f"Data exported to {export_data(a.export)}")
        return
    if a.summarise_only:
        out = write_spreadsheet(xlsx, load_logs(core.LOG_DIR))
        print(f"Spreadsheet built from kept data: {out}")
        return

    print(col("DeezAI - AI awareness check", "B"), f"  {socket.gethostname()}  {now()}")
    try:
        admin = os.geteuid() == 0
    except AttributeError:
        import ctypes
        admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
    if not admin:
        print("  (Not running as Administrator/sudo - some processes and connections may be hidden.)")

    print(col(greeting(), "B"))
    ai_pids = scan_processes()
    scan_network(ai_pids)
    from .devices import camera_mic_in_use
    av = camera_mic_in_use()
    if not av["supported"]:
        print("  Camera/microphone:", av["note"])
    header("Installed AI and models on this device")
    for ag in installed_agents():
        add("installed", "LOW", f"Installed: {ag['name']}", f"kind={ag['kind']}  at {ag['where']}")
    for m in local_models():
        add("models", "LOW", f"AI model on this device: {m['name']}",
            f"{m['source']}  size={m['size_gb']} GB" + (f"  who's who: {m['who']['task']}, {m['who']['downloads']} downloads" if m.get("who") else ""))
    from . import baseline as _bl
    from .ports import port_safety as _ps
    _bl.observe(agents=agent_states(sample=0.3), ports=_ps(quiet=True))
    if a.ui:
        if a.mini:
            os.environ["AIW_OPEN_MINI"] = "1"
        if a.window:
            os.environ["AIW_OPEN_WINDOW"] = "1"
        import deezai
        from . import ui
        pub = a.public_url or os.environ.get("DEEZAI_PUBLIC_URL")
        if pub and not all(u.strip().lower().startswith(("https://", "http://")) for u in pub.split(",")):
            raise SystemExit("--public-url must start with https:// (or http:// on a private network)")
        ui.serve(deezai, a.ui_host, a.ui_port, public_url=pub, ui_key=a.ui_key or os.environ.get("DEEZAI_UI_KEY"))
        return
    if a.lan:
        survey_lan(a.yes)
    if a.nearby:
        scan_nearby(assume_yes=a.yes)
    if a.serial:
        scan_serial()
    if a.tracker:
        from .tracker import check_tracker
        check_tracker()
    if a.gpu:
        from .gpu import check_gpu
        check_gpu()
    if a.inapp:
        from .inapp import check_inapp
        check_inapp()
    if a.containers:
        from .environment import check_environment
        check_environment()
    if a.ports:
        from .ports import port_safety
        port_safety()
    if a.watch:
        watch(a.watch, ai_pids)

    if a.explain or a.ask:
        helper(a.ask, use_model=bool(a.ask))

    high = sum(1 for f in findings if f["risk"] == "HIGH")
    header("Summary")
    print(f"  {len(findings)} findings, {col(str(high) + ' HIGH', 'HIGH') if high else col('0 HIGH', 'OK')}")
    print(f"  Data kept in: {os.path.abspath(core.LOG_DIR)}  (live log: deezai_{now()[:10]}.log)")
    if a.spreadsheet:
        out = write_spreadsheet(xlsx, load_logs(core.LOG_DIR))
        print(f"  Conclusive spreadsheet (all runs): {out}")
    else:
        print("  Spreadsheet: made only when you ask -  python deezai.py --spreadsheet  (or Download in the dashboard)")
    if a.report:
        write_report(a.report)
        print(f"  Report saved to {a.report}")
    if a.hub_send:
        from . import hub
        print("  Household hub:", hub.send_report())
