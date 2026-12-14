# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Hardware lab page: spatial computing (XR) headsets, AI compute silicon and what it limits,
and small boards, IoT and industrial controllers (reference and awareness only).

Kept apart from the Security lab and the CTF corner: nothing here scans, probes or changes anything.
The one live part is optional: the calculator can read this computer's own GPU memory through
the existing read-only GPU gauge (gpu.py).

Sizing rules used by the calculator (also mirrored in web/hardware.html from CALC below):
  memory  = weights (parameters x effective bits / 8) + KV cache (grows with context) + runtime overhead
  speed   = generating each token reads all the weights once, so tokens/s ~ efficiency x bandwidth / weights.
            Weights that spill out of VRAM are read from system RAM at its (much lower) bandwidth.
  prefill (reading your prompt) and training are compute-bound (TFLOPS/TOPS), not modelled here.
"""

UPDATED = "December 2026"

# ---------------------------------------------------------------- the calculator
# Effective bits per weight, including the scales that quantised formats carry (GGUF-style).
CALC = {
    "quants": [
        {"id": "q4", "label": "4-bit (Q4_K_M, AWQ, GPTQ)", "bits": 4.8},
        {"id": "q5", "label": "5-bit (Q5_K_M)", "bits": 5.7},
        {"id": "q6", "label": "6-bit (Q6_K)", "bits": 6.6},
        {"id": "q8", "label": "8-bit (Q8_0, FP8)", "bits": 8.5},
        {"id": "fp16", "label": "16-bit (FP16 / BF16)", "bits": 16.0},
    ],
    "efficiency": 0.6,          # share of peak bandwidth real runtimes reach while generating
    "overhead_gb": 0.5,         # runtime, CUDA/ROCm context, buffers
    "kv_mb_base": 0.1,          # KV cache per token at FP16, for grouped-query-attention models:
    "kv_mb_per_b": 0.003,       #   ~0.12 MB (8B) ... ~0.31 MB (70B) per token
    "multi_gpu_penalty": 0.95,  # each extra card split by layers over PCIe
    "sys_bw_default": 80,       # GB/s: dual-channel DDR5 desktop
}


def _quant_bits(quant):
    for q in CALC["quants"]:
        if q["id"] == quant:
            return q["bits"]
    raise ValueError("unknown quantisation")


def estimate(params_b, quant="q4", ctx=4096, vram_gb=None, bw_gbs=None, gpus=1, sys_bw_gbs=None):
    """Memory needed and a rough generation speed for one model on one machine.

    params_b: parameters in billions. ctx: context length in tokens. vram_gb/bw_gbs: one card.
    Returns GB figures rounded to 0.1 and tokens/s rounded to whole numbers (an upper bound).
    """
    params_b, ctx, gpus = float(params_b), int(ctx), max(1, int(gpus))
    if not (0 < params_b <= 2000) or not (0 < ctx <= 2_000_000):
        raise ValueError("out of range")
    weights = params_b * _quant_bits(quant) / 8
    kv = (CALC["kv_mb_base"] + CALC["kv_mb_per_b"] * params_b) * ctx / 1000
    need = weights + kv + CALC["overhead_gb"]
    out = {"weights_gb": round(weights, 1), "kv_gb": round(kv, 1), "need_gb": round(need, 1)}
    if not vram_gb or not bw_gbs:
        return out
    cap = float(vram_gb) * gpus
    sys_bw = float(sys_bw_gbs or CALC["sys_bw_default"])
    gpu_bw = float(bw_gbs) * CALC["multi_gpu_penalty"] ** (gpus - 1)
    spill = max(0.0, need - cap)                      # what has to live in system RAM instead
    on_gpu = max(0.0, weights - spill)
    sec_per_token = (on_gpu / gpu_bw + min(spill, weights) / sys_bw) / CALC["efficiency"]
    fit = "fits" if need <= cap * 0.9 else "tight" if need <= cap else "spills"
    out.update({"capacity_gb": round(cap, 1), "spill_gb": round(spill, 1), "fit": fit,
                "tokens_per_s": round(1 / sec_per_token) if sec_per_token > 0 else None})
    return out


def rule_examples():
    """The worked examples on the page, computed with the same formula as the calculator."""
    return [{"params_b": p, "q4_gb": estimate(p, "q4")["need_gb"], "fp16_gb": estimate(p, "fp16")["need_gb"]}
            for p in (8, 14, 32, 70)]


# ---------------------------------------------------------------- compute silicon
# vram_gb / bw_gbs are per card (peak, from the maker). unified=True: memory shared with the CPU.
SILICON = [
    # NVIDIA: CUDA, Tensor Cores, TensorRT-LLM
    {"vendor": "NVIDIA", "name": "GeForce RTX 3060 Ti", "tier": "consumer", "vram_gb": 8, "mem": "GDDR6", "bw_gbs": 448, "ecc": False},
    {"vendor": "NVIDIA", "name": "GeForce RTX 4090", "tier": "consumer", "vram_gb": 24, "mem": "GDDR6X", "bw_gbs": 1008, "ecc": False},
    {"vendor": "NVIDIA", "name": "GeForce RTX 5070", "tier": "consumer", "vram_gb": 12, "mem": "GDDR7", "bw_gbs": 672, "ecc": False},
    {"vendor": "NVIDIA", "name": "GeForce RTX 5080", "tier": "consumer", "vram_gb": 16, "mem": "GDDR7", "bw_gbs": 960, "ecc": False},
    {"vendor": "NVIDIA", "name": "GeForce RTX 5090", "tier": "consumer", "vram_gb": 32, "mem": "GDDR7", "bw_gbs": 1792, "ecc": False},
    {"vendor": "NVIDIA", "name": "RTX 5000 Ada Generation", "tier": "workstation", "vram_gb": 32, "mem": "GDDR6", "bw_gbs": 576, "ecc": True},
    {"vendor": "NVIDIA", "name": "RTX PRO 6000 Blackwell", "tier": "workstation", "vram_gb": 96, "mem": "GDDR7", "bw_gbs": 1792, "ecc": True},
    {"vendor": "NVIDIA", "name": "H100 SXM", "tier": "datacenter", "vram_gb": 80, "mem": "HBM3", "bw_gbs": 3350, "ecc": True},
    {"vendor": "NVIDIA", "name": "H200 SXM", "tier": "datacenter", "vram_gb": 141, "mem": "HBM3e", "bw_gbs": 4800, "ecc": True},
    {"vendor": "NVIDIA", "name": "B200", "tier": "datacenter", "vram_gb": 180, "mem": "HBM3e", "bw_gbs": 8000, "ecc": True},
    # AMD: ROCm, Matrix Cores
    {"vendor": "AMD", "name": "Radeon RX 7900 XTX", "tier": "consumer", "vram_gb": 24, "mem": "GDDR6", "bw_gbs": 960, "ecc": False},
    {"vendor": "AMD", "name": "Radeon RX 9070 XT", "tier": "consumer", "vram_gb": 16, "mem": "GDDR6", "bw_gbs": 640, "ecc": False},
    {"vendor": "AMD", "name": "Radeon AI PRO R9700", "tier": "workstation", "vram_gb": 32, "mem": "GDDR6", "bw_gbs": 640, "ecc": True,
     "note": "ECC on Linux only. Same chip as the RX 9070 XT with twice the memory."},
    {"vendor": "AMD", "name": "Radeon PRO W7900", "tier": "workstation", "vram_gb": 48, "mem": "GDDR6", "bw_gbs": 864, "ecc": True},
    {"vendor": "AMD", "name": "Instinct MI300X", "tier": "datacenter", "vram_gb": 192, "mem": "HBM3", "bw_gbs": 5300, "ecc": True},
    {"vendor": "AMD", "name": "Instinct MI350X", "tier": "datacenter", "vram_gb": 288, "mem": "HBM3E", "bw_gbs": 8000, "ecc": True},
    # Intel: oneAPI / SYCL, OpenVINO
    {"vendor": "Intel", "name": "Arc A770 16 GB", "tier": "consumer", "vram_gb": 16, "mem": "GDDR6", "bw_gbs": 560, "ecc": False},
    {"vendor": "Intel", "name": "Arc B580", "tier": "consumer", "vram_gb": 12, "mem": "GDDR6", "bw_gbs": 456, "ecc": False},
    # Unified memory and edge (the GPU/NPU shares system memory)
    {"vendor": "Apple", "name": "M4 Max (up to 128 GB)", "tier": "unified", "vram_gb": 128, "mem": "LPDDR5X unified", "bw_gbs": 546, "ecc": False, "unified": True,
     "note": "macOS lets the GPU use roughly three quarters of unified memory by default."},
    {"vendor": "Apple", "name": "M3 Ultra (up to 512 GB)", "tier": "unified", "vram_gb": 512, "mem": "LPDDR5 unified", "bw_gbs": 819, "ecc": False, "unified": True},
    {"vendor": "AMD", "name": "Ryzen AI Max+ 395 (up to 128 GB)", "tier": "unified", "vram_gb": 128, "mem": "LPDDR5X unified", "bw_gbs": 256, "ecc": False, "unified": True,
     "note": "NPU about 50 TOPS. Up to 96 GB can be set aside for the GPU."},
    {"vendor": "Intel", "name": "Core Ultra 200V (Lunar Lake)", "tier": "unified", "vram_gb": 32, "mem": "LPDDR5X on package", "bw_gbs": 136, "ecc": False, "unified": True,
     "note": "NPU about 48 TOPS for low-power Copilot+ features."},
    {"vendor": "CPU", "name": "Desktop CPU, dual-channel DDR5-6000", "tier": "cpu", "vram_gb": 64, "mem": "DDR5 system RAM", "bw_gbs": 96, "ecc": False, "unified": True,
     "note": "Plenty of room, little bandwidth: big models run, but slowly."},
]

ECOSYSTEMS = [
    {"vendor": "NVIDIA", "stack": "CUDA, cuDNN, TensorRT-LLM", "url": "https://developer.nvidia.com/cuda-zone",
     "strengths": "Tensor Cores for fast matrix maths, NVLink to join cards, and the most mature software: almost every AI tool supports CUDA first.",
     "limits": "Consumer cards top out at 32 GB. Datacenter parts cost far more per GB."},
    {"vendor": "AMD", "stack": "ROCm (HIP), Matrix Cores", "url": "https://rocm.docs.amd.com",
     "strengths": "More VRAM per pound on RDNA 3 / RDNA 4 and CDNA. Open-source ROCm works with Ollama, llama.cpp (HIP), PyTorch and vLLM.",
     "limits": "Check the ROCm support list for your exact card and operating system before buying."},
    {"vendor": "Intel", "stack": "oneAPI / SYCL, OpenVINO", "url": "https://www.intel.com/content/www/us/en/developer/tools/openvino-toolkit/overview.html",
     "strengths": "Arc cards give 12-16 GB cheaply. OpenVINO also runs on Intel CPUs and Core Ultra NPUs.",
     "limits": "Smaller ecosystem: fewer tools are tested on Arc."},
    {"vendor": "Apple", "stack": "Metal, MLX, Core ML", "url": "https://github.com/ml-explore/mlx",
     "strengths": "Unified memory: the GPU can use most of the system memory, so very large models fit in one quiet box.",
     "limits": "Bandwidth below top discrete GPUs, and prompt prefill is slower."},
]

CPU_VS_GPU = [
    {"title": "CPUs", "text": "A few fast cores with big caches, built for low-latency step-by-step work. System DDR5 can reach terabytes on servers, "
                              "but a desktop gets only about 60-100 GB/s, so tokens come slowly once a model spills out of VRAM."},
    {"title": "GPUs", "text": "Thousands of simple cores and very fast memory (GDDR7 or HBM). Ideal for the huge matrix multiplications in AI, "
                              "as long as the model fits in VRAM."},
    {"title": "Unified memory", "text": "Apple Silicon and AMD Ryzen AI Max share one pool of memory between CPU and GPU. "
                                        "Large models fit without a big graphics card, at middling bandwidth."},
    {"title": "NPUs", "text": "Low-power AI engines in Ryzen AI, Core Ultra, Snapdragon and phones (tens of TOPS). Good for always-on small models, "
                              "background blur and transcription; not for large chat models."},
]

RULES = [
    {"id": "capacity", "title": "Memory capacity rule",
     "text": "Model weights plus the KV cache for your context must fit in VRAM. About 0.5 bytes per parameter at 4-bit, 2 bytes at FP16. "
             "If they do not fit, the rest is read over PCIe from system RAM and speed collapses."},
    {"id": "bandwidth", "title": "Memory bandwidth rule",
     "text": "Generating text is bound by memory bandwidth (GB/s): each new token reads all the weights once. "
             "Reading your prompt (prefill) and training are bound by compute (TFLOPS / TOPS)."},
    {"id": "power", "title": "Thermal, power and multi-GPU limits",
     "text": "Leave PSU headroom over the card's TDP (an RTX 5090 is rated 575 W). Cards throttle when hot. "
             "Splitting a model across cards adds PCIe hops; NVLink is much faster than PCIe, but consumer cards no longer have it. "
             "Check how many PCIe lanes each slot really gets."},
]

# ---------------------------------------------------------------- spatial computing
XR = [
    {"name": "Samsung Galaxy XR", "os": "Android XR", "url": "https://www.android.com/xr/",
     "ai": "Gemini Live sees what you see and hear (multimodal).", "input": "Eyes, hands and voice",
     "standards": "OpenXR, WebXR", "privacy": "Camera and eye data go through Android permissions; Gemini features send data to Google when used."},
    {"name": "Apple Vision Pro", "os": "visionOS", "url": "https://www.apple.com/os/visionos/",
     "ai": "Apple Intelligence and Visual Intelligence.", "input": "Eyes, hands and voice",
     "standards": "visionOS SDK (RealityKit); WebXR in Safari", "privacy": "Optic ID iris data stays in the Secure Enclave. Ordinary apps never see the raw passthrough cameras or where you look."},
    {"name": "Meta Quest", "os": "Meta Horizon OS", "url": "https://developers.meta.com/horizon",
     "ai": "Meta AI with vision (Llama models).", "input": "Controllers, hands and voice",
     "standards": "OpenXR, WebXR", "privacy": "Colour passthrough, scene and Guardian room mapping. Apps can ask for passthrough camera access, so check permissions."},
    {"name": "Valve Steam Frame / SteamVR", "os": "SteamOS (Arch Linux based; Arm on the Frame)", "url": "https://store.steampowered.com/steamos",
     "ai": "No built-in cloud assistant. You can add local or self-hosted AI overlays without mandatory telemetry.", "input": "Controllers, eye tracking",
     "standards": "OpenXR via SteamVR", "privacy": "Eye tracking drives Foveated Streaming from a PC over Wi-Fi 6E."},
]
XR_OTHER = [
    {"name": "XREAL", "url": "https://www.xreal.com", "text": "Display glasses tethered to a phone, PC or compute puck; light, with limited sensors."},
    {"name": "HTC VIVE", "url": "https://www.vive.com", "text": "PC VR and business headsets (VIVE Focus). SteamVR and OpenXR."},
    {"name": "Microsoft HoloLens / Windows Mixed Reality", "url": "https://learn.microsoft.com/en-us/hololens/",
     "text": "HoloLens 2 production ended in 2024, and Windows Mixed Reality was removed from Windows 11 24H2. Still found in industry; plan to replace."},
]
XR_LOAD = [
    {"title": "Two high-resolution displays", "text": "Each eye is rendered separately, often at 90 Hz or more: twice the work of a monitor, with a hard frame deadline."},
    {"title": "SLAM tracking", "text": "Cameras and motion sensors map the room and track your head many times a second. It runs all the time, even in menus."},
    {"title": "Multimodal vision AI", "text": "An assistant that looks through the passthrough cameras runs vision models on top of rendering, on a phone-class chip with a small power budget."},
    {"title": "Foveated rendering and streaming", "text": "Eye tracking means only the spot you look at needs full detail. Heavy GPU work can move to a PC, which streams sharp pixels where you look."},
]
XR_THREATS = [
    {"threat": "Gaze and biometric side channels", "risk": "Eye movements, pupil size and body motion can reveal what you type, what interests you, or who you are. "
                                                             "Researchers rebuilt typed text from a Vision Pro avatar's eyes (GAZEploit, 2024).",
     "defend": "Keep the OS updated; don't share gaze or avatar during password entry; give eye tracking only to apps that need it."},
    {"threat": "SLAM room-mapping privacy", "risk": "The 3D room map shows layout, size, furniture and sometimes where valuables are.",
     "defend": "Clear saved spaces you don't need; refuse spatial-data permissions to apps that don't need them; check cloud backup of room maps."},
    {"threat": "Indirect visual prompt injection", "risk": "Text on a poster, screen or sign seen by the passthrough cameras can carry hidden instructions to a multimodal assistant.",
     "defend": "Confirm before an assistant acts (sends, buys, opens links); be careful asking it to 'read this' in public spaces."},
    {"threat": "Sensor permission creep", "risk": "Microphones, cameras, hand and eye data are richer than on a phone, and easy to grant once and forget.",
     "defend": "Review XR app permissions monthly, like the Permissions log on the dashboard."},
    {"threat": "Blue team: 3D SOC views", "risk": "Defenders use XR to see network graphs and alerts spatially. The headset itself then becomes a sensitive endpoint.",
     "defend": "Manage the headset like a work laptop: MDM, updates, no sideloaded apps, a separate account."},
]

# ---------------------------------------------------------------- boards, IoT and industrial
BOARDS = [
    {"name": "Raspberry Pi 5 / Pi 4", "url": "https://www.raspberrypi.com/products/raspberry-pi-5/", "os": "https://www.raspberrypi.com/software/",
     "text": "Arm single-board computers running Raspberry Pi OS (Debian based). The Pi 5 adds a PCIe connector used by AI and NVMe HATs."},
    {"name": "Raspberry Pi Pico / Pico W / Pico 2", "url": "https://www.raspberrypi.com/documentation/microcontrollers/", "os": "https://micropython.org/download/",
     "text": "Microcontrollers (RP2040, RP2350). No operating system: C/C++ SDK or MicroPython. The W models add Wi-Fi and Bluetooth."},
    {"name": "Arduino", "url": "https://www.arduino.cc", "os": "https://docs.arduino.cc",
     "text": "Microcontroller boards and the Arduino IDE. Great for sensors, motors and learning electronics."},
    {"name": "AI HAT+ (13 or 26 TOPS)", "url": "https://www.raspberrypi.com/documentation/accessories/ai-hat-plus.html", "os": "https://github.com/hailo-ai/hailo-apps",
     "text": "Hailo-8L / Hailo-8 accelerator for the Pi 5. Computer vision such as object detection and pose estimation."},
    {"name": "AI HAT+ 2 (40 TOPS)", "url": "https://www.raspberrypi.com/products/ai-hat-plus-2/", "os": "https://github.com/hailo-ai/hailo-apps",
     "text": "Hailo-10H with 8 GB of its own RAM (40 TOPS INT4). Runs small generative models (LLMs, vision-language) on a Pi 5."},
    {"name": "PoE+ HAT", "url": "https://www.raspberrypi.com/products/poe-plus-hat/", "os": "https://www.raspberrypi.com/documentation/accessories/",
     "text": "Power a Pi 5 or Pi 4 over the network cable from a PoE+ switch: one cable for cameras and sensors."},
    {"name": "PiKVM", "url": "https://pikvm.org", "os": "https://docs.pikvm.org",
     "text": "Keyboard, video and mouse over the network, down to the BIOS. Powerful, so change the default passwords, turn on 2FA and never expose it to the internet."},
]
RF_IOT = [
    {"name": "Flipper Zero", "url": "https://docs.flipper.net",
     "text": "Pocket multi-tool for sub-GHz radio, NFC, 125 kHz RFID, infrared and GPIO. Keep the official firmware updated (qFlipper or the mobile app). "
             "Third-party firmware can unlock radio bands that are illegal to transmit on in the UK."},
    {"name": "Raspberry Pi and ESP32 equivalents", "url": "https://docs.espressif.com/projects/esp-idf/en/stable/",
     "text": "A Pi with an RTL-SDR dongle can listen to radio (receive only). ESP32 boards cover Wi-Fi and Bluetooth Low Energy experiments. Only test your own devices."},
    {"name": "Consumer IoT attack surface", "url": "https://www.ncsc.gov.uk/guidance/smart-devices-in-the-home",
     "text": "Smart plugs, switches, IP cameras and iPhone-paired gadgets (HomeKit, Matter): default passwords, old firmware, UPnP port openings and cloud accounts. "
             "Since April 2024 UK law (PSTI) bans universal default passwords on new devices."},
    {"name": "Wi-Fi and phone metadata tracking", "url": "https://support.apple.com/en-gb/102509",
     "text": "Phones broadcast Wi-Fi probe requests and Bluetooth adverts that shops and trackers can log. Private (randomised) MAC addresses on iOS, Android and Windows "
             "make this harder: keep them on, forget networks you no longer use, and turn on unwanted-tracker alerts."},
]
ICS = [
    {"title": "What a PLC is", "text": "A programmable logic controller runs machines, pumps and building systems in a tight loop. Many were designed before the internet and trust whatever talks to them."},
    {"title": "Separate OT from IT", "text": "Put controllers in their own zones with firewalled conduits (Purdue model, IEC 62443). Office laptops and the internet should never reach a PLC directly."},
    {"title": "Harden the controller", "text": "Change default passwords, turn off unused web, SNMP and programming services, use the physical RUN key switch, and only install signed firmware."},
    {"title": "Remote access", "text": "Go through a jump host with multi-factor sign-in and logging; no direct VPN to the controller network, no exposed remote desktop."},
    {"title": "Watch and back up", "text": "Passive monitoring spots new devices and unusual commands. Keep offline backups of the PLC programs to recover after an incident."},
]
ICS_LINKS = [
    {"name": "NCSC: operational technology", "url": "https://www.ncsc.gov.uk/collection/operational-technology"},
    {"name": "CISA: industrial control systems", "url": "https://www.cisa.gov/topics/industrial-control-systems"},
    {"name": "ISA/IEC 62443 series", "url": "https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards"},
]


# ---------------------------------------------------------------- Node-RED on a Raspberry Pi
# Checked December 2026: Node-RED 5.0.x (needs Node.js 22.9+, 24 recommended), FlowFuse Dashboard (Dashboard 2.0) 1.38.
# The example flow below was deployed and tested in Node-RED 5.0.10 with @flowfuse/node-red-dashboard 1.38.0.
NODERED_FLOW = '[{"id":"51d000b96a78945b","type":"tab","label":"DeezAI: room dashboard","disabled":false,"info":"Example from the DeezAI Hardware lab. Simulated temperature every 5 s to a gauge and chart, a lamp switch, a clear button. On a Raspberry Pi, swap the simulated sensor for a real one and wire the switch to a GPIO output."},{"id":"528dec815b799338","type":"comment","z":"51d000b96a78945b","name":"Open the dashboard at http://<pi>:1880/dashboard","info":"Install @flowfuse/node-red-dashboard first (Menu > Manage palette > Install).","x":220,"y":40,"wires":[]},{"id":"15e8ceacd09bd640","type":"inject","z":"51d000b96a78945b","name":"every 5 s","props":[{"p":"topic","vt":"str"}],"repeat":"5","crontab":"","once":true,"onceDelay":"1","topic":"temperature","x":130,"y":100,"wires":[["249e74735d79e16b"]]},{"id":"249e74735d79e16b","type":"function","z":"51d000b96a78945b","name":"Simulated sensor (replace with a real one on a Pi)","func":"// On a Raspberry Pi: replace this node with a BME280 or DHT22 node and keep the outputs.\\nmsg.payload = Math.round((19 + Math.random() * 4) * 10) / 10;\\nreturn msg;","outputs":1,"timeout":0,"noerr":0,"initialize":"","finalize":"","libs":[],"x":390,"y":100,"wires":[["08268b3ffe55c4fa","a8070155e10772c5","d3478b3f0c3816c7"]]},{"name":"","group":"0838cdbd120d746a","order":1,"value":"payload","valueType":"msg","width":3,"height":3,"gtype":"gauge-half","gstyle":"needle","title":"Temperature","alwaysShowTitle":false,"floatingTitlePosition":"top-left","units":"°C","icon":"","prefix":"","suffix":"","segments":[{"from":"0","color":"#3FB4C2"},{"from":"18","color":"#5cd65c"},{"from":"26","color":"#ffc800"},{"from":"30","color":"#ea5353"}],"sizeThickness":16,"sizeGap":4,"sizeKeyThickness":8,"styleRounded":true,"styleGlow":false,"className":"","z":"51d000b96a78945b","min":0,"max":40,"x":700,"y":80,"wires":[],"type":"ui-gauge","id":"08268b3ffe55c4fa"},{"group":"0838cdbd120d746a","name":"","label":"Last hour","chartType":"line","category":"topic","categoryType":"msg","xAxisLabel":"","xAxisProperty":null,"xAxisPropertyType":"timestamp","xAxisType":"time","xAxisFormat":"","xAxisFormatType":"auto","xmin":"","xmax":"","yAxisLabel":"°C","yAxisProperty":"payload","yAxisPropertyType":"msg","ymin":"0","ymax":"40","bins":10,"action":"append","stackSeries":false,"pointShape":"circle","pointRadius":4,"showLegend":true,"removeOlder":1,"removeOlderUnit":"3600","removeOlderPoints":"720","colors":["#0095FF","#FF0000","#FF7F0E","#2CA02C","#A347E1","#D62728","#FF9896","#9467BD","#C5B0D5"],"textColor":["#666666"],"textColorDefault":true,"gridColor":["#e5e5e5"],"gridColorDefault":true,"width":6,"height":4,"className":"","interpolation":"linear","z":"51d000b96a78945b","order":2,"x":690,"y":140,"wires":[[]],"type":"ui-chart","id":"a8070155e10772c5"},{"group":"0838cdbd120d746a","order":3,"width":6,"height":1,"name":"","label":"Last reading (°C)","format":"{{msg.payload}}","layout":"row-spread","style":false,"font":"Helvetica","fontSize":16,"color":"#717171","wrapText":false,"className":"","value":"payload","valueType":"msg","z":"51d000b96a78945b","x":700,"y":200,"wires":[],"type":"ui-text","id":"d3478b3f0c3816c7"},{"name":"Desk lamp","label":"Desk lamp","group":"cf49a357d40964b8","order":1,"width":3,"height":1,"passthru":false,"decouple":false,"topic":"topic","topicType":"msg","style":"","className":"","layout":"row-spread","clickableArea":"switch","onvalue":"true","onvalueType":"bool","onicon":"","oncolor":"","offvalue":"false","offvalueType":"bool","officon":"","offcolor":"","z":"51d000b96a78945b","x":130,"y":280,"wires":[["f87ee8ddda68acd8"]],"type":"ui-switch","id":"39062c57f3652a03"},{"id":"f87ee8ddda68acd8","type":"debug","z":"51d000b96a78945b","name":"Lamp (wire to rpi-gpio out, pin 11 / GPIO17)","active":true,"tosidebar":true,"console":true,"tostatus":true,"complete":"payload","targetType":"msg","statusVal":"payload","statusType":"auto","x":450,"y":280,"wires":[]},{"group":"cf49a357d40964b8","name":"Clear chart","order":2,"width":3,"height":1,"emulateClick":false,"tooltip":"","color":"","bgcolor":"","className":"","icon":"","iconPosition":"left","payload":"[]","payloadType":"json","topic":"topic","topicType":"msg","buttonColor":"","textColor":"","iconColor":"","enableClick":true,"enablePointerdown":false,"pointerdownPayload":"","pointerdownPayloadType":"str","enablePointerup":false,"pointerupPayload":"","pointerupPayloadType":"str","z":"51d000b96a78945b","label":"Clear chart","x":130,"y":340,"wires":[["a8070155e10772c5"]],"type":"ui-button","id":"2b9d78ee49d681cc"},{"path":"/dashboard","appIcon":"","includeClientData":true,"acceptsClientConfig":["ui-notification","ui-control"],"showPathInSidebar":false,"headerContent":"page","navigationStyle":"default","titleBarStyle":"default","showReconnectNotification":true,"notificationDisplayTime":1,"showDisconnectNotification":true,"allowInstall":true,"name":"DeezAI dashboard","type":"ui-base","id":"52634c3b8b6b0554"},{"colors":{"surface":"#16606B","primary":"#16606B","bgPage":"#f4f7f7","groupBg":"#ffffff","groupOutline":"#d4dede"},"sizes":{"density":"default","pagePadding":"12px","groupGap":"12px","groupBorderRadius":"4px","widgetGap":"12px"},"name":"DeezAI teal","type":"ui-theme","id":"c400fca7251a9657"},{"ui":"52634c3b8b6b0554","path":"/room","icon":"home","layout":"grid","theme":"c400fca7251a9657","breakpoints":[{"name":"Default","px":0,"cols":3},{"name":"Tablet","px":576,"cols":6},{"name":"Small Desktop","px":768,"cols":9},{"name":"Desktop","px":1024,"cols":12}],"tabs":[],"untabbedGroups":"tabs","order":1,"className":"","visible":"true","disabled":"false","name":"Room","type":"ui-page","id":"284b293d72071e19"},{"page":"284b293d72071e19","width":6,"height":1,"order":1,"showTitle":true,"className":"","visible":true,"disabled":false,"groupType":"default","keepLoaded":false,"tab":"","name":"Climate","type":"ui-group","id":"0838cdbd120d746a"},{"page":"284b293d72071e19","width":6,"height":1,"order":2,"showTitle":true,"className":"","visible":true,"disabled":false,"groupType":"default","keepLoaded":false,"tab":"","name":"Controls","type":"ui-group","id":"cf49a357d40964b8"}]'

NODERED = {
    "version": "Node-RED 5.0 (June 2026; 4.1 still gets fixes) · Dashboard 2.0 (@flowfuse/node-red-dashboard)",
    "w5": [
        {"q": "What", "a": "A free, open-source tool (OpenJS Foundation) for wiring things together in the browser: drag nodes onto a canvas, join them with wires, press Deploy. Sensors, GPIO pins, MQTT, HTTP, databases, email and AI services all become boxes you connect."},
        {"q": "Who", "a": "Makers, students, home-automation fans, and factories (it is common on industrial gateways and PLC edge boxes). Made by IBM in 2013, now run by the OpenJS Foundation; FlowFuse sells hosting and the Dashboard."},
        {"q": "Why", "a": "Build a working sensor, alarm or dashboard in minutes with almost no code; add JavaScript in a Function node when you need it."},
        {"q": "Where", "a": "On a Raspberry Pi next to the hardware (best for GPIO and sensors), on a PC or server, in Docker, or in the cloud."},
        {"q": "When", "a": "Prototypes, school projects, home monitoring, and small industrial jobs: collecting PLC data with Modbus or OPC UA and showing it on a screen."},
        {"q": "How", "a": "A Node.js program that serves an editor on port 1880. Messages (msg objects with a payload) flow from node to node; flows are saved as JSON in ~/.node-red/flows.json."},
    ],
    "install": [
        {"step": "Prepare the Pi", "text": "Raspberry Pi OS 64-bit on a Pi 3, 4 or 5 (Pi Zero and Pi 1 are armv6 and are no longer supported). Update it, and install the build tools the installer uses.",
         "cmd": "sudo apt update && sudo apt full-upgrade -y\nsudo apt install -y build-essential git curl"},
        {"step": "Run the official installer", "text": "It installs Node.js (22 LTS if missing) and Node-RED as a service, and offers to set up a login. Answer yes to the security questions.",
         "cmd": "bash <(curl -sL https://github.com/node-red/linux-installers/releases/latest/download/install-update-nodered-deb)"},
        {"step": "Start it, and start it at boot", "text": "node-red-start shows the log (Ctrl+C leaves it running). Enable the service so it comes back after a reboot.",
         "cmd": "node-red-start\nsudo systemctl enable nodered.service\nnode-red-log            # watch the log later\nnode-red-restart        # after changing settings"},
        {"step": "Open the editor", "text": "On the Pi: http://localhost:1880. From another computer on the same network: http://<pi-name>.local:1880 or its address from hostname -I.",
         "cmd": "hostname -I"},
        {"step": "Your first flow", "text": "Drag an inject node and a debug node onto the canvas, wire them, press Deploy, click the inject button: the message appears in the Debug sidebar. That is the whole idea; everything else is more nodes."},
        {"step": "Add Pi and sensor nodes", "text": "Menu > Manage palette > Install. Useful: node-red-node-pi-gpio (pins), node-red-contrib-bme280 or a DHT node (temperature), node-red-contrib-modbus (PLCs), MQTT is built in (pair it with the Mosquitto broker).",
         "cmd": "sudo apt install -y mosquitto mosquitto-clients   # optional MQTT broker on the Pi"},
    ],
    "dashboard": [
        {"step": "Install Dashboard 2.0", "text": "Menu > Manage palette > Install, search node-red-dashboard and install @flowfuse/node-red-dashboard (not the old node-red-dashboard, which is deprecated)."},
        {"step": "Understand the four layers", "text": "ui-base (the whole app, at /dashboard) > ui-page (a tab in the menu) > ui-group (a card on the page) > widgets (gauge, chart, text, switch, button, slider, form, table, template). Each widget is told which group it sits in."},
        {"step": "Feed widgets with messages", "text": "Anything wired into a gauge, chart or text sets its value from msg.payload; charts use msg.topic for the line name. Widgets such as switches and buttons send a message out when someone uses them."},
        {"step": "Import the DeezAI example", "text": "Download the flow below, then Menu > Import > select a file > Import > Deploy. It makes a Room page: a simulated temperature every 5 s to a gauge, a one-hour chart and a reading, plus a lamp switch and a Clear chart button."},
        {"step": "Open it", "text": "http://<pi-name>.local:1880/dashboard. On a phone, use the browser's Add to Home Screen: Dashboard 2.0 is a web app (PWA), so it opens like an app."},
        {"step": "Make it real on a Pi", "text": "Replace the Simulated sensor node with a BME280 or DHT22 node, and wire the lamp switch's output to an rpi-gpio out node (for example GPIO17, physical pin 11) driving an LED through a 330 Ω resistor or a relay HAT."},
    ],
    "secure": [
        {"title": "A login for the editor", "text": "The editor can run any code on the Pi (Function and exec nodes), so it must have a password. The installer offers it; or run node-red admin init. To add a user by hand, make a hash and put it in adminAuth in ~/.node-red/settings.js.",
         "cmd": "node-red admin hash-pw\n# settings.js:\nadminAuth: {\n  type: \"credentials\",\n  users: [{ username: \"admin\", password: \"$2b$08$...hash...\", permissions: \"*\" }]\n},"},
        {"title": "A login for the dashboard", "text": "httpNodeAuth puts a password on the dashboard and any HTTP-in endpoints. Give viewers their own login, separate from the editor's.",
         "cmd": "httpNodeAuth: { user: \"viewer\", pass: \"$2b$08$...hash...\" },"},
        {"title": "Encrypt saved passwords", "text": "Set credentialSecret so flows_cred.json (API keys, MQTT passwords) is encrypted with your own key, and keep a copy of it."},
        {"title": "HTTPS", "text": "Use the https option in settings.js, or (easier) put Caddy or nginx in front for an automatic certificate, so logins are not sent in clear text."},
        {"title": "Never run it as root, never forward port 1880", "text": "The installer runs it as your normal user. Exposed, unprotected Node-RED editors are found and taken over by scanners: that is the same story as the IoT section below."},
        {"title": "Back it up", "text": "Copy ~/.node-red (flows.json, flows_cred.json, settings.js, package.json) or turn on Projects to keep flows in git."},
    ],
    "remote": [
        {"how": "Same Wi-Fi", "setup": "http://<pi-name>.local:1880 (editor) and /dashboard", "good": "At home or in the lab", "risk": "Low with logins on; anyone on the Wi-Fi can try them"},
        {"how": "VPN home (WireGuard, Tailscale)", "setup": "WireGuard on your router or OPNsense (see the Firewall lab), or Tailscale on the Pi and your phone; then use the Pi's VPN address", "good": "The safest everyday remote access; nothing opened to the internet", "risk": "Low"},
        {"how": "SSH tunnel", "setup": "ssh -L 1880:localhost:1880 pi@<pi-address>, then open http://localhost:1880 on your laptop", "good": "Quick admin access when SSH already works", "risk": "Low, if SSH uses keys"},
        {"how": "Reverse proxy or tunnel with a login", "setup": "Cloudflare Tunnel or Caddy with HTTPS and an extra sign-in (SSO, Cloudflare Access) in front of /dashboard only", "good": "Sharing a dashboard with people who cannot use a VPN", "risk": "Medium: keep the editor off it"},
        {"how": "FlowFuse (hosted)", "setup": "The FlowFuse device agent on the Pi links it to FlowFuse Cloud or a self-hosted FlowFuse: remote editing, teams, roles, audit logs", "good": "Several people or many Pis", "risk": "Low; a paid service beyond the free tier"},
        {"how": "Port forwarding 1880", "setup": "Do not", "good": "Never", "risk": "High: the editor is a remote shell on your Pi"},
    ],
    "ideas": [
        "Room climate: BME280 on I2C to a gauge and 24-hour chart, an alert to your phone above 28 °C.",
        "Plant watering: soil-moisture sensor to a relay and pump, with a manual button on the dashboard.",
        "Network watch: ping your router, NAS and printer every minute and show them green or red.",
        "PLC lab: node-red-contrib-modbus reading a PLC simulator (OpenPLC on another Pi), a SCADA-style screen, then try the ICS defences below.",
        "MQTT home: Tasmota or ESPHome plugs publish to Mosquitto, Node-RED shows power use and switches them.",
    ],
    "links": [
        {"name": "Node-RED on Raspberry Pi", "url": "https://nodered.org/docs/getting-started/raspberrypi"},
        {"name": "Securing Node-RED", "url": "https://nodered.org/docs/user-guide/runtime/securing-node-red"},
        {"name": "Dashboard 2.0 documentation", "url": "https://dashboard.flowfuse.com/getting-started.html"},
        {"name": "Node-RED 5.0 release notes", "url": "https://nodered.org/blog/2026/06/09/version-5-0-released"},
        {"name": "Node-RED flow library", "url": "https://flows.nodered.org/"},
    ],
}

# ---------------------------------------------------------------- IoT and ICS: how they get hacked (awareness)
IOT_HACK = {
    "w5": [
        {"q": "Who", "iot": "Botnet builders (Mirai and its many copies), criminals selling DDoS or proxies, stalkers and nosy neighbours, curious teenagers with a search engine for devices.",
         "ics": "Nation-state teams (Stuxnet, Industroyer, Triton, FrostyGoop), state-backed hacktivists (CyberAv3ngers), ransomware gangs that hit the office side, and insiders."},
        {"q": "What", "iot": "Cameras, doorbells, baby monitors, smart plugs and bulbs, TVs, routers, NAS boxes, printers, car apps, smart locks, fitness trackers.",
         "ics": "PLCs, HMIs (the operator screens), SCADA servers, safety systems, building management, remote terminal units in water, power, heating and factories."},
        {"q": "Why", "iot": "Free computing power for DDoS and crypto-mining, a residential IP to hide behind, spying through cameras and microphones, a first step into the home or office network.",
         "ics": "Sabotage and pressure in conflicts, publicity for hacktivists, ransom, and pre-positioning: getting in quietly now to act later."},
        {"q": "Where", "iot": "Anything reachable from the internet (UPnP opened a port, port forwarding, cloud accounts), the home Wi-Fi, and Bluetooth range.",
         "ics": "Controllers left on the internet, remote-access tools for engineers and suppliers, routers at small sites, and the office (IT) network that is joined to the plant (OT)."},
        {"q": "When", "iot": "Within minutes of a new device going online: scanners sweep the whole internet all day. Again within days of every published flaw, on devices nobody updates.",
         "ics": "Often months after first getting in (Lviv: access in 2023, attack in January 2024), timed for the most harm, such as mid-winter or a national event."},
        {"q": "How", "iot": "Default or reused passwords, old firmware with known flaws, open services (Telnet, UPnP, web admin), weak cloud and app accounts, and a flat home network where one device reaches all.",
         "ics": "The same basics, plus protocols with no passwords at all (Modbus, older DNP3 and S7), so whoever can reach the controller can command it."},
    ],
    "iot_paths": [
        {"path": "Default and reused passwords", "how": "Bots try lists of factory passwords on every device they find (Telnet, SSH, web admin).",
         "example": "Mirai (2016) took over hundreds of thousands of cameras and routers this way and knocked big websites offline.", "defend": "Change every password; UK PSTI law has banned universal default passwords on new devices since April 2024."},
        {"path": "Out-of-date firmware", "how": "A published flaw in a camera or router stays open for years on devices that never update.",
         "example": "Router and NAS botnets reuse months-old flaws listed in CISA's Known Exploited Vulnerabilities catalogue.", "defend": "Turn on auto-update; replace devices that are out of support (check the support period PSTI makes makers publish)."},
        {"path": "UPnP and port forwarding", "how": "A device asks the router to open a port, so its admin page or video stream is on the internet.",
         "example": "Device search engines index millions of exposed cameras and admin pages.", "defend": "Turn UPnP off on the router; use the maker's app or a VPN instead of port forwarding."},
        {"path": "Cloud and app accounts", "how": "Stolen or reused passwords for the camera or doorbell app give a live view without touching the device.",
         "example": "Credential-stuffing on smart camera accounts has let strangers watch and talk through home cameras.", "defend": "Unique password plus two-step sign-in on every device account; check the list of shared users."},
        {"path": "The flat home network", "how": "One weak device on the same Wi-Fi can reach laptops, NAS shares and the router.",
         "example": "A casino's network was reportedly entered through an internet-connected fish-tank thermometer.", "defend": "Put IoT on a guest or IoT network or VLAN (see the Firewall lab), block it from your computers."},
        {"path": "Radio: Wi-Fi, Bluetooth, sub-GHz", "how": "Weak pairing, replayable car and gate fob codes, and old Bluetooth stacks can be attacked from nearby.",
         "example": "Replay and relay attacks on keyless cars and garage remotes.", "defend": "Rolling-code remotes, Faraday pouches for car keys, Bluetooth off when not used, firmware updates."},
        {"path": "Hardware ports", "how": "UART, JTAG or a removable flash chip on the board can give a root shell or the firmware to anyone holding the device.",
         "example": "Researchers routinely pull Wi-Fi passwords from second-hand devices.", "defend": "Factory-reset before you sell or bin a device; buy makers that encrypt storage and lock debug ports."},
        {"path": "Supply chain and apps", "how": "Cheap devices with pre-installed malware, or companion apps that over-collect data.",
         "example": "Budget Android TV boxes sold with botnet malware already on them (the BadBox reports).", "defend": "Buy from known makers and shops; check app permissions; watch what the device talks to (DeezAI Network view)."},
    ],
    "ics_paths": [
        {"path": "Controllers on the internet with default passwords", "how": "Scanners find PLCs and HMIs by their ports, then log in with the maker's default.",
         "example": "CyberAv3ngers (Nov 2023 to Jan 2024) defaced internet-facing Unitronics PLCs still on the default password 1111, including at a Pennsylvania water authority, which switched to manual control.",
         "defend": "Never put a controller on the internet; change every default; update to firmware that forces a new password."},
        {"path": "Protocols with no sign-in", "how": "Modbus and other old protocols accept any command from anyone who can reach them.",
         "example": "FrostyGoop (Jan 2024) sent Modbus commands to heating controllers in Lviv, Ukraine: over 600 apartment buildings lost heating for about two days in sub-zero weather.",
         "defend": "Firewall zones and conduits so only the engineering station can reach controllers; deep-packet inspection that allows only expected commands; secure protocol versions where the kit supports them."},
        {"path": "From the office (IT) into the plant (OT)", "how": "Phishing or ransomware on the office side, then a jump into a flat network that reaches SCADA.",
         "example": "Colonial Pipeline (2021): ransomware on IT systems, and the pipeline was shut down as a precaution.", "defend": "Purdue-model separation with a DMZ; separate accounts and passwords for OT; offline backups of PLC programs."},
        {"path": "Remote access for engineers and suppliers", "how": "Always-on remote desktop or VPN into the plant, often shared passwords and no MFA.",
         "example": "Many water and energy advisories name exposed remote access as the way in.", "defend": "Jump host with MFA, access switched on only when needed, every session logged and recorded."},
        {"path": "Edge routers at small sites", "how": "Unpatched routers at substations, pumping stations and boiler houses are taken over to reach the controllers behind them.",
         "example": "The Lviv attackers first got in through a vulnerable internet-facing router, according to the investigators.", "defend": "Patch and harden edge devices; alert on new routes and unexpected admin logins."},
        {"path": "Removable media and laptops", "how": "Infected USB sticks or engineering laptops carry malware past an air gap.",
         "example": "Stuxnet (found 2010) crossed into Iran's Natanz enrichment plant and changed centrifuge speeds while showing operators normal readings.",
         "defend": "Scan-and-sanitise kiosks for USB, dedicated engineering laptops, application allow-listing."},
        {"path": "Safety systems", "how": "Attackers reprogram the safety instrumented system that is meant to stop a disaster.",
         "example": "Triton / Trisis (2017) targeted the safety controllers at a petrochemical plant in Saudi Arabia and tripped it into shutdown.", "defend": "Physical key switch in RUN, never PROGRAM, separate safety network, alerts on any safety-controller change."},
        {"path": "Grid control software", "how": "Malware that speaks power-grid protocols opens breakers directly.",
         "example": "Ukraine 2015 (remote control of operator screens) and 2016 (Industroyer) caused power cuts.", "defend": "Network monitoring that knows normal grid commands, manual fallback drills, segmentation of control centres."},
    ],
    "chain": [
        {"stage": "1. Get into IT", "text": "Phishing, stolen VPN password, exposed remote access or an edge router."},
        {"stage": "2. Find the way to OT", "text": "Map the network, find the engineering workstation, historian or a dual-homed server."},
        {"stage": "3. Learn the process", "text": "Steal PLC programs and diagrams, watch for weeks: what is normal, what would hurt."},
        {"stage": "4. Act", "text": "Send commands, change set-points or firmware, blind the operator screens, hit safety systems."},
        {"stage": "5. Defenders' chances", "text": "Every stage leaves traces: MFA and patching stop stage 1, segmentation stops 2, monitoring catches 3, key switches and safety design limit 4."},
    ],
    "home_check": [
        "List every connected device in the house (DeezAI Nearby devices and Household help) and who looks after each one.",
        "Change any default password; turn on two-step sign-in for each device's app account.",
        "Turn on auto-update; retire devices the maker no longer supports.",
        "Router: turn UPnP off, remove port forwards you do not need, update its firmware, change its admin password.",
        "Put cameras, plugs and TVs on a guest or IoT network so they cannot reach your laptops.",
        "Look up your own public IP address on a device search engine to see what the internet sees (only your own address).",
        "Factory-reset devices before selling or recycling them.",
    ],
    "links": [
        {"name": "NCSC: smart devices in the home", "url": "https://www.ncsc.gov.uk/guidance/smart-devices-in-the-home"},
        {"name": "UK PSTI regime (product security)", "url": "https://www.gov.uk/government/publications/the-uk-product-security-and-telecommunications-infrastructure-product-security-regime"},
        {"name": "CISA: Unitronics PLC advisory AA23-335A", "url": "https://www.cisa.gov/news-events/cybersecurity-advisories/aa23-335a"},
        {"name": "Dragos: FrostyGoop", "url": "https://hub.dragos.com/hubfs/Reports/Dragos-FrostyGoop-ICS-Malware-Intel-Brief-0724_.pdf"},
        {"name": "MITRE ATT&CK for ICS", "url": "https://attack.mitre.org/matrices/ics/"},
        {"name": "CISA Known Exploited Vulnerabilities", "url": "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"},
    ],
}

# ---------------------------------------------------------------- build your own lab: Proxmox VE
PROXMOX = {
    "version": "Proxmox VE 9.3 (25 November 2026, Debian 13.8, OpenZFS 2.4). Proxmox VE 8 stopped getting security fixes in August 2026.",
    "plans": [
        {"title": "One computer", "when": "Start here. An old desktop or a mini PC is enough.",
         "text": "Install Proxmox on it and run your VMs and containers from its web page. Back up to a USB disk or a NAS."},
        {"title": "Two computers", "when": "A cluster, plus a tie-breaker.",
         "text": "Two nodes need a third vote to stay in charge when one is off: a QDevice on a Raspberry Pi or any small Linux box. Move VMs between them; replicate ZFS for quick recovery."},
        {"title": "Three or more", "when": "A real cluster with high availability.",
         "text": "Three nodes keep quorum when one fails, so HA can restart its VMs on another node. With fast networking (10 GbE) and at least one spare SSD per node, Ceph gives you shared storage."},
    ],
    "hardware": [
        "64-bit Intel or AMD CPU with virtualisation (VT-x / AMD-V) turned on in the BIOS; VT-d / AMD-Vi (IOMMU) too if you want to pass a GPU or network card to a VM.",
        "Memory: 16 GB works, 32 GB or more is comfortable. ZFS uses spare memory as a cache.",
        "Disks: a small SSD for Proxmox and a separate SSD/NVMe for VMs. For ZFS mirrors or Ceph, SSDs with power-loss protection last far longer.",
        "Network: one port works; two is better (one for management and the cluster, one for VMs and storage). Ceph wants 10 GbE.",
        "Same Proxmox version on every node; a small UPS so a power cut does not corrupt disks.",
    ],
    "steps": [
        {"title": "Download and check", "text": "Get the Proxmox VE ISO from proxmox.com and check its SHA-256 against the download page.",
         "links": [["Proxmox downloads", "https://www.proxmox.com/en/downloads"]]},
        {"title": "Make a USB stick", "text": "Write the ISO with balenaEtcher or Ventoy (Rufus in DD mode also works).",
         "links": [["balenaEtcher", "https://etcher.balena.io"], ["Ventoy", "https://www.ventoy.net"]]},
        {"title": "Install", "text": "Boot from USB and follow the installer. Choose the final hostname and a fixed IP address now: they cannot be changed once the node is in a cluster. Pick ZFS (mirror) if you have two identical disks.",
         "links": [["Installation guide", "https://pve.proxmox.com/wiki/Installation"]]},
        {"title": "Open the web page", "text": "From another computer, go to https://<the IP>:8006 and sign in as root. Add a normal admin user with two-factor sign-in, and use that from now on.",
         "links": [["User management and 2FA", "https://pve.proxmox.com/wiki/User_Management"]]},
        {"title": "Updates without a subscription", "text": "Switch to the free no-subscription repository, then update. The subscription pop-up is only a reminder.",
         "cmd": "apt update && apt full-upgrade", "links": [["Package repositories", "https://pve.proxmox.com/wiki/Package_Repositories"]]},
        {"title": "Network", "text": "vmbr0 is a bridge that puts VMs on your network. Tick VLAN aware to keep lab VMs on their own VLANs.",
         "links": [["Network configuration", "https://pve.proxmox.com/wiki/Network_Configuration"], ["Software-defined networking (SDN)", "https://pve.proxmox.com/pve-docs/chapter-pvesdn.html"]]},
        {"title": "Storage", "text": "Add where VMs, ISOs and backups live (see the storage table). Upload ISOs into local storage.",
         "links": [["Storage", "https://pve.proxmox.com/wiki/Storage"]]},
        {"title": "First VM and container", "text": "Create a VM from an ISO, or a light LXC container from a template. Take a snapshot before you experiment.",
         "links": [["Linux containers", "https://pve.proxmox.com/wiki/Linux_Container"], ["QEMU/KVM VMs", "https://pve.proxmox.com/wiki/Qemu/KVM_Virtual_Machines"]]},
        {"title": "Backups", "text": "Schedule backups to another disk, a NAS, or a Proxmox Backup Server (deduplicated, can be another small box).",
         "links": [["Backup and restore", "https://pve.proxmox.com/wiki/Backup_and_Restore"], ["Proxmox Backup Server", "https://www.proxmox.com/en/products/proxmox-backup-server/overview"]]},
    ],
    "storage": [
        {"name": "LVM-thin (local-lvm)", "nodes": "1", "good": "Default, simple, fast, snapshots.", "watch": "Only on that node; no live migration without copying."},
        {"name": "ZFS", "nodes": "1+", "good": "Mirrors, checksums, snapshots, compression; replication between nodes every few minutes.", "watch": "Wants plenty of RAM and good SSDs."},
        {"name": "NFS / SMB from a NAS", "nodes": "1+", "good": "Shared storage for migration and HA; easy backups.", "watch": "The NAS becomes a single point of failure; use a fast network."},
        {"name": "Ceph", "nodes": "3+", "good": "Shared, self-healing storage built from the nodes' own disks.", "watch": "Needs 3+ nodes, 10 GbE or faster and at least one disk per node for it."},
        {"name": "Proxmox Backup Server", "nodes": "any", "good": "Fast, deduplicated, encrypted backups and file-level restore.", "watch": "Keep it on a separate machine or disk."},
    ],
    "network": [
        {"title": "Bridges", "text": "Each bridge (vmbr0, vmbr1…) is a virtual switch. Tie vmbr0 to your home network; make vmbr1 with no physical port for an isolated lab."},
        {"title": "VLANs", "text": "With a VLAN-aware bridge and a managed switch, give each VM a VLAN tag: home, servers, lab, CTF."},
        {"title": "Isolate risky VMs", "text": "Put CTF boxes, malware samples and vulnerable targets on an isolated bridge or VLAN behind a firewall VM (OPNsense), never on your home network."},
        {"title": "Cluster network", "text": "Corosync (the cluster heartbeat) needs low latency: give it its own port or VLAN, away from storage and backups, and add a second link as a fallback."},
        {"title": "Firewall", "text": "Turn on the Proxmox firewall at datacenter, node and VM level. Never expose port 8006 to the internet: use a VPN such as WireGuard."},
    ],
    "cluster": [
        {"title": "Before you start", "text": "Same Proxmox version on every node, final hostnames and IPs, clocks in sync, and nodes that can reach each other on the cluster network."},
        {"title": "Create on the first node", "cmd": "pvecm create homelab", "text": "Or Datacenter → Cluster → Create Cluster in the web page."},
        {"title": "Join the others", "cmd": "pvecm add <IP of the first node>", "text": "Or Join Cluster using the join information from the first node. Join nodes with no VMs on them."},
        {"title": "Check", "cmd": "pvecm status", "text": "Look for Quorate: Yes and one vote per node."},
        {"title": "Two nodes? Add a QDevice", "cmd": "# on the Pi or small box\napt install corosync-qnetd\n# on every Proxmox node\napt install corosync-qdevice\n# on one node\npvecm qdevice setup <IP of the Pi>",
         "text": "Gives the third vote so one node can keep running when the other is off."},
        {"title": "High availability", "text": "Needs 3 votes and shared or replicated storage. Add VMs to HA and they restart on another node if theirs fails."},
    ],
    "cluster_links": [
        ["Cluster manager (pvecm)", "https://pve.proxmox.com/wiki/Cluster_Manager"],
        ["High availability", "https://pve.proxmox.com/wiki/High_Availability"],
        ["Ceph on Proxmox", "https://pve.proxmox.com/wiki/Deploy_Hyper-Converged_Ceph_Cluster"],
        ["ZFS on Linux", "https://pve.proxmox.com/wiki/ZFS_on_Linux"],
        ["Storage replication", "https://pve.proxmox.com/wiki/Storage_Replication"],
    ],
    "ideas": [
        {"name": "Firewall and VLAN lab", "text": "OPNsense or pfSense as a router VM between isolated lab VLANs and the internet: see the Firewall lab below.", "url": "https://opnsense.org/download/"},
        {"name": "Home SOC", "text": "Wazuh collecting logs from your lab VMs, with alerts you can practise on.", "url": "https://documentation.wazuh.com/current/quickstart.html"},
        {"name": "CTF and attack lab", "text": "Kali plus deliberately vulnerable VMs on an isolated bridge (see the CTF corner for ISOs).", "url": "https://www.kali.org/get-kali/#kali-virtual-machines"},
        {"name": "Local AI box", "text": "Pass a GPU through to a VM or container for Ollama; size it with the calculator above.", "url": "https://pve.proxmox.com/wiki/PCI_Passthrough"},
        {"name": "Network emulation", "text": "GNS3 or EVE-NG in a VM to go beyond Packet Tracer with real router images.", "url": "https://docs.gns3.com/docs/"},
    ],
    "links": [
        ["Proxmox VE admin guide", "https://pve.proxmox.com/pve-docs/pve-admin-guide.html"],
        ["Release notes and roadmap", "https://pve.proxmox.com/wiki/Roadmap"],
        ["Firewall", "https://pve.proxmox.com/wiki/Firewall"],
        ["Community forum", "https://forum.proxmox.com"],
    ],
}

# ---------------------------------------------------------------- firewall lab: OPNsense and pfSense
FIREWALL = {
    "versions": "OPNsense 26.7 (image of July 2026, updated through November 2026; 27.1 due January 2027) and pfSense CE 2.9.0 (August 2026).",
    "compare": [
        ["Based on", "FreeBSD", "FreeBSD"],
        ["Made by", "Deciso (Netherlands), open source", "Netgate (USA); CE is the free community edition, Plus the commercial one"],
        ["Updates", "Two big releases a year (January, July) and frequent small updates", "Fewer, larger CE releases"],
        ["Look", "Modern web interface, built-in live log view and dashboards", "Classic, very widely documented interface"],
        ["Intrusion detection", "Suricata built in (IDS, then IPS)", "Suricata or Snort as packages"],
        ["VPN", "WireGuard, OpenVPN, IPsec", "WireGuard, OpenVPN, IPsec"],
        ["Extras", "Plugins, including a Wazuh agent to send logs to your SOC", "Packages such as pfBlockerNG for block lists"],
        ["Pick it if", "You want frequent updates and a tidy interface", "You follow a course, book or video that uses pfSense"],
    ],
    "topology": [
        {"zone": "Internet", "net": "your home router", "note": "WAN side"},
        {"zone": "WAN (vmbr0)", "net": "home network, DHCP", "note": "firewall's outside leg"},
        {"zone": "Firewall VM", "net": "OPNsense or pfSense", "note": "routes, filters, logs"},
        {"zone": "LAN (vmbr1)", "net": "10.10.10.0/24", "note": "admin PCs and the web interface"},
        {"zone": "VLAN 20 servers", "net": "10.10.20.0/24", "note": "Wazuh, file server, AD"},
        {"zone": "VLAN 30 lab / CTF", "net": "10.10.30.0/24", "note": "internet only, never your home"},
        {"zone": "VLAN 40 isolated", "net": "10.10.40.0/24", "note": "malware and targets: no internet"},
    ],
    "steps": [
        {"title": "Make an inside network in Proxmox", "text": "Create a bridge vmbr1 with no physical port and tick VLAN aware. Only VMs connect to it."},
        {"title": "Download the installer", "text": "OPNsense: the dvd (ISO) image for amd64. pfSense CE: the Netgate installer. Check the SHA-256.",
         "links": [["OPNsense download", "https://opnsense.org/download/"], ["pfSense CE download", "https://www.pfsense.org/download/"]]},
        {"title": "Create the VM", "text": "2 vCPU, 2-4 GB RAM, 20 GB disk, two VirtIO network cards: net0 on vmbr0 (WAN), net1 on vmbr1 (LAN). Boot the ISO."},
        {"title": "Install", "text": "OPNsense: log in as installer / opnsense and follow the menu. pfSense: follow the installer. Choose ZFS if offered."},
        {"title": "Assign interfaces", "text": "At the console set WAN = vtnet0 (gets an address from home), LAN = vtnet1 with 10.10.10.1/24 and DHCP on."},
        {"title": "First login", "text": "From a VM on vmbr1 open https://10.10.10.1. Defaults: OPNsense root / opnsense, pfSense admin / pfsense. Change the password straight away, then update the firmware."},
        {"title": "VLANs", "text": "Add VLANs 20, 30 and 40 on the LAN card, give each an address (10.10.x.1/24) and DHCP. Tag lab VMs in Proxmox with the same VLAN number."},
        {"title": "Rules", "text": "Make an alias RFC1918 (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16). Lab VLAN: block to RFC1918, then allow to anything (internet only). Isolated VLAN: block all. Turn on logging for blocks."},
        {"title": "Intrusion detection", "text": "Turn on Suricata on the WAN and lab interfaces in detect-only (IDS) mode first, read the alerts for a week, then switch chosen rules to block (IPS)."},
        {"title": "VPN and logs", "text": "WireGuard for reaching the lab from outside (never open the web interface to the internet). Send logs to Wazuh with remote syslog or the OPNsense Wazuh agent plugin."},
    ],
    "exercises": [
        "From a lab VM, ping 10.10.10.1 and a home device: the second should be blocked and logged.",
        "Run nmap from the lab VLAN against the servers VLAN and find the blocks in the live log.",
        "Add a DNS block list (OPNsense Unbound blocklists / pfBlockerNG) and watch ad and tracker lookups fail.",
        "Trigger a Suricata test alert: curl http://testmynids.org/uid/index.html from a lab VM.",
        "Back up the firewall configuration (an XML file), break something, then restore it.",
    ],
    "links": [
        ["OPNsense documentation", "https://docs.opnsense.org/"],
        ["OPNsense install guide", "https://docs.opnsense.org/manual/install.html"],
        ["pfSense documentation", "https://docs.netgate.com/pfsense/en/latest/"],
        ["pfSense on Proxmox", "https://docs.netgate.com/pfsense/en/latest/recipes/virtualize-proxmox-ve.html"],
        ["OPNsense forum", "https://forum.opnsense.org/"],
        ["Netgate forum", "https://forum.netgate.com/"],
    ],
}

def report():
    from . import connectors
    from . import hak5kit
    from . import powerguide
    from . import rackguide
    from . import slmguide
    return {"power": powerguide.report(), "connectors": connectors.report(), "racks": rackguide.report(), "slm": slmguide.report(), "hak5": hak5kit.report("hardware"), "updated": UPDATED, "calc": CALC, "examples": rule_examples(), "silicon": SILICON, "ecosystems": ECOSYSTEMS,
            "cpu_vs_gpu": CPU_VS_GPU, "rules": RULES, "xr": XR, "xr_other": XR_OTHER, "xr_load": XR_LOAD, "xr_threats": XR_THREATS,
            "boards": BOARDS, "rf_iot": RF_IOT, "ics": ICS, "ics_links": ICS_LINKS, "iot_hack": IOT_HACK, "nodered": dict(NODERED, flow=NODERED_FLOW), "proxmox": PROXMOX, "firewall": FIREWALL}
