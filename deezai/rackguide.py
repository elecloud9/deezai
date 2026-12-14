# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Cabinets and racks (#122): the Hardware lab's guide to 19-inch racks, from 1U to a full data-centre cabinet.

Plain words of DeezAI's own. Dimensions follow the rack standards (EIA-310 and IEC 60297). Makers are named so people
know the words, never recommended; links open freely licensed photos (Wikimedia Commons) or Wikipedia, never a shop.
The rack drawing is DeezAI's own example layout, drawn in the page.
"""
from urllib.parse import quote_plus

UPDATED = "December 2026"


def photos_url(words):
    return "https://commons.wikimedia.org/w/index.php?title=Special:MediaSearch&type=image&search=" + quote_plus(words)


def read_url(words):
    return "https://en.wikipedia.org/w/index.php?go=Go&search=" + quote_plus(words)


# The basics, as cards: (title, text)
BASICS = [
    ("A rack unit (U)", "Height is counted in rack units: 1U is 44.45 mm (1.75 inches). A 2U server is 88.9 mm tall, a 5U one 222.25 mm. "
                        "Each U has three holes on each rail, spaced 15.9, 15.9 and 12.7 mm, so kit lines up the same in every rack. "
                        "A 1U front panel is slightly shorter (about 43.7 mm), so units slide in and out without catching."),
    ("Why 19 inches", "The front panel, with its mounting ears, is 482.6 mm (19 inches) wide. The rail holes are 465.1 mm apart, centre "
                      "to centre, and the gap between the rails is at least 450 mm, which is how wide the kit's body can be. The rules are "
                      "EIA-310 and IEC 60297, so any maker's kit fits any maker's rack."),
    ("Width of the cabinet", "The 19-inch rails sit inside a cabinet that is 600 mm or 800 mm wide on the outside. 600 mm is just enough "
                             "for the rails; 800 mm leaves channels at the sides for cables and upright power strips, which network racks "
                             "with many patch leads need. Older telecom sites also use 23-inch racks."),
    ("Depth", "Wall cabinets are 400 to 600 mm deep, network cabinets 600 to 800 mm, server cabinets 1000 to 1200 mm. Measure the "
              "deepest unit, then add 100 to 150 mm behind it for plugs and cables, and room in front for the door."),
    ("Height", "Wall cabinets hold 6U to 24U. Floor cabinets are usually 24U, 42U (about 2 m tall) or 47U (about 2.2 m); data centres "
               "use 48U and more. Check the doorways and lifts on the way in, as a 47U cabinet may not stand up under a low ceiling."),
    ("Holes and fixings", "Square holes take cage nuts (usually M6) that you clip in where you need them; threaded holes take screws "
                          "directly; round unthreaded holes suit rails that clip in. Server rails often fit square and round holes "
                          "without nuts. Use a cage-nut tool: fingers slip."),
    ("Kinds of rack", "Two-post (relay) racks hold light network kit by its front ears. Four-post open frames hold servers on rails. "
                      "Enclosed cabinets add doors, side panels, locks and airflow control. Wall-mounted cabinets suit small offices "
                      "and labs. Sealed or outdoor cabinets (with an IP rating) protect kit in factories and street cabinets."),
]

# Common sizes: (kind, height, width x depth, good for)
SIZES = [
    ("Small wall cabinet", "6U to 12U", "600 x 400-600 mm", "a home lab or small office: patch panel, switch, router, small shelf"),
    ("Large wall cabinet", "15U to 24U", "600 x 600 mm", "a branch office network with a small UPS"),
    ("Network cabinet", "42U or 47U", "800 x 800-1000 mm", "many patch panels and switches; side channels for cables"),
    ("Server cabinet", "42U, 47U or 48U", "600 or 800 x 1000-1200 mm", "servers, storage and a UPS on rails"),
    ("Open frame, four post", "42U to 48U", "about 600 x 600-1000 mm", "labs and data halls already behind locked doors"),
    ("Two-post relay rack", "42U to 45U", "about 500 mm wide, no depth", "light network kit fixed by its front ears"),
]

# What goes in: (name, usual height, what it does, connects with, power, photo words)
CONTENTS = [
    ("Patch panel", "1U (24 ports) or 2U (48)", "Ends the building's fixed cabling in neat numbered sockets, so short patch leads connect each "
     "wall socket to the switch. Copper (RJ45) or fibre (LC, SC).", "RJ45 or fibre sockets at the front; the building cables punched down at the back", "none", "patch panel"),
    ("Cable manager", "1U or 2U", "Brushes or rings that guide patch leads between a panel and a switch, so ports stay visible and "
     "cables don't pull on them.", "-", "none", "rack cable management"),
    ("Network switch", "1U", "Connects everything on the network: 24 or 48 RJ45 ports plus fast uplinks (SFP or SFP+ slots for fibre "
     "or copper modules). PoE models also power phones, cameras and access points.", "RJ45, SFP slots, a console port", "one or two power units; PoE models draw far more", "network switch rack"),
    ("Router and firewall", "1U (some 2U)", "Joins the inside network to the internet and other sites, and decides what may pass. "
     "Many have two power units.", "RJ45 and SFP, a console port, sometimes a 4G/5G modem", "one or two power units", "rack mounted firewall"),
    ("Server", "1U to 4U", "Runs the services. Slides out on rails for repairs. Usually has two power units (one per feed) and a "
     "separate management port (a BMC: iDRAC, iLO or IPMI) that can switch it on and off remotely.", "RJ45 or SFP, a management port, USB and VGA at the front", "two power units, C13/C14 or C19/C20 cords", "rack server"),
    ("Storage (NAS or SAN)", "2U to 4U", "Many drives in one box for shared files and backups. Heavy: mount it low.", "RJ45 or SFP, sometimes SAS", "two power units", "storage server rack"),
    ("KVM switch", "1U", "One keyboard, screen and mouse for many servers: you switch between them. An IP KVM does the same over the "
     "network, from anywhere.", "a cable or dongle to each server's USB and video", "small adapter or PDU outlet", "KVM switch"),
    ("KVM console drawer", "1U", "A fold-out screen and keyboard on rails, to work on a server standing at the rack.", "to the KVM switch", "PDU outlet", "rack console LCD keyboard drawer"),
    ("Console server", "1U", "Many serial (console) ports, usually on RJ45 sockets, wired to the setup ports of switches, routers and "
     "firewalls. You reach each device's console over the network, or over its own 4G modem when the network is down "
     "(out-of-band management).", "RS-232 on RJ45 (often the Cisco pin-out) to each device; RJ45 to the management network", "one or two power units", "console server"),
    ("Serial device server", "1U, or small on a DIN rail", "Turns RS-232, RS-422 or RS-485 serial ports into network connections, "
     "so older serial kit (meters, PLCs, sensors, Modbus RTU) can be reached over Ethernet. Gateways also turn Modbus RTU into Modbus TCP.",
     "serial terminals or DB9 to the device; RJ45 to the network", "DC (12 to 48 V) or a small adapter", "serial device server"),
    ("Media converter chassis", "1U or 2U", "A shelf of small converters between copper (RJ45) and fibre. Fibre goes further, ignores "
     "electrical noise and keeps buildings electrically separate (no earth loops).", "RJ45 one side, fibre (SFP, LC) the other", "one shared power supply", "media converter fiber"),
    ("Radio units", "2U to 4U", "Rack-mounted radio transceivers, repeaters and base stations for two-way radio, links between sites "
     "or telemetry. The antenna is outside: its coax cable comes in through a surge (lightning) arrester bonded to the earth bar.",
     "coax (often N-type) to the antenna; RJ45 or serial for control", "often DC (12 or 48 V) from a supply with a battery", "radio repeater rack"),
    ("Satellite communications", "1U or 2U", "A satellite modem or router talks to the dish outside through a long coax cable "
     "(the dish has its own transmitter and receiver). Used where there's no fibre or as a backup link. The same surge "
     "protection and earthing as radio.", "coax (F- or N-type) to the dish; RJ45 to the network", "PDU outlet; it also powers the dish's electronics through the coax", "satellite modem"),
    ("Time server (GNSS)", "1U", "Takes exact time from GPS or Galileo satellites through a roof antenna and shares it over the network "
     "(NTP or PTP), so logs from every device line up: vital when you investigate an incident.", "coax to the antenna; RJ45", "PDU outlet", "GPS time server"),
    ("PDU (power distribution unit)", "1U across, or 0U upright at the back", "The rack's power strip. Basic ones just share power; "
     "metered ones show the load; switched ones can turn each outlet off over the network. Outlets are usually C13 (up to 10 A) and C19 (up to 16 A).",
     "a 16 A or 32 A industrial plug (IEC 60309) or a UK plug to the wall", "the feed for everything else", "power distribution unit rack"),
    ("UPS (uninterruptible power supply)", "1U to 6U, plus battery packs", "A battery that keeps kit running through cuts and "
     "cleans up the mains. Online (double-conversion) types always run the load from the battery side; line-interactive ones "
     "switch over in a few milliseconds. Very heavy: always at the bottom.", "mains in; outlets or a hard-wired output; a network card to tell servers to shut down", "its own feed", "UPS rack mount"),
    ("ATS (automatic transfer switch)", "1U", "Gives a device with only one power unit two feeds: if feed A fails, it switches to B in milliseconds.", "two inputs (A and B), outlets for single-cord kit", "both feeds", "automatic transfer switch"),
    ("Shelf", "1U or 2U, fixed or sliding", "Holds kit that isn't made for a rack: a small PC, a modem, a test meter.", "-", "-", "rack shelf"),
    ("Blanking panel", "1U or 2U", "Fills every empty U at the front. Without them, hot air from the back loops round to the front and "
     "the kit breathes its own exhaust.", "-", "-", "rack blanking panel"),
    ("Fans and sensors", "roof or 1U", "Roof fans or fan trays move hot air out. Sensors report temperature, humidity, a door opened, "
     "smoke or a water leak.", "RJ45 to a monitoring unit", "small", "rack temperature sensor"),
    ("Earth (bonding) bar", "on the frame", "Every metal part, door and unit is bonded to the building's earth here: for safety, and so "
     "surge arresters for radio and satellite cables have somewhere to send a strike.", "green and yellow earth wires", "-", "earth bonding bar"),
]

# Dual power: (title, text)
DUAL = [
    ("Why two feeds", "One failure (a power unit, a cord, a power strip, a breaker or a UPS) shouldn't stop anything. So each "
                      "rack gets two separate feeds, called A and B, ideally from different circuits and different UPSs."),
    ("Two PDUs, two colours", "Fit one PDU per feed, one down each side at the back. Label them A and B and use two colours of power "
                              "cord, so nobody plugs both cords of a server into the same feed by mistake."),
    ("Dual power units", "Servers, switches and firewalls with two power units get one cord to PDU A and one to PDU B. Each power unit "
                         "must carry the whole load on its own (this is called 1+1)."),
    ("Kit with one power unit", "Use an ATS, which feeds it from A and switches to B if A fails, or accept that it goes off with its feed."),
    ("Keep each feed under half", "In normal use keep each feed below 50% of its rating (many keep below 40%). If A fails, B takes "
                                  "everything, and it mustn't trip."),
    ("Test it", "In a planned maintenance window, switch feed A off on purpose and check every device stays up on B. Then do the same with B."),
    ("Never", "Never chain one power strip into another, never plug a UPS into a PDU on the same feed, and leave new feeds, industrial "
              "(IEC 60309) sockets and hard-wired UPSs to a qualified electrician. Mains can kill."),
]

# Planning a rack, in order: (step, what to do)
PLAN = [
    ("List the kit", "For each unit: height in U, depth, weight, watts it draws, plugs and power cords, and which way air flows through it."),
    ("Heavy at the bottom", "UPS and battery packs at the very bottom, then storage, then servers. Patch panels and switches near the "
                            "top, where the building cables come in. Never pull out two heavy servers at once: the cabinet can tip."),
    ("Add up the weight", "Check the cabinet's load rating (for example, up to 15,000 N, about 1,500 kg, with front and rear mounting "
                          "levels) and the floor's. Fit the anti-tilt feet or bolt it down."),
    ("Add up the heat", "Every watt used turns into heat: 1 W is about 3.41 BTU an hour. Air goes in at the front and out at the back; "
                        "rows face each other so fronts share a cold aisle and backs a hot aisle. Fill gaps with blanking panels."),
    ("Add up the power", "Total watts per feed, kept under half each (see Dual power). Count outlets of each type (C13, C19) on each PDU."),
    ("Plan the cables", "Label both ends of every cable; use colours by purpose; keep power and data apart; don't bend fibre tightly; "
                        "leave service loops so units can slide out on their rails."),
    ("Lock it and log it", "Lock the doors and side panels, keep the keys signed for, and fit a door sensor. Physical access beats most passwords."),
    ("Draw it", "Keep a drawing (an elevation, like the one below) and update it with every change. It's the map you need when something fails."),
]

# Cybersecurity: what to watch in a rack (title, text)
SECURITY = [
    ("Management ports are the keys", "Console servers, KVM over IP, server management ports (BMC: iDRAC, iLO, IPMI) and switched PDUs "
                                      "can power things off, reinstall them or read their screens. Put them on a separate management "
                                      "network, never on the internet, with their own strong passwords and MFA where offered."),
    ("Default passwords", "PDUs, UPS network cards, KVMs and console servers often ship with a default login. Change every one, and turn "
                          "off what you don't use (old web pages, Telnet, SNMP v1/v2)."),
    ("Out-of-band links", "A 4G modem in a console server is a door that skips the firewall. Lock it down to known numbers or a VPN, and log every use."),
    ("Time and logs", "Point every device at the rack's time server, and send their logs somewhere central. In an incident, matching times is half the job."),
    ("Physical access", "Anyone at the rack can plug in a laptop or a small attack gadget. Locked doors, a sensor on each door, cameras "
                        "where it matters, and a check of what's plugged in. See the Pentest hardware guide for what to look for."),
]

# Makers: (name, what they're known for, wikipedia words, photo words). Named so you know the words, not recommended.
MAKERS = [
    ("Rittal", "German maker of enclosures; its TS IT and newer VX IT network and server racks are common in Europe.", "Rittal", "Rittal rack"),
    ("APC by Schneider Electric", "NetShelter racks, PDUs and UPSs.", "APC by Schneider Electric", "APC NetShelter"),
    ("Vertiv", "Racks, PDUs, UPSs and cooling (formerly Emerson Network Power, with the Knürr and Liebert names).", "Vertiv", "Vertiv rack"),
    ("Eaton", "UPSs, PDUs and racks.", "Eaton Corporation", "Eaton UPS rack"),
    ("nVent Schroff", "19-inch subracks, cases and cabinets for electronics and industry.", "Schroff", "Schroff 19-inch"),
    ("Legrand (Minkels)", "Data-centre racks and containment.", "Legrand", "Minkels rack"),
    ("Panduit", "Cabinets, cabling, patch panels and cable management.", "Panduit", "Panduit rack"),
]

# DeezAI's own example 42U layout, top to bottom: (top U, height in U, label, kind)
EXAMPLE = {
    "title": "An example 42U cabinet for an office and lab (front view)",
    "height": 42,
    "side": ["PDU A (0U, left side, back)", "PDU B (0U, right side, back)"],
    "units": [
        (42, 1, "Patch panel, 24 ports", "net"), (41, 1, "Cable manager", "blank"), (40, 1, "Switch, 48 ports, PoE", "net"),
        (39, 1, "Cable manager", "blank"), (38, 1, "Firewall", "net"), (37, 1, "Router (two internet links)", "net"),
        (36, 1, "Console server, 16 serial ports", "mgmt"), (35, 1, "Media converters, copper to fibre", "net"),
        (34, 1, "Time server (GNSS)", "comms"), (33, 1, "Blanking panel", "blank"),
        (32, 1, "KVM console drawer", "mgmt"), (31, 1, "KVM switch, 8 ports", "mgmt"), (30, 1, "Blanking panel", "blank"),
        (29, 2, "Server 1 (2U, two power units)", "server"), (27, 1, "Server 2 (1U)", "server"), (26, 1, "Server 3 (1U)", "server"),
        (25, 2, "Blanking panels", "blank"), (23, 3, "Radio repeater (3U)", "comms"), (20, 1, "Satellite modem", "comms"),
        (19, 1, "Serial device server", "mgmt"), (18, 2, "Shelf: 4G router, small PC", "net"),
        (16, 4, "Storage, 12 drives (4U)", "server"), (12, 3, "Blanking panels", "blank"), (9, 1, "ATS (two feeds for single-cord kit)", "power"),
        (8, 1, "Earth bar and surge arresters", "power"), (7, 1, "Blanking panel", "blank"),
        (6, 3, "UPS A (3U)", "power"), (3, 3, "UPS B (3U)", "power"),
    ],
}

KINDS = {"net": "Network", "server": "Servers and storage", "mgmt": "Management (KVM, console)", "comms": "Radio, satellite and time",
         "power": "Power", "blank": "Blanking and cable management"}

READ = [("19-inch rack", read_url("19-inch rack")), ("Rack unit", read_url("Rack unit")), ("Power distribution unit", read_url("Power distribution unit")),
        ("Uninterruptible power supply", read_url("Uninterruptible power supply")), ("KVM switch", read_url("KVM switch")),
        ("Console server", read_url("Console server")), ("Hot aisle/cold aisle", read_url("Hot aisle cold aisle")),
        ("Out-of-band management", read_url("Out-of-band management"))]


def check_example():
    """The drawing must add up: every U from 1 to the top used exactly once."""
    used = []
    for top, h, _label, kind in EXAMPLE["units"]:
        assert kind in KINDS, kind
        used += list(range(top - h + 1, top + 1))
    return sorted(used) == list(range(1, EXAMPLE["height"] + 1))


def report():
    return {"updated": UPDATED, "basics": [{"title": t, "text": x} for t, x in BASICS],
            "sizes": [dict(zip(("kind", "height", "size", "good"), s)) for s in SIZES],
            "contents": [dict(zip(("name", "height", "what", "connects", "power"), c[:5]), photos=photos_url(c[5])) for c in CONTENTS],
            "dual": [{"title": t, "text": x} for t, x in DUAL], "plan": [{"step": s, "text": x} for s, x in PLAN],
            "security": [{"title": t, "text": x} for t, x in SECURITY],
            "makers": [{"name": n, "what": w, "read": read_url(r), "photos": photos_url(p)} for n, w, r, p in MAKERS],
            "example": {**{k: v for k, v in EXAMPLE.items() if k != "units"},
                        "units": [dict(zip(("top", "h", "label", "kind"), u)) for u in EXAMPLE["units"]]},
            "kinds": KINDS, "read": [{"name": n, "url": u} for n, u in READ]}
