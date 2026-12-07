# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""VPN and DNS check: is a VPN on, does traffic go through it, and do name lookups leak around it?

Read-only. Looks at this computer's network adapters, routes, DNS settings and running programs.
Only with online lookups on does it contact anything outside (the public-address lookup and two
connection timings), so you can see the address and provider the internet sees.
"""
import ipaddress
import os
import re
import socket
import subprocess
import sys
import time

from . import core
from .core import psutil

ADAPTER_HINTS = [("wg", "WireGuard"), ("wireguard", "WireGuard"), ("nordlynx", "NordVPN (NordLynx)"), ("tun", "VPN tunnel (tun)"),
                 ("tap", "VPN tunnel (tap)"), ("utun", "VPN tunnel (macOS utun)"), ("ppp", "PPP / L2TP / PPTP"), ("ipsec", "IPsec"),
                 ("wintun", "VPN tunnel (Wintun)"), ("tap-windows", "OpenVPN TAP"), ("openvpn", "OpenVPN"), ("proton", "Proton VPN"),
                 ("mullvad", "Mullvad"), ("expressvpn", "ExpressVPN"), ("surfshark", "Surfshark"), ("cloudflarewarp", "Cloudflare WARP"),
                 ("warp", "Cloudflare WARP"), ("tailscale", "Tailscale (private mesh, not a privacy VPN)"),
                 ("zt", "ZeroTier (private mesh)"), ("zerotier", "ZeroTier (private mesh)"), ("cisco", "Cisco AnyConnect"),
                 ("fortinet", "FortiClient"), ("globalprotect", "GlobalProtect"), ("pangp", "GlobalProtect")]
PROC_HINTS = {"openvpn": "OpenVPN", "wireguard": "WireGuard", "wg-quick": "WireGuard", "nordvpn": "NordVPN", "nordvpnd": "NordVPN",
              "expressvpn": "ExpressVPN", "expressvpnd": "ExpressVPN", "protonvpn": "Proton VPN", "proton vpn": "Proton VPN",
              "mullvad": "Mullvad", "mullvad-daemon": "Mullvad", "surfshark": "Surfshark", "tailscaled": "Tailscale", "warp-svc": "Cloudflare WARP",
              "zerotier-one": "ZeroTier", "cyberghost": "CyberGhost", "pia-daemon": "Private Internet Access", "windscribe": "Windscribe",
              "ipvanish": "IPVanish", "hotspotshield": "Hotspot Shield", "vpnui": "Cisco AnyConnect", "forticlient": "FortiClient", "pangps": "GlobalProtect"}
PUBLIC_DNS = {"1.1.1.1": "Cloudflare", "1.0.0.1": "Cloudflare", "8.8.8.8": "Google", "8.8.4.4": "Google", "9.9.9.9": "Quad9",
              "149.112.112.112": "Quad9", "208.67.222.222": "Cisco OpenDNS", "208.67.220.220": "Cisco OpenDNS", "94.140.14.14": "AdGuard",
              "94.140.15.15": "AdGuard", "76.76.2.0": "Control D", "45.90.28.0": "NextDNS", "103.86.96.100": "NordVPN DNS",
              "10.64.0.1": "Mullvad (inside the tunnel)", "10.2.0.1": "Proton VPN (inside the tunnel)", "100.100.100.100": "Tailscale MagicDNS"}


def _run(cmd, timeout=6):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _label(name):
    n = name.lower().replace(" ", "")
    for hint, label in ADAPTER_HINTS:
        if n.startswith(hint) or (len(hint) > 3 and hint in n):
            return label
    return None


def adapters():
    out = []
    stats = psutil.net_if_stats()
    for name, addrs in psutil.net_if_addrs().items():
        label = _label(name)
        v4 = [a.address for a in addrs if a.family == socket.AF_INET]
        st = stats.get(name)
        out.append({"name": name, "vpn": label, "up": bool(st and st.isup), "ipv4": v4,
                    "ipv6": [a.address.split("%")[0] for a in addrs if a.family == socket.AF_INET6][:3]})
    return out


def vpn_programs():
    seen = {}
    for p in psutil.process_iter(["name"]):
        try:
            n = (p.info["name"] or "").lower().removesuffix(".exe")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        for k, v in PROC_HINTS.items():
            if n == k or n.startswith(k):
                seen[v] = seen.get(v, 0) + 1
    return [{"name": k, "processes": v} for k, v in sorted(seen.items())]


def default_route():
    """The adapter that carries traffic to the internet."""
    if sys.platform.startswith("linux"):
        try:
            with open("/proc/net/route") as fh:
                best = None
                for line in fh.readlines()[1:]:
                    f = line.split()
                    if len(f) > 7 and f[1] == "00000000" and f[7] == "00000000":
                        metric = int(f[6])
                        if best is None or metric < best[1]:
                            best = (f[0], metric)
                # WireGuard-style VPNs route 0.0.0.0/1 + 128.0.0.0/1 instead of a default
                fh.seek(0)
                for line in fh.readlines()[1:]:
                    f = line.split()
                    if len(f) > 7 and f[1] in ("00000000", "00000080") and f[7] == "00000080":
                        return {"adapter": f[0], "how": "split default (0/1 + 128/1), typical of a full-tunnel VPN"}
                if best:
                    return {"adapter": best[0], "how": "default route"}
        except OSError:
            pass
        return {"adapter": None, "how": "unknown"}
    if os.name == "nt":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "Get-NetRoute -AddressFamily IPv4 | Where-Object {$_.DestinationPrefix -in '0.0.0.0/0','0.0.0.0/1','128.0.0.0/1'} | "
                    "Sort-Object RouteMetric | Select-Object -First 3 InterfaceAlias,DestinationPrefix,RouteMetric | ConvertTo-Csv -NoTypeInformation"])
        rows = [r.strip().strip('"').split('","') for r in out.splitlines()[1:] if r.strip()]
        if rows:
            how = "split default, typical of a full-tunnel VPN" if any(r[1] != "0.0.0.0/0" for r in rows if len(r) > 1) else "default route"
            return {"adapter": rows[0][0], "how": how}
        return {"adapter": None, "how": "unknown"}
    out = _run(["route", "-n", "get", "default"])
    m = re.search(r"interface:\s*(\S+)", out)
    return {"adapter": m.group(1) if m else None, "how": "default route" if m else "unknown"}


def dns_servers():
    servers = []
    if sys.platform.startswith("linux"):
        try:
            with open("/etc/resolv.conf") as fh:
                servers = re.findall(r"^\s*nameserver\s+(\S+)", fh.read(), re.M)
        except OSError:
            pass
        if any(s.startswith("127.0.0.5") for s in servers):          # systemd-resolved stub: ask it for the real ones
            out = _run(["resolvectl", "dns"])
            real = re.findall(r"(\d+\.\d+\.\d+\.\d+|[0-9a-f:]{6,})", out)
            if real:
                servers = list(dict.fromkeys(real))
    elif os.name == "nt":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "Get-DnsClientServerAddress -AddressFamily IPv4 | Where-Object {$_.ServerAddresses} | ForEach-Object { $_.InterfaceAlias + '|' + ($_.ServerAddresses -join ',') }"])
        per = {}
        for line in out.splitlines():
            if "|" in line:
                alias, addrs = line.split("|", 1)
                per[alias.strip()] = [a for a in addrs.split(",") if a]
        return [{"server": a, "adapter": al} for al, lst in per.items() for a in lst]
    else:
        out = _run(["scutil", "--dns"])
        servers = list(dict.fromkeys(re.findall(r"nameserver\[\d+\]\s*:\s*(\S+)", out)))
    return [{"server": s, "adapter": None} for s in servers]


def _kind(ip, vpn_nets):
    if ip in PUBLIC_DNS:
        return PUBLIC_DNS[ip]
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return "unknown"
    if any(a in n for n in vpn_nets):
        return "inside the VPN"
    if a.is_loopback:
        return "this computer (local DNS helper)"
    if a in ipaddress.ip_network("100.64.0.0/10"):
        return "carrier or VPN shared range"
    if a.is_private:
        return "your router or local network"
    return "public (often your internet provider)"


def _tcp_ms(host, port=443):
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=2):
            return round((time.perf_counter() - t0) * 1000, 1)
    except OSError:
        return None


def check():
    ad = adapters()
    vpn_ad = [a for a in ad if a["vpn"] and a["up"] and a["ipv4"]]
    progs = vpn_programs()
    route = default_route()
    route_vpn = bool(route["adapter"] and (_label(route["adapter"]) or "split default" in route["how"]))
    vpn_nets = []
    for a in vpn_ad:
        for ip in a["ipv4"]:
            try:
                vpn_nets.append(ipaddress.ip_network(ip + "/16", strict=False))
            except ValueError:
                pass
    dns = [{**d, "kind": _kind(d["server"], vpn_nets)} for d in dns_servers()]
    vpn_on = bool(vpn_ad) and (route_vpn or bool(progs))
    advice, status = [], "no VPN"
    if vpn_on:
        status = "VPN on, all traffic through it" if route_vpn else "VPN connected, but internet traffic may not go through it (split tunnel)"
        leaky = [d for d in dns if d["kind"] in ("your router or local network", "public (often your internet provider)")]
        if leaky and route_vpn:
            advice.append("Possible DNS leak: while the VPN is on, name lookups go to " + ", ".join(f"{d['server']} ({d['kind']})" for d in leaky)
                          + ". Turn on the VPN app's DNS leak protection or 'use VPN DNS'.")
        if not route_vpn:
            advice.append("The default route is not the VPN adapter. If you expect everything to go through the VPN, check its split-tunnelling setting.")
        if any(a["vpn"] and a["vpn"].startswith(("Tailscale", "ZeroTier")) for a in vpn_ad) and not route_vpn:
            advice.append("Tailscale and ZeroTier link your own devices; they do not hide your internet traffic unless an exit node is set.")
        v6 = [a for a in ad if a["up"] and not a["vpn"] and any(not x.startswith("fe80") and x != "::1" for x in a["ipv6"])]
        if v6 and route_vpn:
            advice.append("IPv6 is on outside the VPN (" + ", ".join(a["name"] for a in v6) + "): some VPNs only carry IPv4, which can leak.")
    elif progs:
        status = "VPN app running, not connected"
        advice.append("A VPN app is running but no tunnel adapter is up.")
    else:
        advice.append("No VPN found. At home that is normal. On public Wi-Fi a VPN (or sticking to https) protects what the network can see.")
    if not dns:
        advice.append("Could not read the DNS settings on this system.")
    out = {"checked": time.strftime("%Y-%m-%d %H:%M:%S"), "status": status, "vpn_on": vpn_on, "vpn_adapters": vpn_ad, "programs": progs,
           "route": route, "dns": dns, "advice": advice, "online": core.ONLINE, "adapters": [a for a in ad if a["up"] and (a["ipv4"] or a["ipv6"])]}
    if core.ONLINE:
        from . import router
        out["public"] = router.isp()
        out["latency"] = {"Cloudflare 1.1.1.1": _tcp_ms("1.1.1.1"), "Google 8.8.8.8": _tcp_ms("8.8.8.8")}
        if vpn_on and out["public"].get("provider"):
            out["advice"].append(f"The internet sees you as {out['public'].get('public_ip')} ({out['public'].get('provider')}). If that is your home provider, the VPN is not carrying this traffic.")
    return out
