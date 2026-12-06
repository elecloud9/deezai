# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Hardware lab reference (read-only data for the /hardware page). Kept separate from the software/CTF lab.

Awareness and defence only: what each device is, which versions exist, its attack surface and how to
harden it. Nothing here explains how to attack someone else's device or network. Radio rules differ
by country: transmitting outside licence-free bands, jamming and deauthentication are illegal in the
UK (Wireless Telegraphy Act 2006), the US (FCC) and most other places.
"""

UPDATED = "6 December 2026"

GUIDE = {
    "id": "hardware",
    "title": "Hardware lab",
    "kicker": "Hardware lab",
    "updated": UPDATED,
    "intro": "Boards, add-ons and gadgets for a home lab: versions, what they are good for, and the security notes that go with them. "
             "This is separate from the CTF / software security lab.",
    "notice": "Only test devices and networks you own or have written permission to test. Radio transmission, jamming and Wi-Fi "
              "deauthentication against other people's devices are illegal in the UK and most countries.",
    "sections": [
        {"id": "pi", "title": "Raspberry Pi, Pico and Arduino", "intro": "Single-board computers run a full OS; microcontrollers run one program, start instantly and sip power.", "cards": [
            {"name": "Raspberry Pi computers", "tag": "Pi 5 · Pi 500 · Compute Module 5 · Zero 2 W",
             "what": "Raspberry Pi 5 (2–16 GB RAM, PCIe 2.0 x1 connector for NVMe and AI HATs), Raspberry Pi 500 (Pi 5 inside a keyboard), "
                     "Compute Module 5 for custom carrier boards, and the tiny Zero 2 W. Pi 4 is still sold and supported.",
             "links": [["Raspberry Pi computers", "https://www.raspberrypi.com/products/"], ["Documentation", "https://www.raspberrypi.com/documentation/computers/"],
                       ["Product compliance and support dates", "https://pip.raspberrypi.com"]],
             "security": ["Set your own user and password in Raspberry Pi Imager; turn on SSH with keys, not passwords.",
                          "Keep it updated (`sudo apt full-upgrade`) and turn on the firewall (`sudo apt install ufw`).",
                          "Use the official power supply: under-voltage corrupts SD cards. Boot from NVMe or USB SSD for servers."]},
            {"name": "Raspberry Pi Pico family", "tag": "Pico & Pico W (RP2040) · Pico 2 & Pico 2 W (RP2350)",
             "what": "Low-cost microcontroller boards. RP2350 adds Arm Cortex-M33 or RISC-V cores, more memory, and hardware security: "
                     "secure boot, signed images and one-time-programmable key storage. 'W' models add Wi-Fi and Bluetooth.",
             "links": [["Pico documentation", "https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html"],
                       ["MicroPython on Pico", "https://www.raspberrypi.com/documentation/microcontrollers/micropython.html"],
                       ["Pico C/C++ SDK", "https://www.raspberrypi.com/documentation/pico-sdk/"]],
             "steps": ["Hold BOOTSEL while plugging in USB: it appears as a drive.", "Drag a MicroPython .uf2 onto it, then program it from Thonny.",
                       "For C/C++, install the Pico SDK or the VS Code Raspberry Pi Pico extension."],
             "security": ["On Pico 2, turn on secure boot so only firmware you signed will run (keys are written once: practise on a spare board).",
                          "Do not hard-code Wi-Fi passwords or API keys in code you share on GitHub."]},
            {"name": "Arduino", "tag": "UNO R4 Minima / WiFi · Nano family · Arduino IDE 2",
             "what": "Beginner-friendly microcontroller boards and IDE. UNO R4 WiFi uses a Renesas RA4M1 plus an ESP32-S3 for Wi-Fi/Bluetooth.",
             "links": [["Arduino documentation", "https://docs.arduino.cc"], ["Arduino IDE download", "https://www.arduino.cc/en/software"]],
             "security": ["Boards trust whatever is flashed over USB: keep lab boards physically secure.",
                          "For networked projects use TLS libraries and store secrets outside the sketch (a secrets.h file in .gitignore)."]},
        ]},
        {"id": "hats", "title": "HATs and homelab add-ons", "intro": "", "cards": [
            {"name": "Raspberry Pi AI HAT+ and AI HAT+ 2", "tag": "13 TOPS (Hailo-8L) · 26 TOPS (Hailo-8) · AI HAT+ 2: 40 TOPS INT4 (Hailo-10H, 8 GB RAM)",
             "what": "Neural-network accelerators that sit on a Raspberry Pi 5 and connect through its PCIe port. AI HAT+ is for vision models "
                     "(object detection, pose, segmentation). AI HAT+ 2 adds 8 GB of on-board memory so it can also run small generative models "
                     "(LLMs, vision-language models) locally; its vision speed is similar to the 26 TOPS AI HAT+. Raspberry Pi 5 only.",
             "links": [["AI HAT documentation", "https://www.raspberrypi.com/documentation/accessories/ai-hat-plus.html"],
                       ["AI HAT+ 2 product page", "https://www.raspberrypi.com/products/ai-hat-plus-2/"],
                       ["Hailo example apps", "https://github.com/hailo-ai/hailo-apps"]],
             "steps": ["Fit the HAT with the supplied stacking header and spacers (the heatsink is optional but advised for long runs).",
                       "Update Raspberry Pi OS, then install the Hailo packages as the documentation shows (`sudo apt install hailo-all` for AI HAT+).",
                       "Check it is detected (`hailortcli fw-control identify`) and try the camera demos (rpicam-apps with Hailo post-processing)."],
             "security": ["Models run locally, so camera images need not leave the Pi: keep it that way and avoid cloud upload add-ons you do not need.",
                          "DeezAI's AI hardware gauge (GPU/NPU) lists programs using the accelerator."]},
            {"name": "Power over Ethernet (PoE+)", "tag": "Raspberry Pi PoE+ HAT (802.3at)",
             "what": "Powers the Pi from the network cable through a PoE+ switch or injector (up to 25.5 W); tidy for racks and ceiling cameras. "
                     "The official PoE+ HAT fits Raspberry Pi 4 and 3B+ only: Raspberry Pi 5 moved its PoE header, so it needs a Pi 5-specific PoE HAT "
                     "(third-party boards exist; check Raspberry Pi's accessories page for an official one).",
             "links": [["PoE+ HAT (official)", "https://www.raspberrypi.com/products/poe-plus-hat/"],
                       ["Raspberry Pi accessories", "https://www.raspberrypi.com/products/"]],
             "security": ["Put PoE devices on a separate VLAN: anyone who can unplug a camera can plug a laptop into that port.",
                          "Turn off unused switch ports and use port security / 802.1X where your switch supports it."]},
            {"name": "PiKVM (KVM over IP)", "tag": "PiKVM V4 Mini / V4 Plus, or DIY on Raspberry Pi 4",
             "what": "Open-source remote keyboard, video and mouse: control a server's screen and BIOS from a browser, mount ISOs remotely, and "
                     "power-cycle it with an ATX board. Brilliant for headless homelab machines.",
             "links": [["PiKVM documentation", "https://docs.pikvm.org"], ["PiKVM project", "https://pikvm.org"],
                       ["PiKVM on GitHub", "https://github.com/pikvm/pikvm"]],
             "steps": ["Flash the PiKVM image for your hardware, connect HDMI capture and USB to the target machine.",
                       "Open https://pikvm.local (or its IP), then immediately change BOTH default passwords: the web UI (`kvmd-htpasswd set admin`) and Linux root (`passwd root`).",
                       "Turn on two-factor authentication (`kvmd-totp init`) and update with `pikvm-update`."],
             "security": ["A KVM is full control of the target, BIOS included: never expose it directly to the internet.",
                          "Reach it through a VPN (WireGuard or Tailscale; PiKVM documents both) and keep it on the management VLAN."]},
        ]},
        {"id": "multitools", "title": "Hardware multi-tools: Flipper Zero and Pi/ESP32 equivalents", "intro": "Popular for learning radio, NFC and badge systems. Treat them like any security tool: your own gear only.", "cards": [
            {"name": "Flipper Zero", "tag": "Hardware F7 · official firmware 1.x (1.4.3, Dec 2025)",
             "what": "Pocket multi-tool: sub-GHz radio (CC1101), 125 kHz RFID, NFC, infrared, iButton, GPIO and BadUSB. Official firmware 1.0 (2024) "
                     "added JavaScript apps and the Apps Catalog; in 2026 Flipper Devices moved development to a community-driven model with stricter review.",
             "links": [["Flipper documentation", "https://docs.flipper.net"], ["Official firmware (source)", "https://github.com/flipperdevices/flipperzero-firmware"],
                       ["qFlipper (desktop updater)", "https://flipperzero.one/update"], ["Apps Catalog", "https://lab.flipper.net/apps"]],
             "steps": ["Update over USB with qFlipper or over Bluetooth with the Flipper mobile app; both keep your saved files.",
                       "Learn safely: read your OWN cards, remotes and badges; the documentation explains each app."],
             "security": ["Third-party firmwares (for example Unleashed or RogueMaster) remove regional radio limits. Transmitting outside your country's "
                          "licence-free bands is illegal; stay on official firmware unless you know the rules.",
                          "Defence: use rolling-code remotes, choose NFC/RFID badges with real cryptography (e.g. MIFARE DESFire EV2/EV3, not 125 kHz EM4100), "
                          "and lock computers when away (BadUSB needs only seconds)."]},
            {"name": "ESP32 Marauder and 'Pi Flipper' builds", "tag": "ESP32 / Raspberry Pi Zero 2 W based",
             "what": "Community projects that pair an ESP32 or a Pi Zero 2 W with screens and radio modules (CC1101, NRF24, PN532) to make Flipper-like "
                     "tools. ESP32 Marauder is a Wi-Fi/Bluetooth test toolkit, also sold as a Flipper Wi-Fi dev-board add-on.",
             "links": [["ESP32 Marauder (source and wiki)", "https://github.com/justcallmekoko/ESP32Marauder"],
                       ["Flipper Wi-Fi dev board", "https://docs.flipper.net/development/hardware/wifi-developer-board"]],
             "security": ["Scanning and sniffing your own lab network is a good way to see what leaks; deauthentication or beacon spam against others is illegal.",
                          "Defence: WPA3 with Protected Management Frames (802.11w) stops deauthentication attacks; DeezAI's Nearby devices panel shows Bluetooth devices around you."]},
        ]},
        {"id": "iot", "title": "IoT and smart devices", "intro": "Inspection notes for consumer gear: what usually goes wrong, and the fix.", "cards": [
            {"name": "Apple Home, Matter and phone-connected devices", "tag": "HomeKit · Matter · Thread",
             "what": "Matter devices work across Apple Home, Google Home, Alexa and SmartThings and can be controlled locally over Thread or Wi-Fi.",
             "links": [["Apple Platform Security: HomeKit", "https://support.apple.com/guide/security/sec3a881ccb1/web"],
                       ["Matter (CSA)", "https://csa-iot.org/all-solutions/matter/"]],
             "security": ["Attack surface: setup codes on stickers, vendor cloud accounts, phone app permissions, abandoned devices with no updates.",
                          "Harden: prefer Matter/HomeKit devices that work locally; remove devices you no longer use from the Home app; turn on 2FA for every vendor account; check app privacy reports."]},
            {"name": "Programmable smart switches and plugs", "tag": "Shelly · Tasmota · ESPHome",
             "what": "Many Wi-Fi switches run ESP32/ESP8266 chips and can be re-flashed with open firmware (Tasmota, ESPHome) for local-only control.",
             "links": [["ESPHome", "https://esphome.io"], ["Tasmota", "https://tasmota.github.io/docs/"]],
             "security": ["Attack surface: open web UI with no password, unauthenticated MQTT, cloud relay, mains voltage (re-flash only when unplugged, and only if you are competent with mains wiring).",
                          "Harden: set a web/admin password, use MQTT with TLS and a username, block the devices' internet access at the router if you control them locally."]},
            {"name": "IP cameras and doorbells", "tag": "RTSP · ONVIF · P2P cloud",
             "what": "Cameras are among the most attacked home devices: default passwords, old firmware and 'P2P' cloud features that punch through the router.",
             "links": [["NCSC: smart security cameras", "https://www.ncsc.gov.uk/guidance/smart-security-cameras-using-them-safely-in-your-home"],
                       ["UK PSTI Act (product security law)", "https://www.legislation.gov.uk/ukpga/2022/46/contents"]],
             "security": ["Attack surface: default or shared passwords, UPnP port-forwards, exposed RTSP (554) / ONVIF / web ports, unpatched firmware, P2P IDs.",
                          "Harden: unique password, update firmware, turn off UPnP on the router and P2P on the camera if you do not need it, put cameras on an IoT VLAN or guest SSID, and view them through a VPN.",
                          "Since April 2024 UK law (PSTI) bans universal default passwords on new connectable products and requires a published support period: check it before buying.",
                          "DeezAI's port check and network scan (at home, with permission) show which devices listen on camera ports."]},
        ]},
        {"id": "ics", "title": "ICS / SCADA and PLC hardening", "intro": "Industrial control systems run factories, water and power. Packet Tracer 9 includes industrial devices for safe practice.", "cards": [
            {"name": "What a PLC is", "tag": "Programmable Logic Controller",
             "what": "A rugged computer that reads sensors and drives motors and valves in a fixed scan cycle (read inputs, run logic, write outputs), "
                     "programmed in IEC 61131-3 languages such as ladder logic and structured text. SCADA and HMIs supervise many PLCs over protocols "
                     "like Modbus/TCP, DNP3, EtherNet/IP, PROFINET and OPC UA. Many older protocols have no authentication at all.",
             "links": [["CISA: industrial control systems", "https://www.cisa.gov/topics/industrial-control-systems"],
                       ["NIST SP 800-82 Rev. 3: OT security guide", "https://csrc.nist.gov/pubs/sp/800/82/r3/final"]]},
            {"name": "OT / IT segmentation", "tag": "Purdue model · IEC 62443 zones and conduits",
             "what": "Keep the control network apart from the office network and the internet. Group assets into zones by risk and allow only named "
                     "flows ('conduits') between them, through an industrial DMZ.",
             "links": [["ISA/IEC 62443 series", "https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards"],
                       ["NCSC: operational technology", "https://www.ncsc.gov.uk/collection/operational-technology"]],
             "steps": ["Inventory every OT asset, its firmware and who talks to it.",
                       "Put a firewall/DMZ between IT and OT; no direct internet access for PLCs or HMIs (search engines like Shodan index thousands that are).",
                       "Remote access only through a jump host with MFA and session recording, switched on when needed.",
                       "Monitor OT traffic passively (an IDS that understands industrial protocols) rather than scanning PLCs actively, which can crash them."]},
            {"name": "Hardening a PLC", "tag": "practical checklist",
             "what": "Steps that apply to most vendors; check your vendor's security manual for the exact settings.",
             "links": [["Top 20 Secure PLC Coding Practices", "https://www.plc-security.com"],
                       ["CISA ICS advisories", "https://www.cisa.gov/news-events/cybersecurity-advisories/ics-advisories"]],
             "steps": ["Put the physical key switch in RUN (not PROGRAM/REMOTE) so logic cannot be changed over the network.",
                       "Turn on the controller's access protection / password and change every default credential.",
                       "Disable unused services: web server, FTP, Telnet, SNMP v1/v2, unused fieldbus ports.",
                       "Use signed firmware and verify updates; follow vendor and CISA advisories.",
                       "Validate inputs in the logic (range checks, plausibility), and keep safety systems (SIS) independent.",
                       "Back up project files and logic offline, and compare running logic with the backup regularly.",
                       "Log changes and mode switches and send the logs to a protected server."]},
        ]},
        {"id": "privacy", "title": "Privacy and wireless metadata", "intro": "What your devices broadcast without you doing anything, and how to reduce it.", "cards": [
            {"name": "How devices can be tracked", "tag": "awareness demonstration",
             "what": "Even without connecting, phones and laptops send Wi-Fi probe requests (sometimes naming networks they remember), Bluetooth "
                     "advertisements, and hardware (MAC) addresses. Shops, venues and stalkers can log these to count, re-identify or follow a device. "
                     "Photos can carry GPS location in EXIF metadata, and apps send telemetry such as advertising IDs.",
             "links": [["AEPD: Wi-Fi tracking technologies (English PDF)", "https://www.aepd.es/guides/wi-fi-tracking-technologies-guidance-for-data-controllers.pdf"]],
             "steps": ["See it yourself, safely: open DeezAI's Nearby devices panel at home to list Bluetooth devices around you, and notice how many you can name.",
                       "Look at your phone's Wi-Fi list of saved networks: each is a name your phone may look for in public.",
                       "Check a photo's details on your phone or computer for a location field before you share it."]},
            {"name": "Countermeasures", "tag": "do these today",
             "what": "Modern systems already randomise a lot; make sure it is switched on.",
             "links": [["iPhone/iPad: private Wi-Fi address", "https://support.apple.com/en-us/102509"],
                       ["Android: MAC randomisation", "https://source.android.com/docs/core/connect/wifi-mac-randomization-behavior"],
                       ["Windows: Wi-Fi and random hardware addresses", "https://support.microsoft.com/windows/060ad2e9-526e-4f1c-9f3d-fe6a842640ed"]],
             "steps": ["Private / randomised MAC address: on for every network (iOS 'Private Wi-Fi Address: Rotating', Android 'Use randomised MAC', Windows 'Random hardware addresses').",
                       "Forget old Wi-Fi networks you no longer use, especially open hotspots.",
                       "Turn off Wi-Fi and Bluetooth 'scanning' for location (Android: Location > Location services) and switch radios off when not needed.",
                       "Audit telemetry: iOS App Privacy Report, Android Privacy dashboard, Windows Privacy & security > Diagnostics & feedback (set to required only).",
                       "Reset or limit the advertising ID; remove location from photos before sharing.",
                       "DeezAI's cookie and permissions panels show trackers and permission changes on this computer."]},
        ]},
    ],
}
