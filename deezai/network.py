# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""AI traffic, scan detection, watch loop and the local network survey."""
import ipaddress
import os
import platform
import re
import socket
import subprocess
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from . import core
from .core import _jdump, _jload, now, psutil

from . import core
from .agents import get_connections, proc_name
from .core import RISK, add, col, header
from .family import FAMILY_SAMPLE_SECONDS, family_sample, family_summary, resolve_family_ips
from .holding import hold
from .signatures import AI_DOMAINS, AI_PORTS, PAY_PER_USE, ROUTER_ADMIN_PORTS, match_signature
from .tripwire import start_tripwires
from .usage import usage_sample, usage_summary


# --------------------------------------------------------------------------
# 2. Network connections: who is talking to AI services / listening
# --------------------------------------------------------------------------
def resolve_ai_domains():
    ip_map = {}

    def res(d):
        try:
            for info in socket.getaddrinfo(d, 443, proto=socket.IPPROTO_TCP):
                ip = info[4][0]
                # shared address (app + paid API on one front door): assume it may be billed
                if ip not in ip_map or AI_DOMAINS[d] in PAY_PER_USE:
                    ip_map[ip] = AI_DOMAINS[d]
        except OSError:
            pass
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(res, AI_DOMAINS))
    return ip_map


def scan_network(ai_pids):
    header("2. AI traffic leaving this device")
    ip_map = resolve_ai_domains()
    conns = get_connections()
    seen = False
    for c in conns:
        if not c.raddr or c.status != psutil.CONN_ESTABLISHED:
            continue
        rip = c.raddr.ip
        service = ip_map.get(rip)
        pid = c.pid or 0
        if service or pid in ai_pids:
            seen = True
            who = ai_pids.get(pid) or proc_name(pid)
            add("network", "MEDIUM" if service else "LOW",
                f"{who} -> {service or 'remote host'}",
                f"PID {pid}  {c.laddr.ip}:{c.laddr.port} -> {rip}:{c.raddr.port}")
    if not seen:
        print("  " + col("No live connections to known AI services right now.", "OK"))
    print("  (Note: AI services sit behind shared cloud networks, so some traffic "
          "may not be labelled.)")

    header("3. AI servers listening on this device (could be reached by others)")
    found = False
    for c in conns:
        if c.status != psutil.CONN_LISTEN or not c.laddr:
            continue
        port, ip = c.laddr.port, c.laddr.ip
        if port in AI_PORTS or (c.pid in ai_pids):
            found = True
            exposed = ip not in ("127.0.0.1", "::1", "localhost")
            add("listening", "HIGH" if exposed else "LOW",
                f"{AI_PORTS.get(port, ai_pids.get(c.pid, 'AI service'))} on port {port}",
                f"process={proc_name(c.pid or 0)}  bound to {ip} -> "
                + ("REACHABLE FROM THE NETWORK - restrict to 127.0.0.1 or firewall it"
                   if exposed else "only this device can reach it"))
    if not found:
        print("  " + col("No local AI servers listening.", "OK"))
    return conns


def watch(seconds, ai_pids):
    header(f"4. Watching for probing / scanning for {seconds}s  (Ctrl+C to stop)")
    opened = start_tripwires()
    print(f"  Tripwire ports open: {opened or 'none (ports busy / no permission)'}")
    print("  Any connection to these, or a burst of connections from one address, "
          "is reported.\n  Tip: allow these ports through the firewall for the LAN only.")

    ip_map = resolve_ai_domains()
    fam_ips = resolve_family_ips() if core.FAMILY else {}
    if core.FAMILY:
        print(col(f"  Family AI audit is ON for {core.FAMILY}. This notice is always shown on this device; "
                  "only which AI services are used and for how long are recorded, never what is typed.", "B"))
    known = set()
    recent = defaultdict(lambda: deque(maxlen=200))  # remote ip -> (time, local port)
    alerted = set()
    end = time.time() + seconds
    try:
        while time.time() < end:
            conns = get_connections()
            if core.FAMILY:
                family_sample(fam_ips, conns)
            usage_sample(ip_map, conns, ai_pids, FAMILY_SAMPLE_SECONDS)
            listening = {c.laddr.port for c in conns if c.status == psutil.CONN_LISTEN and c.laddr}
            for c in conns:
                if not c.raddr or c.raddr.ip.startswith("127.") or c.raddr.ip == "::1":
                    continue
                key = (c.laddr.ip, c.laddr.port, c.raddr.ip, c.raddr.port, c.pid)
                if key in known:
                    continue
                known.add(key)
                rip = c.raddr.ip
                # New outbound AI connection
                if c.status == psutil.CONN_ESTABLISHED and (rip in ip_map or c.pid in ai_pids):
                    add("live", "MEDIUM", f"New AI connection: "
                        f"{ai_pids.get(c.pid) or proc_name(c.pid or 0)} -> {ip_map.get(rip, rip)}",
                        f"{c.laddr.ip}:{c.laddr.port} -> {rip}:{c.raddr.port}")
                # Inbound: remote side hitting one of our listening ports
                # Inbound only = the local side is one of our listening ports
                if c.status in (psutil.CONN_SYN_RECV, psutil.CONN_ESTABLISHED) and c.laddr.port in listening:
                    recent[rip].append((time.time(), c.laddr.port))
                    hits = [p for t, p in recent[rip] if time.time() - t < 60]
                    if len(set(hits)) >= 5 and rip not in alerted:
                        alerted.add(rip)
                        add("probing", "HIGH", f"Possible port scan from {rip}",
                            f"touched {len(set(hits))} different local ports in 60s: "
                            f"{sorted(set(hits))[:15]}")
                        hold("remote", f"Scanner at {rip}", "it scanned this device's ports",
                             f"{len(set(hits))} ports in 60s", address=rip)
            # New AI processes appearing during the watch
            for p in psutil.process_iter(["pid", "name", "exe", "cmdline"]):
                if p.info["pid"] in ai_pids:
                    continue
                try:
                    text = f"{p.info['name']} {p.info['exe']} {' '.join(p.info['cmdline'] or [])}".lower()
                except Exception:
                    continue
                hits = match_signature(text)
                if hits and p.info["pid"] != os.getpid():
                    label, cat = hits[0]
                    ai_pids[p.info["pid"]] = label
                    add("live", RISK[cat], f"AI software started: {label}",
                        f"PID {p.info['pid']}  {p.info['exe'] or p.info['name']}")
            time.sleep(FAMILY_SAMPLE_SECONDS)
    except KeyboardInterrupt:
        print("\n  Stopped.")
    if core.FAMILY:
        family_summary()
    usage_summary()


# --------------------------------------------------------------------------
# 5. Local network + router / switch survey
# --------------------------------------------------------------------------
def default_gateway():
    sysname = platform.system()
    try:
        if sysname == "Windows":
            out = subprocess.run(["route", "print", "0.0.0.0"], capture_output=True, text=True, timeout=10).stdout
            m = re.search(r"0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)", out)
        elif sysname == "Darwin":
            out = subprocess.run(["route", "-n", "get", "default"], capture_output=True, text=True, timeout=10).stdout
            m = re.search(r"gateway:\s*(\S+)", out)
        else:
            out = subprocess.run(["ip", "route"], capture_output=True, text=True, timeout=10).stdout
            m = re.search(r"default via (\S+)", out)
        return m.group(1) if m else None
    except Exception:
        return None


def local_network():
    for name, addrs in psutil.net_if_addrs().items():
        for a in addrs:
            if a.family == socket.AF_INET and not a.address.startswith(("127.", "169.254.")) and a.netmask:
                net = ipaddress.ip_network(f"{a.address}/{a.netmask}", strict=False)
                if net.prefixlen < 24:          # keep the survey small and polite
                    net = ipaddress.ip_network(f"{a.address}/24", strict=False)
                return a.address, net
    return None, None


def arp_table():
    try:
        out = subprocess.run(["arp", "-a"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        try:
            out = subprocess.run(["ip", "neigh"], capture_output=True, text=True, timeout=10).stdout
        except Exception:
            return {}
    table = {}
    for line in out.splitlines():
        ip = re.search(r"(\d+\.\d+\.\d+\.\d+)", line)
        mac = re.search(r"([0-9a-fA-F]{1,2}[:-]){5}[0-9a-fA-F]{1,2}", line)
        if ip and mac:
            table[ip.group(1)] = mac.group(0).lower().replace("-", ":")
    return table


def port_open(ip, port, timeout=0.4):
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


def confirm_network(net, assume_yes=False):
    """Permission step: private ranges only, and the person must confirm."""
    if not net.is_private:
        print(f"  {net} is not a private home/office range - DeezAI will not scan it.")
        return False
    if assume_yes:
        return True
    try:
        ans = input(f"  Scan {net} ({net.num_addresses - 2} addresses)? Only say yes if this is your "
                    "network or you have permission. [y/N] ").strip().lower()
    except EOFError:
        return False
    return ans in ("y", "yes")


def _new_device_check(devices):
    """Compare with devices seen before (kept encrypted when encrypted mode is on)."""
    path = os.path.join(core.LOG_DIR or ".", "known_devices.json")
    known = _jload(path, {})
    first_time = not known
    for d in devices:
        key = d["mac"] or d["ip"]
        if key not in known:
            if not first_time:
                add("lan", "MEDIUM", f"New device on your network: {d['ip']}" + (f" ({d['name']})" if d["name"] else ""),
                    f"MAC={d['mac'] or '?'}; first seen {now()}; open={d['open'] or 'none of checked'}")
            known[key] = {"ip": d["ip"], "name": d["name"], "first": now()}
        known[key]["last"] = now()
    if len(known) > 2000:                                # bounded
        for k in sorted(known, key=lambda k: known[k].get("last", ""))[:len(known) - 2000]:
            known.pop(k)
    _jdump(path, known)
    if first_time and devices:
        print(f"  Remembered {len(devices)} devices; new ones will be pointed out next time.")


# Live progress of the network scan, for the dashboard's graph and statistics (bounded).
SCAN = {"running": False}


def _sp(**k):
    SCAN.update(k)
    if "done" in k or "live" in k:
        SCAN.setdefault("timeline", []).append([round(time.time() - SCAN.get("t0", time.time()), 2), SCAN.get("done", 0), SCAN.get("live", 0)])
        if len(SCAN["timeline"]) > 400:
            del SCAN["timeline"][::2]


def survey_lan(assume_yes=False):
    header("5. Local network, router and switch")
    my_ip, net = local_network()
    gw = default_gateway()
    if not net:
        print("  Could not work out the local network.")
        return []
    print(f"  This device: {my_ip}   network: {net}   router/gateway: {gw or 'unknown'}")
    if not confirm_network(net, assume_yes):
        print("  Network scan skipped (no permission given).")
        return []
    add("lan", "INFO", f"Network scan of {net} started with permission", f"confirmed by user on {socket.gethostname()}")
    devices = []
    SCAN.clear()
    SCAN.update(running=True, t0=time.time(), network=str(net), gateway=gw, phase="Checking the router", done=0, total=net.num_addresses - 2,
                live=0, ai=0, ports={}, timeline=[], router_ports=[], new=0)

    # Router exposure check
    if gw:
        open_admin = [f"{p} {d}" for p, d in ROUTER_ADMIN_PORTS.items()
                      if p != 161 and p != 1900 and port_open(gw, p, 0.8)]
        risky = [x for x in open_admin if x.startswith(("23 ", "7547", "8291"))]
        _sp(router_ports=open_admin)
        add("router", "HIGH" if risky else "LOW", f"Router {gw} management ports open",
            ", ".join(open_admin) or "none reachable from here"
            + ("" if not risky else "  -> disable Telnet/TR-069/Winbox if you don't use them"))

    # Find live hosts (ARP + quick probe) and check for AI agent services
    arp = arp_table()
    hosts = [str(h) for h in net.hosts()]
    check_ports = list(AI_PORTS) + [22, 80, 443]

    def probe(ip):
        opened = [p for p in check_ports if port_open(ip, p, 0.3)]
        return ip, opened

    print(f"  Checking {len(hosts)} addresses for devices and AI services "
          f"(about a minute)...")
    live = {}
    _sp(phase="Looking for devices and AI services", total=len(hosts))
    from concurrent.futures import as_completed
    with ThreadPoolExecutor(64) as ex:
        futs = [ex.submit(probe, h) for h in hosts]
        for n, fut in enumerate(as_completed(futs), 1):
            ip, opened = fut.result()
            if opened or ip in arp:
                live[ip] = opened
                for pt in opened:
                    SCAN["ports"][str(pt)] = SCAN["ports"].get(str(pt), 0) + 1
            if n % 4 == 0 or n == len(hosts):
                _sp(done=n, live=len(live), ai=sum(1 for o in live.values() if any(x in AI_PORTS for x in o)))
    _sp(phase="Naming devices")
    for ip in sorted(live, key=lambda x: ipaddress.ip_address(x)):
        opened = live[ip]
        ai = [f"{p} {AI_PORTS[p]}" for p in opened if p in AI_PORTS]
        role = " (router)" if ip == gw else " (this device)" if ip == my_ip else ""
        try:
            name = socket.gethostbyaddr(ip)[0]
        except Exception:
            name = ""
        detail = f"MAC={arp.get(ip, '?')}  name={name or '?'}  open={opened or 'none of checked'}"
        if ai:
            add("lan", "HIGH" if ip not in (my_ip,) else "MEDIUM",
                f"{ip}{role} is running AI services: {', '.join(ai)}", detail)
        else:
            add("lan", "INFO", f"Device {ip}{role}", detail)
        devices.append({"ip": ip, "mac": arp.get(ip, ""), "name": name, "role": role.strip(" ()"),
                        "open": opened, "ai": ai})

    before = len([f for f in core.findings if f["section"] == "lan" and f["title"].startswith("New device")]) if hasattr(core, "findings") else 0
    _new_device_check(devices)
    after = len([f for f in core.findings if f["section"] == "lan" and f["title"].startswith("New device")]) if hasattr(core, "findings") else 0
    _sp(phase="Done", running=False, seconds=round(time.time() - SCAN["t0"], 1), named=sum(1 for d in devices if d["name"]),
        new=max(0, after - before), finished=time.strftime("%Y-%m-%d %H:%M"))
    print("\n  Router/switch logs: to see attacks that never reach this computer, open your\n"
          "  router's admin page -> System/Security log, and enable 'log dropped packets'\n"
          "  or send logs (syslog) to this computer. Managed switches: check port-security\n"
          "  and MAC-table alerts for unknown devices.")
    return devices
