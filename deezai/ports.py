# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Port safety check: every listening port on this computer, explained, with risky ones flagged."""
from .core import psutil
from .core import add, header
from .signatures import AI_PORTS, TRIPWIRE_PORTS

# port -> (name, why it matters when open to the network, level)
RISKY = {
    21: ("FTP", "sends passwords in plain text", "HIGH"),
    23: ("Telnet", "unencrypted remote login", "HIGH"),
    135: ("Windows RPC", "often attacked; should not face the network", "MEDIUM"),
    139: ("NetBIOS", "old Windows file sharing", "MEDIUM"),
    445: ("SMB file sharing", "common target for worms and ransomware", "HIGH"),
    3389: ("Remote Desktop", "full remote control of this computer", "HIGH"),
    5900: ("VNC remote screen", "remote control; often weak passwords", "HIGH"),
    5901: ("VNC remote screen", "remote control; often weak passwords", "HIGH"),
    5555: ("Android debugging (ADB)", "lets others install apps or run commands", "HIGH"),
    2375: ("Docker API (no TLS)", "anyone on the network can run containers as root", "HIGH"),
    2376: ("Docker API", "controls containers; check it requires certificates", "MEDIUM"),
    10250: ("Kubernetes kubelet", "can run commands in containers", "HIGH"),
    6379: ("Redis", "often has no password", "HIGH"),
    27017: ("MongoDB", "often has no password", "HIGH"),
    9200: ("Elasticsearch", "data often readable without a password", "HIGH"),
    11211: ("Memcached", "no authentication", "HIGH"),
    3306: ("MySQL", "database open to the network", "MEDIUM"),
    5432: ("PostgreSQL", "database open to the network", "MEDIUM"),
    8888: ("Jupyter", "can run any code if not protected", "HIGH"),
    1900: ("UPnP", "lets devices open router ports", "MEDIUM"),
    22: ("SSH", "remote login; fine if you use it with keys", "LOW"),
    80: ("Web server", "check you meant to share it", "LOW"),
    443: ("Web server (HTTPS)", "check you meant to share it", "LOW"),
}
LOCAL = ("127.", "::1", "localhost")


def port_safety(own_ports=(), quiet=False):
    if not quiet:
        header("9. Port safety")
    own = set(TRIPWIRE_PORTS) | set(own_ports)
    seen = {}
    try:
        conns = psutil.net_connections(kind="inet")
    except psutil.AccessDenied:
        conns = []
        for p in psutil.process_iter():
            try:
                conns += [c._replace(pid=p.pid) for c in p.net_connections(kind="inet")]
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    for c in conns:
        listening = c.status == psutil.CONN_LISTEN or (c.type == 2 and not c.raddr)   # TCP listen or UDP bound
        if not listening or not c.laddr or c.laddr.port in own:
            continue
        port, ip = c.laddr.port, c.laddr.ip
        exposed = not ip.startswith(LOCAL)
        key = (port, exposed)
        if key in seen:
            continue
        try:
            pname = psutil.Process(c.pid).name() if c.pid else "?"
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pname = "?"
        name, why, level = RISKY.get(port, (AI_PORTS.get(port, ""), "", "INFO"))
        if port in AI_PORTS and exposed:
            name, why, level = AI_PORTS[port], "an AI service other devices can use", "HIGH"
        if exposed and level == "INFO":
            level, why = "LOW", "other devices can connect; check you meant to share it"
        if not exposed:
            level, why = "INFO", "only this computer can reach it"
        proto = "UDP" if c.type == 2 else "TCP"
        seen[key] = {"port": port, "proto": proto, "service": name or "unknown", "program": pname,
                     "bound": ip, "exposed": exposed, "level": level, "why": why}
        if (exposed or level != "INFO") and not quiet:
            add("ports", level, f"Port {port}/{proto} open{' to the network' if exposed else ''}: {name or pname}",
                f"program={pname}; bound to {ip}" + (f"; {why}" if why else ""))
    if not quiet and not any(p["exposed"] for p in seen.values()):
        print("  Nothing on this computer is listening to the network (apart from DeezAI's tripwires).")
    return sorted(seen.values(), key=lambda p: (not p["exposed"], p["port"]))
