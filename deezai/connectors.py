# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Connectors and cables (#110): the Hardware lab's guide and the Index's Connectors section.

Every drawing is DeezAI's own simple outline of a connector's face, built from shapes and drawn in the page; nothing is
copied from other charts or pictures. Text is DeezAI's own plain words. No shops or brands are recommended.

Drawing primitives (in a 120 x 70 box): ["r", x, y, w, h, rx] outline rectangle, ["f", x, y, w, h, rx] filled rectangle,
["o", cx, cy, r] outline circle, ["d", cx, cy, r] filled dot, ["p", path] outline path, ["q", path] filled path,
["t", x, y, text] small label.
"""


def _dots(x0, y, n, step, r=1.6):
    return [["d", round(x0 + i * step, 1), y, r] for i in range(n)]


def _dsub(top, bottom, w, rows=2):
    """A D-sub (D-shaped) shell with pins: top and bottom row counts, shell width."""
    x0, x1 = 60 - w / 2, 60 + w / 2
    shell = ["p", f"M{x0} 18 L{x1} 18 L{x1 - 6} 52 L{x0 + 6} 52 Z"]
    out = [shell]
    gap_t = (w - 16) / max(top - 1, 1)
    out += _dots(x0 + 8, 28, top, gap_t)
    if rows == 3:
        out += _dots(x0 + 10, 36, bottom, (w - 20) / max(bottom - 1, 1))
        out += _dots(x0 + 12, 44, top, (w - 24) / max(top - 1, 1))
    else:
        out += _dots(x0 + 8 + gap_t / 2, 42, bottom, gap_t)
    return out


G_USB, G_NET, G_RF, G_VIDEO, G_AUDIO, G_DATA, G_POWER, G_LAB = (
    "USB and phone", "Network and telecom", "Coaxial and radio", "Video", "Audio", "Computer data and older ports",
    "Mains and DC power", "Lab boards and industrial")

# (id, name, group, also called, used for, plug (male) / socket (female), typical speed or rating, note, drawing)
CONNECTORS = [
    # ------------------------------------------------------------------ USB and phone
    ("usb-a", "USB-A", G_USB, "USB Type-A", "computers, chargers, keyboards, memory sticks",
     "plug on the cable; socket on the computer or charger", "USB 2.0 480 Mb/s (black or white tongue); USB 3.x 5-20 Gb/s (often a blue tongue, 9 contacts)",
     "Security: a USB stick can pretend to be a keyboard and type commands ('BadUSB'). Never plug in a stick you found.",
     [["r", 30, 22, 60, 26, 2], ["f", 36, 30, 48, 8, 1]]),
    ("usb-b", "USB-B (printer cable)", G_USB, "USB Type-B", "printers, scanners, some audio interfaces",
     "square plug with a bevelled top on the device end; USB-A at the computer end", "USB 2.0 480 Mb/s (a taller USB 3.0 version exists)",
     "Security: network printers keep copies of documents in memory. Wipe one before it leaves the building.",
     [["p", "M44 23 L52 14 L68 14 L76 23 L76 56 L44 56 Z"], ["f", 52, 27, 16, 21, 1]]),
    ("usb-mini", "Mini-USB", G_USB, "Mini-B", "older cameras, sat navs, controllers",
     "small trapezoid plug", "USB 2.0 480 Mb/s", "Mostly replaced by Micro-USB and then USB-C.",
     [["p", "M38 24 L82 24 L82 40 L74 48 L46 48 L38 40 Z"], ["f", 46, 32, 28, 6, 1]]),
    ("usb-micro", "Micro-USB", G_USB, "Micro-B", "older Android phones, power banks, Raspberry Pi Zero power",
     "thin trapezoid plug; only fits one way up", "USB 2.0 480 Mb/s; charging usually 5 V up to 2 A",
     "The plug wears out easily; a loose one causes charging faults.",
     [["p", "M34 28 L86 28 L86 36 L78 44 L42 44 L34 36 Z"], ["f", 42, 33, 36, 4, 1]]),
    ("usb-c", "USB-C", G_USB, "USB Type-C", "phones, laptops, tablets, Raspberry Pi 4 and 5, docks, monitors",
     "oval plug that fits either way up; the same shape at both ends", "USB 2.0 up to USB4 (40 or 80 Gb/s); power up to 240 W with Power Delivery",
     "The same plug is used by charge-only cables and full data cables: the speed and power depend on the cable. See Power supplies.",
     [["r", 30, 25, 60, 20, 10], ["f", 40, 32, 40, 6, 3]]),
    ("lightning", "Lightning", G_USB, "Apple Lightning", "iPhones up to iPhone 14, older iPads and AirPods",
     "flat 8-contact plug that fits either way up", "USB 2.0 speed for most devices",
     "iPhone 15 and later use USB-C.",
     [["r", 24, 28, 72, 14, 7], ["f", 36, 31, 48, 8, 2]] + _dots(42, 35, 8, 5.2, 1.2)),
    ("thunderbolt", "Thunderbolt 3, 4 and 5", G_USB, "the USB-C shape with a ⚡ symbol", "fast docks, external drives, displays",
     "USB-C plug and socket", "40 Gb/s (Thunderbolt 3 and 4), 80 Gb/s (Thunderbolt 5)",
     "Security: Thunderbolt devices can read memory directly (DMA). Keep Windows' Kernel DMA Protection on and plug in only docks you trust.",
     [["r", 30, 25, 60, 20, 10], ["f", 40, 32, 40, 6, 3], ["q", "M60 8 L52 20 L59 20 L55 30 L66 16 L59 16 L63 8 Z"]]),
    # ------------------------------------------------------------------ network and telecom
    ("rj45", "RJ45 (Ethernet)", G_NET, "8P8C", "wired network: computers, routers, switches, access points, cameras",
     "clear plug with a clip on the cable; socket on the device or wall", "1 Gb/s on Cat5e; 10 Gb/s on Cat6A; up to 100 m; can carry PoE power",
     "Security: a live network socket in a reception or meeting room is a way in. Turn off unused switch ports; use 802.1X where you can.",
     [["p", "M36 16 L84 16 L84 50 L68 50 L68 56 L52 56 L52 50 L36 50 Z"]] + [["f", 41 + i * 5, 20, 3, 12, 0] for i in range(8)]),
    ("rj11", "RJ11 (telephone)", G_NET, "6P2C or 6P4C", "phone lines, broadband microfilters, some alarm panels",
     "smaller clip plug with 2 or 4 contacts", "phone line and DSL",
     "It fits into an RJ45 socket but can bend that socket's outer pins: don't force it.",
     [["p", "M44 18 L76 18 L76 48 L66 48 L66 54 L54 54 L54 48 L44 48 Z"]] + [["f", 53 + i * 5, 22, 3, 11, 0] for i in range(3)]),
    ("bt-phone", "UK BT phone plug", G_NET, "BS 6312 (431A)", "older UK landline phones and wall sockets",
     "flat plug with a side clip", "analogue phone line",
     "The UK is moving landlines to digital (over broadband); these sockets are being retired.",
     [["p", "M34 24 L86 24 L86 46 L34 46 Z"], ["p", "M86 30 L94 30 L94 40 L86 40"]] + [["f", 44 + i * 6, 28, 3, 9, 0] for i in range(6)]),
    ("fibre-lc", "Fibre: LC", G_NET, "Lucent connector", "network switches and SFP modules; usually in pairs (duplex)",
     "small square plug with a latch", "1-400 Gb/s depending on the module",
     "Safety: never look into a fibre end or an open port. The laser light can be invisible and can damage your eyes.",
     [["r", 30, 20, 26, 30, 3], ["r", 64, 20, 26, 30, 3], ["o", 43, 35, 4], ["o", 77, 35, 4], ["d", 43, 35, 1.4], ["d", 77, 35, 1.4]]),
    ("fibre-sc", "Fibre: SC", G_NET, "subscriber connector", "home fibre (the box on the wall), older switches",
     "larger square push-pull plug: green means angled polish (APC), blue straight (UPC)", "up to 10 Gb/s and more",
     "Safety: as LC, never look into the end. Green and blue plugs don't mix.",
     [["r", 40, 15, 40, 40, 4], ["o", 60, 35, 6], ["d", 60, 35, 2]]),
    ("sfp", "SFP and SFP+ module", G_NET, "small form-factor pluggable", "switches and routers: a slot that takes a fibre or copper module",
     "metal module that slides into a cage", "1 Gb/s (SFP), 10 Gb/s (SFP+), 25 Gb/s and more (SFP28)",
     "Modules must match the switch and the fibre type at both ends.",
     [["r", 24, 24, 72, 22, 2], ["r", 84, 28, 8, 14, 1], ["t", 50, 39, "SFP"]]),
    # ------------------------------------------------------------------ coaxial and radio
    ("f-type", "F-type", G_RF, "F connector", "satellite dishes, cable TV and cable broadband",
     "screw-on plug with the cable's centre wire as its pin", "TV and satellite signals",
     "Tighten by hand; a loose one causes picture break-up.",
     [["o", 60, 35, 20], ["o", 60, 35, 13], ["d", 60, 35, 2.2]]),
    ("tv-aerial", "TV aerial plug (UK)", G_RF, "Belling-Lee, IEC 61169-2", "Freeview aerials and FM radio",
     "push-fit plug with a hollow centre pin; the TV has the socket", "TV and radio signals",
     "Use a good shielded cable to avoid interference.",
     [["o", 60, 35, 18], ["o", 60, 35, 8], ["o", 60, 35, 2.5]]),
    ("bnc", "BNC", G_RF, "bayonet Neill-Concelman", "older CCTV, oscilloscopes and lab instruments, test gear",
     "push and twist to lock", "video and radio signals up to a few GHz",
     "Twist to undo; don't pull.",
     [["o", 60, 35, 20], ["d", 40, 35, 3], ["d", 80, 35, 3], ["o", 60, 35, 9], ["d", 60, 35, 2]]),
    ("sma", "SMA and RP-SMA", G_RF, "SubMiniature version A", "Wi-Fi router antennas (RP-SMA), SDR radios, GPS",
     "small threaded plug; RP-SMA reverses which half has the pin", "radio signals up to about 18 GHz",
     "SMA and RP-SMA look alike but don't connect properly: check which one.",
     [["p", "M48 21 L72 21 L80 35 L72 49 L48 49 L40 35 Z"], ["o", 60, 35, 6], ["d", 60, 35, 1.6]]),
    ("n-type", "N-type", G_RF, "N connector", "outdoor antennas, radio masts",
     "large threaded weatherproof plug", "radio signals up to about 11 GHz",
     "Seal outdoor joints with self-amalgamating tape.",
     [["o", 60, 35, 24], ["o", 60, 35, 12], ["d", 60, 35, 2.5]]),
    # ------------------------------------------------------------------ video
    ("hdmi", "HDMI (and Mini, Micro)", G_VIDEO, "Type A, C (Mini), D (Micro)", "TVs, monitors, games consoles; Micro HDMI on Raspberry Pi 4 and 5",
     "flat plug with tapered lower corners", "up to 48 Gb/s (HDMI 2.1): 4K at 120 Hz and more",
     "HDMI-CEC lets one device switch others on or off: handy, but worth knowing.",
     [["p", "M28 24 L92 24 L92 38 L84 46 L36 46 L28 38 Z"], ["f", 36, 30, 48, 6, 1]]),
    ("displayport", "DisplayPort and Mini DisplayPort", G_VIDEO, "DP, mDP", "computer monitors, graphics cards, docks",
     "plug with one bevelled corner and a latch", "up to 80 Gb/s (DisplayPort 2.1)",
     "Press the latch before pulling the plug out.",
     [["p", "M28 24 L92 24 L92 46 L36 46 L28 38 Z"], ["f", 36, 31, 48, 6, 1]]),
    ("dvi", "DVI", G_VIDEO, "DVI-D (digital), DVI-I (also analogue)", "older monitors and graphics cards",
     "white plug: 24 pins plus a flat blade (DVI-D) or a blade with 4 pins round it (DVI-I)", "up to 2560 × 1600 (dual link)",
     "Being replaced by HDMI and DisplayPort.",
     [["r", 24, 20, 72, 30, 3]] + _dots(32, 28, 8, 6) + _dots(32, 35, 8, 6) + _dots(32, 42, 8, 6) + [["f", 82, 33, 10, 3, 0]]),
    ("vga", "VGA", G_VIDEO, "DE-15, D-sub 15", "projectors, older monitors",
     "blue D-shaped plug, 15 pins in 3 rows, with thumb screws", "analogue video, up to about 2048 × 1536",
     "Analogue: the picture softens over long cables.",
     _dsub(5, 5, 52, rows=3)),
    ("scart", "SCART", G_VIDEO, "Péritel", "older European TVs, VCRs and set-top boxes",
     "large flat plug with 21 pins and one cut corner", "analogue video and audio",
     "Mostly gone from new TVs.",
     [["p", "M22 20 L98 20 L98 50 L30 50 L22 42 Z"]] + _dots(30, 30, 11, 6.4, 1.3) + _dots(33, 40, 10, 6.4, 1.3)),
    # ------------------------------------------------------------------ audio
    ("jack35", "3.5 mm jack", G_AUDIO, "mini-jack, TRS, TRRS", "headphones, headsets, speakers",
     "round plug: 2 rings (TRS, stereo) or 3 rings (TRRS, stereo plus microphone)", "analogue audio",
     "A headset needs TRRS; a TRS plug in a TRRS socket loses the microphone.",
     [["r", 20, 31, 22, 8, 1], ["p", "M42 32 L86 32 Q96 35 86 38 L42 38 Z"], ["f", 58, 31, 2, 8, 0], ["f", 70, 31, 2, 8, 0]]),
    ("jack635", "6.35 mm jack", G_AUDIO, "quarter-inch, ¼-inch jack", "guitars, studio headphones, mixing desks",
     "bigger version of the 3.5 mm jack", "analogue audio", "Adapters to 3.5 mm are common.",
     [["r", 14, 28, 24, 14, 2], ["p", "M38 29 L92 29 Q104 35 92 41 L38 41 Z"], ["f", 64, 28, 2.5, 14, 0]]),
    ("rca", "RCA (phono)", G_AUDIO, "phono, cinch", "red and white for stereo audio, yellow for composite video",
     "plug with a centre pin and an outer ring", "analogue audio or video; also digital coaxial audio (S/PDIF)",
     "Colours are a convention only: any lead carries any signal.",
     [["o", 34, 35, 12], ["d", 34, 35, 2.5], ["o", 86, 35, 12], ["d", 86, 35, 2.5], ["t", 34, 60, "L"], ["t", 86, 60, "R"]]),
    ("xlr", "XLR", G_AUDIO, "3-pin XLR", "microphones, PA systems, studio gear",
     "round latching plug with 3 pins (balanced audio)", "analogue audio over long cables without hum",
     "Press the latch to release.",
     [["o", 60, 35, 22], ["d", 52, 30, 3], ["d", 68, 30, 3], ["d", 60, 43, 3]]),
    ("toslink", "Optical (TOSLINK)", G_AUDIO, "optical S/PDIF", "TVs and soundbars, games consoles",
     "square plug with a light window; the socket has a flap", "digital audio as red light",
     "Don't bend the cable sharply: the light path breaks.",
     [["p", "M40 18 L80 18 L80 44 L72 52 L48 52 L40 44 Z"], ["o", 60, 35, 5]]),
    # ------------------------------------------------------------------ computer data and older ports
    ("serial", "Serial (RS-232)", G_DATA, "DE-9, DB-9, COM port", "router and switch console ports (often by an RJ45 'console' cable), old modems, lab gear",
     "D-shaped plug with 9 pins (2 rows), thumb screws", "slow: often 9600 bits per second",
     "Security: a console port gives full control of a router or switch without the network. Keep network cabinets locked.",
     _dsub(5, 4, 50)),
    ("parallel", "Parallel (printer)", G_DATA, "DB-25; Centronics 36 at the printer", "very old printers and scanners",
     "wide D-shaped connector with 25 pins", "slow", "Replaced by USB and networks.",
     _dsub(13, 12, 96)),
    ("ps2", "PS/2", G_DATA, "6-pin mini-DIN", "older keyboards (purple) and mice (green)",
     "round plug with 6 pins and a key", "slow", "Plug in only with the computer off on older machines.",
     [["o", 60, 35, 20], ["f", 57, 15, 6, 8, 0]] + [["d", x, y, 2] for x, y in ((50, 30), (70, 30), (46, 40), (74, 40), (54, 46), (66, 46))]),
    ("firewire", "FireWire", G_DATA, "IEEE 1394, i.LINK", "older camcorders, audio interfaces, Macs",
     "FireWire 400 (6-pin, one rounded end) and 800 (9-pin)", "400 or 800 Mb/s",
     "Security: like Thunderbolt, it can read memory directly (DMA). Disable the port if unused.",
     [["p", "M30 22 L84 22 Q94 35 84 48 L30 48 Z"], ["f", 38, 31, 40, 8, 1]]),
    ("sata", "SATA (data and power)", G_DATA, "Serial ATA", "drives inside a computer: data (7-pin) and power (15-pin)",
     "L-shaped plugs: the small one is data, the wide one is power", "up to 6 Gb/s", "eSATA is the external, sturdier version.",
     [["p", "M14 26 L50 26 L50 44 L20 44 L20 38 L14 38 Z"], ["p", "M58 26 L110 26 L110 44 L64 44 L64 38 L58 38 Z"], ["t", 32, 60, "data"], ["t", 84, 60, "power"]]),
    ("molex", "Molex (4-pin peripheral)", G_DATA, "AMP MATE-N-LOK", "old drives, fans and accessories inside a PC",
     "white 4-pin plug with two cut corners", "12 V and 5 V", "Firm to pull out: rock gently, don't yank the wires.",
     [["p", "M24 22 L92 22 L96 26 L96 48 L28 48 L24 44 Z"]] + [["o", 36 + i * 16, 35, 4.5] for i in range(4)]),
    ("m2", "M.2", G_DATA, "NGFF", "SSDs (NVMe and SATA), Wi-Fi cards",
     "card edge with a notch ('key' B or M) that matches the slot", "NVMe SSDs up to PCIe 5.0 speeds",
     "Check the key and the length (2242, 2280) before buying.",
     [["r", 14, 24, 92, 22, 1], ["f", 70, 46, 4, 2, 0], ["t", 40, 39, "M.2 2280"]]),
    ("sd", "SD and microSD cards", G_DATA, "SD, SDHC, SDXC", "cameras, Raspberry Pi system disks, phones, dashcams",
     "card with a cut corner; full size has a write-protect slider", "from about 10 to over 300 MB/s",
     "Security: wipe or destroy cards before passing them on. A card from a stranger can carry malware.",
     [["p", "M38 12 L76 12 L84 20 L84 58 L38 58 Z"], ["f", 40, 22, 4, 10, 0]]),
    # ------------------------------------------------------------------ mains and DC power
    ("uk-plug", "UK mains plug", G_POWER, "BS 1363, Type G", "almost everything in the UK",
     "3 rectangular pins; a fuse inside (3 A, 5 A or 13 A)", "230 V AC, up to 13 A",
     "Safety: replace a fuse with the same rating. The longer earth pin opens the socket's shutters.",
     [["r", 30, 10, 60, 52, 8], ["f", 56, 16, 8, 14, 0], ["f", 38, 40, 14, 7, 0], ["f", 68, 40, 14, 7, 0]]),
    ("eu-plug", "European and US plugs", G_POWER, "Type C, E/F (Schuko), A/B (US)", "travel adapters, imported devices",
     "2 round pins (Europe) or 2 flat pins (US)", "230 V in Europe, 120 V in the US",
     "Safety: an adapter changes the shape, not the voltage. Check the device's label says 100-240 V.",
     [["o", 34, 35, 20], ["d", 27, 35, 3], ["d", 41, 35, 3], ["r", 70, 18, 34, 34, 6], ["f", 79, 28, 3, 12, 0], ["f", 92, 28, 3, 12, 0]]),
    ("c13", "Kettle lead (IEC C13 and C14)", G_POWER, "computer power lead, 'kettle lead'", "desktop PCs, monitors, printers, PC power units",
     "C13 is the socket on the cable; C14 is the inlet with 3 pins on the device", "250 V, 10 A",
     "Real kettles use C15/C16, which has a notch for heat. Don't swap them on hot appliances.",
     [["p", "M32 14 L88 14 L88 46 L78 56 L42 56 L32 46 Z"], ["f", 44, 28, 4, 12, 0], ["f", 72, 28, 4, 12, 0], ["f", 58, 42, 4, 10, 0]]),
    ("c5", "Cloverleaf (IEC C5 and C6)", G_POWER, "'Mickey Mouse' lead", "laptop power bricks, small projectors",
     "3-lobed socket on the cable; C6 inlet on the brick", "250 V, 2.5 A", "Earthed, unlike the figure-8.",
     [["o", 46, 30, 12], ["o", 74, 30, 12], ["o", 60, 46, 12], ["d", 46, 30, 2.4], ["d", 74, 30, 2.4], ["d", 60, 46, 2.4]]),
    ("c7", "Figure-8 (IEC C7 and C8)", G_POWER, "'figure of eight' lead", "TVs, games consoles, radios, some printers",
     "2-lobed socket on the cable; C8 inlet on the device", "250 V, 2.5 A, no earth", "Some C7 leads are polarised (one flat side).",
     [["o", 47, 35, 13], ["o", 73, 35, 13], ["d", 47, 35, 2.4], ["d", 73, 35, 2.4]]),
    ("c19", "Server lead (IEC C19 and C20)", G_POWER, "16 A IEC", "servers, big UPS units, power distribution strips in racks",
     "larger rectangular pins than C13/C14", "250 V, 16 A", "Check the UPS and the circuit can supply it.",
     [["r", 28, 14, 64, 42, 3], ["f", 38, 30, 14, 4, 0], ["f", 68, 30, 14, 4, 0], ["f", 58, 40, 4, 12, 0]]),
    ("iec60309", "Industrial plugs (IEC 60309)", G_POWER, "'commando' plugs", "blue: caravans, building sites, garden power (230 V); red: three-phase (400 V)",
     "round weatherproof plug; the earth pin's position keys the voltage", "16 A or 32 A",
     "Safety: red three-phase supplies are for qualified electricians.",
     [["o", 60, 35, 24], ["o", 60, 15, 4], ["o", 44, 45, 4], ["o", 76, 45, 4]]),
    ("barrel", "Barrel DC plug", G_POWER, "coaxial power plug, often 5.5 × 2.1 or 5.5 × 2.5 mm", "routers, monitors, lab power supplies, older laptops",
     "round plug with a hole in the middle; the device has the pin", "any voltage: read the label (often 5, 9, 12 or 19 V)",
     "Check the voltage, the inner size and the polarity symbol: a near-fit can still damage the device.",
     [["o", 60, 35, 20], ["o", 60, 35, 7], ["t", 60, 64, "the device has the pin"]]),
    ("atx", "PC power connectors", G_POWER, "ATX 24-pin, EPS 4+4, PCIe 6+2, 12V-2x6", "inside a desktop PC",
     "multi-pin plugs from the power unit to the motherboard and graphics card", "see the Power supplies section",
     "Push them fully home: a half-seated graphics plug can overheat.",
     [["r", 14, 22, 92, 26, 2]] + [["r", 18 + i * 7.4, 25, 5.4, 9, 1] for i in range(12)] + [["r", 18 + i * 7.4, 36, 5.4, 9, 1] for i in range(12)]),
    # ------------------------------------------------------------------ lab boards and industrial
    ("header", "Pin headers and jumper wires", G_LAB, "2.54 mm (0.1 inch) headers, 'Dupont' leads", "Raspberry Pi's 40-pin GPIO, Arduino, breadboards",
     "male pins on the board; female sockets on jumper leads (or both kinds)", "3.3 V or 5 V signals",
     "Check the pin numbers twice: a wire on the wrong pin can short 5 V to 3.3 V.",
     [["r", 10, 24, 100, 22, 2]] + [["f", 14 + i * 9.6, 27, 5, 5, 0] for i in range(10)] + [["f", 14 + i * 9.6, 38, 5, 5, 0] for i in range(10)]),
    ("jst", "JST connectors", G_LAB, "JST-XH, JST-PH and others", "battery balance leads, fans, small sensors and boards",
     "small white latched plugs in a row; pitch (spacing) must match", "low voltage, a few amps at most",
     "Safety: lithium battery leads can short if pins touch. Unplug by the plug, not the wires.",
     [["p", "M30 22 L90 22 L90 48 L30 48 Z"], ["f", 52, 16, 16, 6, 0]] + [["r", 36 + i * 14, 30, 8, 10, 1] for i in range(4)]),
    ("terminal", "Screw terminal block", G_LAB, "terminal strip", "PLC wiring, sensors, lighting, DIN-rail panels",
     "bare wire under a screw clamp", "low voltage to mains, depending on the block",
     "Safety: mains terminals are for qualified electricians. Isolate first.",
     [["r", 16, 18, 88, 34, 2]] + [["o", 30 + i * 20, 35, 6] for i in range(4)] + [["p", f"M{25 + i * 20} 35 L{35 + i * 20} 35"] for i in range(4)]),
    ("m12", "M12 circular", G_LAB, "M12 A-coded (sensors), D/X-coded (industrial Ethernet)", "factory sensors, industrial Ethernet, outdoor cameras",
     "threaded round plug, sealed against water and dust (IP67)", "sensor signals; Ethernet up to 10 Gb/s (X-coded)",
     "Security: industrial Ethernet ports are as open as office ones. Lock cabinets and segment the plant network.",
     [["o", 60, 35, 22], ["d", 52, 28, 2.5], ["d", 68, 28, 2.5], ["d", 52, 42, 2.5], ["d", 68, 42, 2.5], ["f", 57, 13, 6, 4, 0]]),
    ("rs485", "RS-485 terminals (Modbus RTU)", G_LAB, "A, B and ground", "PLCs, energy meters, solar inverters, building controls",
     "twisted pair on screw terminals or RJ45", "long runs: up to about 1200 m at low speeds",
     "Security: Modbus has no password. Anyone on the wires can read and write. See the SCADA tutorial (coming).",
     [["r", 22, 20, 76, 30, 2], ["o", 38, 35, 6], ["o", 60, 35, 6], ["o", 82, 35, 6], ["t", 38, 62, "A"], ["t", 60, 62, "B"], ["t", 82, 62, "⏚"]]),
]

GROUPS = [G_USB, G_NET, G_RF, G_VIDEO, G_AUDIO, G_DATA, G_POWER, G_LAB]

# Links to photos and lists (owner, 14 Dec): free sources only, opened in the browser when clicked; DeezAI fetches nothing.
# Photos: a Wikimedia Commons image search (freely licensed pictures). Read more: Wikipedia (search goes straight to the article).
from urllib.parse import quote_plus  # noqa: E402

PHOTO_WORDS = {"usb-a": "USB Type-A connector", "usb-b": "USB Type-B connector", "usb-mini": "Mini-USB connector", "usb-micro": "Micro-USB connector",
               "usb-c": "USB-C connector", "lightning": "Lightning connector", "thunderbolt": "Thunderbolt 3 port", "rj45": "8P8C RJ45 connector",
               "rj11": "RJ11 connector", "bt-phone": "BS 6312 telephone plug", "fibre-lc": "LC fiber connector", "fibre-sc": "SC fiber connector",
               "sfp": "SFP transceiver", "f-type": "F connector coaxial", "tv-aerial": "Belling-Lee connector", "bnc": "BNC connector",
               "sma": "SMA connector", "n-type": "N connector coaxial", "hdmi": "HDMI connector", "displayport": "DisplayPort connector",
               "dvi": "DVI connector", "vga": "VGA connector", "scart": "SCART connector", "jack35": "3.5 mm phone connector",
               "jack635": "6.35 mm phone connector", "rca": "RCA connector", "xlr": "XLR connector", "toslink": "TOSLINK connector",
               "serial": "DE-9 serial connector", "parallel": "DB-25 parallel port", "ps2": "PS/2 port", "firewire": "FireWire connector",
               "sata": "SATA connector", "molex": "Molex connector 4 pin", "m2": "M.2 SSD", "sd": "SD card microSD", "uk-plug": "BS 1363 plug",
               "eu-plug": "Schuko plug", "c13": "IEC 60320 C13 C14", "c5": "IEC 60320 C5", "c7": "IEC 60320 C7", "c19": "IEC 60320 C19",
               "iec60309": "IEC 60309 connector", "barrel": "DC barrel connector", "atx": "ATX power connector", "header": "pin header 2.54 mm",
               "jst": "JST connector", "terminal": "screw terminal block", "m12": "M12 connector", "rs485": "RS-485 terminal"}
READ_WORDS = {"usb-a": "USB hardware", "usb-b": "USB hardware", "usb-mini": "USB hardware", "usb-micro": "USB hardware", "usb-c": "USB-C",
              "lightning": "Lightning (connector)", "thunderbolt": "Thunderbolt (interface)", "rj45": "Modular connector", "rj11": "Registered jack",
              "bt-phone": "British telephone socket", "fibre-lc": "Optical fiber connector", "fibre-sc": "Optical fiber connector",
              "sfp": "Small Form-factor Pluggable", "f-type": "F connector", "tv-aerial": "Belling-Lee connector", "bnc": "BNC connector",
              "sma": "SMA connector", "n-type": "N connector", "hdmi": "HDMI", "displayport": "DisplayPort", "dvi": "Digital Visual Interface",
              "vga": "VGA connector", "scart": "SCART", "jack35": "Phone connector (audio)", "jack635": "Phone connector (audio)",
              "rca": "RCA connector", "xlr": "XLR connector", "toslink": "TOSLINK", "serial": "D-subminiature", "parallel": "Parallel port",
              "ps2": "PS/2 port", "firewire": "IEEE 1394", "sata": "Serial ATA", "molex": "Molex connector", "m2": "M.2", "sd": "SD card",
              "uk-plug": "BS 1363", "eu-plug": "AC power plugs and sockets", "c13": "IEC 60320", "c5": "IEC 60320", "c7": "IEC 60320",
              "c19": "IEC 60320", "iec60309": "IEC 60309", "barrel": "DC connector", "atx": "ATX", "header": "Pin header",
              "jst": "JST connector", "terminal": "Terminal block", "m12": "Circular connector", "rs485": "RS-485"}
GROUP_LISTS = {G_USB: "USB hardware", G_NET: "Modular connector", G_RF: "RF connector", G_VIDEO: "List of video connectors",
               G_AUDIO: "Audio and video interfaces and connectors", G_DATA: "Computer port (hardware)", G_POWER: "AC power plugs and sockets",
               G_LAB: "Electrical connector"}


def photos_url(cid):
    return "https://commons.wikimedia.org/w/index.php?title=Special:MediaSearch&type=image&search=" + quote_plus(PHOTO_WORDS[cid])


def read_url(words):
    return "https://en.wikipedia.org/w/index.php?go=Go&search=" + quote_plus(words)


def report():
    items = [dict(zip(("id", "name", "group", "also", "use", "plugs", "rating", "note", "draw"), c), photos=photos_url(c[0]), read=read_url(READ_WORDS[c[0]]))
             for c in CONNECTORS]
    return {"groups": GROUPS, "lists": {g: read_url(w) for g, w in GROUP_LISTS.items()}, "items": items}


def entries():
    """The connectors as Index entries (kind "connector")."""
    return [{"term": c[1], "kind": "connector", "url": "/hardware#connectors", "what": c[4][:1].upper() + c[4][1:] + ".",
             "conn": dict(zip(("group", "also", "plugs", "rating", "note", "draw"), (c[2], c[3], c[5], c[6], c[7], c[8])),
                          photos=photos_url(c[0]), read=read_url(READ_WORDS[c[0]]))}
            for c in CONNECTORS]
