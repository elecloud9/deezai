# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Containers and virtual machines: where AI could be running out of sight (read-only).

- Containers: Docker / Podman (running containers, their images, risky settings), WSL distributions.
- Virtual machines: VirtualBox, VMware, QEMU/KVM, Hyper-V, Parallels, UTM, Multipass, Lima/Colima, Firecracker.
- Whether DeezAI itself runs inside a VM or container (which limits what it can see).
Nothing is started, stopped or changed.
"""
import json
import os
import platform
import re
import shutil
import subprocess

from .core import psutil
from .core import add, header

AI_IMAGE_WORDS = {
    "ollama": "Ollama local LLM", "vllm": "vLLM model server", "open-webui": "Open WebUI", "text-generation-inference": "Hugging Face TGI",
    "localai": "LocalAI", "llama": "llama.cpp / Llama server", "comfyui": "ComfyUI image AI", "stable-diffusion": "Stable Diffusion",
    "automatic1111": "Stable Diffusion WebUI", "langflow": "Langflow agents", "flowise": "Flowise agents", "n8n": "n8n automation (AI agents)",
    "autogen": "AutoGen agents", "crewai": "CrewAI agents", "openhands": "OpenHands coding agent", "opendevin": "OpenDevin coding agent",
    "browser-use": "browser-use agent", "anythingllm": "AnythingLLM", "librechat": "LibreChat", "dify": "Dify AI apps",
    "qdrant": "Qdrant vector DB", "chroma": "Chroma vector DB", "weaviate": "Weaviate vector DB", "milvus": "Milvus vector DB",
    "jupyter": "Jupyter (can run any code)", "huggingface": "Hugging Face", "langchain": "LangChain", "litellm": "LiteLLM AI proxy",
    "mcp": "MCP tool server", "pentestgpt": "PentestGPT", "kali": "Kali Linux (security tools)",
}

HYPERVISORS = {
    "virtualboxvm": "VirtualBox", "vboxheadless": "VirtualBox", "vmware-vmx": "VMware", "vmware-vmx.exe": "VMware",
    "qemu-system": "QEMU/KVM", "qemulauncher": "UTM (QEMU)", "vmwp.exe": "Hyper-V", "vmmem": "Hyper-V / WSL2",
    "prl_vm_app": "Parallels", "firecracker": "Firecracker microVM", "cloud-hypervisor": "Cloud Hypervisor",
    "multipassd": "Multipass", "limactl": "Lima", "colima": "Colima", "com.docker.virtualization": "Docker Desktop VM",
    "com.apple.virtualization": "Apple Virtualization",
}


def _run(cmd, timeout=10, limit=2_000_000):
    """Run a read-only command without a shell; returns stdout text or None."""
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    return r.stdout[:limit].decode("utf-8", "replace")


def _ai_words(text):
    t = text.lower()
    return sorted({label for w, label in AI_IMAGE_WORDS.items() if re.search(rf"(^|[^a-z0-9]){re.escape(w)}", t)})


def containers():
    """Running containers from Docker and/or Podman, with risky settings explained."""
    out = []
    for engine in ("docker", "podman"):
        exe = shutil.which(engine)
        if not exe:
            continue
        ids = _run([exe, "ps", "-q", "--no-trunc"])
        if ids is None:
            out.append({"engine": engine, "error": f"{engine} is installed but did not answer (not running, or needs permission)"})
            continue
        id_list = [i for i in ids.split() if i][:200]
        if not id_list:
            continue
        info = _run([exe, "inspect", *id_list], timeout=20)
        try:
            items = json.loads(info or "[]")
        except ValueError:
            items = []
        for c in items:
            cfg, hc = c.get("Config") or {}, c.get("HostConfig") or {}
            image = cfg.get("Image") or c.get("Image", "")
            cmd = " ".join((cfg.get("Entrypoint") or []) + (cfg.get("Cmd") or []))[:200]
            mounts = [m.get("Source", "") for m in c.get("Mounts") or []]
            exposed = []
            for port, binds in (hc.get("PortBindings") or {}).items():
                for b in binds or []:
                    if b.get("HostIp", "") in ("", "0.0.0.0", "::"):  # nosec B104 - detecting containers open to every network
                        exposed.append(f"{b.get('HostPort')}->{port}")
            risks = []
            if hc.get("Privileged"):
                risks.append("privileged (full access to this computer)")
            if any(s.endswith("docker.sock") or s.endswith("podman.sock") for s in mounts):
                risks.append("container engine socket mounted (can control every container and the host)")
            if hc.get("NetworkMode") == "host":
                risks.append("uses the host network directly")
            if hc.get("PidMode") == "host":
                risks.append("can see every process on the host")
            if any(m in ("/", "/home", "/Users", "C:\\") or m.startswith("/etc") for m in mounts):
                risks.append("has a sensitive host folder mounted")
            if "ALL" in (hc.get("CapAdd") or []) or "SYS_ADMIN" in (hc.get("CapAdd") or []):
                risks.append("extra kernel powers (SYS_ADMIN/ALL)")
            if exposed:
                risks.append("ports open to the network: " + ", ".join(exposed[:6]))
            out.append({"engine": engine, "id": c.get("Id", "")[:12], "name": (c.get("Name") or "").lstrip("/"),
                        "image": image, "cmd": cmd, "ai": _ai_words(f"{image} {cmd}"), "risks": risks,
                        "user": cfg.get("User") or "root"})
    if platform.system() == "Windows" and shutil.which("wsl.exe"):
        raw = None
        try:
            r = subprocess.run(["wsl.exe", "-l", "-v"], capture_output=True, timeout=10, check=False)
            raw = r.stdout.decode("utf-16-le", "replace") if r.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            pass
        for line in (raw or "").splitlines()[1:]:
            parts = line.replace("*", " ").split()
            if len(parts) >= 3 and parts[-2].lower() == "running":
                out.append({"engine": "wsl", "id": "", "name": parts[0], "image": f"WSL {parts[-1]}", "cmd": "",
                            "ai": [], "risks": ["AI tools inside WSL are only visible if DeezAI also runs inside it"], "user": ""})
    return out


def virtual_machines():
    found = {}
    for p in psutil.process_iter(["pid", "name", "cmdline", "memory_info"]):
        try:
            name = (p.info["name"] or "").lower()
            cmd = " ".join(p.info["cmdline"] or []).lower()
            for key, label in HYPERVISORS.items():
                if name.startswith(key) or key in cmd[:200]:
                    mem = (p.info["memory_info"].rss if p.info["memory_info"] else 0) / 1e9
                    vm = found.setdefault(label, {"hypervisor": label, "processes": 0, "memory_gb": 0.0, "pids": []})
                    vm["processes"] += 1
                    vm["memory_gb"] = round(vm["memory_gb"] + mem, 1)
                    vm["pids"].append(p.info["pid"])
                    break
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return list(found.values())


def where_am_i():
    """Is DeezAI itself inside a container or a VM? (It then sees only that guest.)"""
    info = {"container": None, "vm": None}
    if os.path.exists("/.dockerenv") or os.path.exists("/run/.containerenv"):
        info["container"] = "Docker/Podman"
    try:
        cg = open("/proc/1/cgroup", encoding="utf-8", errors="replace").read(4096)
        if any(w in cg for w in ("docker", "kubepods", "containerd", "lxc")):
            info["container"] = info["container"] or "container"
    except OSError:
        pass
    sysname = platform.system()
    if sysname == "Linux":
        dmi = ""
        for f in ("/sys/class/dmi/id/product_name", "/sys/class/dmi/id/sys_vendor"):
            try:
                dmi += open(f, encoding="utf-8", errors="replace").read(200) + " "
            except OSError:
                pass
        v = _run(["systemd-detect-virt"], timeout=5) if shutil.which("systemd-detect-virt") else None
        if v and v.strip() not in ("none", ""):
            info["vm"] = v.strip()
        for word, label in (("virtualbox", "VirtualBox"), ("vmware", "VMware"), ("qemu", "QEMU/KVM"), ("kvm", "KVM"),
                            ("virtual machine", "Hyper-V"), ("parallels", "Parallels"), ("amazon ec2", "AWS EC2"),
                            ("google compute", "Google Cloud VM"), ("xen", "Xen")):
            if word in dmi.lower():
                info["vm"] = info["vm"] or label
    elif sysname == "Darwin":
        if (_run(["sysctl", "-n", "kern.hv_vmm_present"], timeout=5) or "").strip() == "1":
            info["vm"] = "macOS virtual machine"
    elif sysname == "Windows":
        model = _run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystem).Model"], timeout=15) or ""
        if any(w in model.lower() for w in ("virtual", "vmware", "virtualbox", "kvm", "qemu")):
            info["vm"] = model.strip()
    return info


def check_environment():
    header("8. Containers and virtual machines")
    me = where_am_i()
    if me["container"] or me["vm"]:
        add("containers", "INFO", f"DeezAI is running inside {me['container'] or me['vm']}",
            "It can only see this guest. Run DeezAI on the host too to see everything.")
    cs = containers()
    for c in cs:
        if c.get("error"):
            add("containers", "INFO", f"{c['engine'].title()} could not be checked", c["error"])
            continue
        risky = bool(c["risks"]) and not (len(c["risks"]) == 1 and c["engine"] == "wsl")
        label = c["ai"][0] if c["ai"] else c["image"]
        level = "HIGH" if any(("privileged" in r or "socket" in r or "kernel" in r) for r in c["risks"]) or (c["ai"] and any("ports open" in r for r in c["risks"])) \
            else "MEDIUM" if (c["ai"] or risky) else "INFO"
        add("containers", level, f"Container {c['name'] or c['id']}: {label}",
            f"{c['engine']} image={c['image']} user={c['user']}"
            + (f"; AI: {', '.join(c['ai'])}" if c["ai"] else "")
            + (f"; risks: {'; '.join(c['risks'])}" if c["risks"] else "; no risky settings"))
    vms = virtual_machines()
    for v in vms:
        add("containers", "LOW", f"Virtual machine running: {v['hypervisor']}",
            f"{v['processes']} process(es), {v['memory_gb']} GB memory. AI inside a VM is invisible from here; run DeezAI inside it too.")
    if not cs and not vms:
        print("  No running containers or virtual machines found.")
    return {"self": me, "containers": cs, "vms": vms}
