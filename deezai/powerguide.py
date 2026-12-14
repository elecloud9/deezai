# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Electrical units (the Index's Units section) and the Hardware lab's Power supplies section (#106).

Plain-English reference only: DeezAI measures nothing here. Safety first: mains power supplies hold about 325-400 V DC
in their capacitors, which can stay charged after unplugging and can kill, so fault-finding is outside checks only and
never says to open a mains unit. Figures are standards (USB Power Delivery, ATX, IEEE 802.3 PoE) and makers' own
specifications (Raspberry Pi), not shopping advice; no shops or brands of charger are recommended.
"""

# --------------------------------------------------------------------------------------------- units (Index)
# (name, symbol, what it measures, plain words, everyday examples, formula or link to other units)
UNITS = [
    ("Volt", "V", "electrical pressure (potential difference)",
     "How hard electricity is pushed. More volts push more current through the same resistance.",
     ["AA battery 1.5 V", "Raspberry Pi and ESP32 pins 3.3 V", "USB 5 V", "laptop charger about 20 V", "car battery 12 V",
      "Power over Ethernet 44-57 V", "UK mains 230 V AC (it peaks at about 325 V)", "inside a mains power supply up to about 400 V DC"],
     "V = I × R (volts = amps × ohms)"),
    ("Ampere (amp)", "A", "current: how much charge flows each second",
     "How much electricity is flowing. 1 amp is 1 coulomb of charge passing every second.",
     ["phone charging 1-3 A", "USB-C cable 3 A, or 5 A if rated for it", "UK plug fuses 3 A, 5 A or 13 A", "a desktop PC's 12 V rail tens of amps"],
     "I = V ÷ R"),
    ("Ohm", "Ω", "resistance: how much something resists current",
     "How hard it is for electricity to get through. Thin, long or hot wires resist more.",
     ["resistor for an LED 220-330 Ω", "pull-up resistor 10 kΩ", "a short circuit close to 0 Ω (dangerous: a huge current flows)", "dry skin far higher than wet skin, which is why water and electricity don't mix"],
     "R = V ÷ I"),
    ("Watt", "W", "power: how fast energy is used or delivered",
     "How much work electricity does each second. Chargers and power supplies are sold by watts.",
     ["Raspberry Pi 5 supply 27 W", "phone charger 20-45 W", "laptop charger 65-140 W (USB-C up to 240 W)", "desktop PC power supply 450-1000 W", "kettle about 3000 W"],
     "P = V × I (watts = volts × amps), so 20 V × 3 A = 60 W"),
    ("Watt-hour and kilowatt-hour", "Wh, kWh", "energy: power used over time",
     "How much energy a battery holds, or how much you used. 1 kWh is 1000 W for one hour: the unit on an electricity bill.",
     ["phone battery about 15-20 Wh", "laptop battery about 50-100 Wh", "many airlines allow up to 100 Wh per battery in the cabin without asking", "a 1000 W heater for one hour uses 1 kWh"],
     "Wh = W × hours; 1 Wh = 3600 J"),
    ("Milliamp-hour", "mAh", "battery charge (capacity)",
     "How much charge a battery holds at its own voltage. Compare batteries in Wh, because mAh ignores the voltage.",
     ["phone battery about 4000-5000 mAh at 3.85 V", "power bank 10,000 mAh at 3.7 V is about 37 Wh"],
     "Wh = mAh × V ÷ 1000; 1 mAh = 3.6 C"),
    ("Coulomb", "C", "electric charge (an amount of electricity)",
     "A quantity of electrical charge, like litres for water. Current is coulombs per second.",
     ["1 A for 1 second moves 1 C", "1 mAh is 3.6 C", "a capacitor stores charge: Q = C × V"],
     "Q = I × t (coulombs = amps × seconds)"),
    ("Farad", "F", "capacitance: how much charge a capacitor stores per volt",
     "A capacitor is a small, fast store of charge. Big ones in power supplies stay charged after unplugging.",
     ["microfarads (µF) in most electronics", "a power supply's main capacitor about 100-470 µF at up to 400 V: about 26 J at 330 µF, enough to hurt badly"],
     "Q = C × V; energy E = ½ × C × V²"),
    ("Joule", "J", "energy",
     "The basic unit of energy. A watt is one joule every second.",
     ["1 Wh = 3600 J", "lifting an apple 1 metre takes about 1 J", "a charged power supply capacitor can hold tens of joules"],
     "E = P × t (joules = watts × seconds)"),
    ("Hertz", "Hz", "frequency: how many times a second something repeats",
     "How fast something cycles: mains power, a processor clock, radio waves.",
     ["UK mains 50 Hz, US 60 Hz", "processor about 3-5 GHz", "Wi-Fi 2.4, 5 and 6 GHz", "a switching power supply about 50-500 kHz"],
     "f = 1 ÷ time for one cycle"),
    ("Henry", "H", "inductance: how much a coil resists changes in current",
     "Coils (inductors) smooth current in power supplies. The buzz you sometimes hear (coil whine) comes from them.",
     ["millihenries (mH) and microhenries (µH) in power supply filters"],
     "V = L × (change in current ÷ time)"),
    ("Volt-ampere", "VA", "apparent power, used to rate a UPS",
     "A UPS (battery backup) is rated in VA and W. Watts are what your devices use; VA is usually higher. Check both.",
     ["a 1000 VA UPS might give only 600 W", "add up the watts of everything plugged in, then add a quarter"],
     "W = VA × power factor (about 0.6-1)"),
    ("AC and DC", "~ and ⎓", "two kinds of current",
     "AC (alternating current) changes direction many times a second: mains power. DC (direct current) flows one way: batteries, USB and everything inside a computer. A power supply turns mains AC into low-voltage DC.",
     ["the wall socket is AC", "the charger's output is DC", "the symbol ⎓ on a label means DC"],
     "Peak AC = RMS × √2, so 230 V mains peaks at about 325 V"),
    ("Prefixes: µ, m, k, M, G", "µ m k M G", "how big or small a number is",
     "The letters in front of a unit scale it by a thousand each step.",
     ["µ (micro) = one millionth", "m (milli) = one thousandth: 500 mA = 0.5 A", "k (kilo) = 1000: 10 kΩ", "M (mega) = a million", "G (giga) = a thousand million: 3 GHz"],
     "1 A = 1000 mA = 1,000,000 µA"),
]


def unit_entries():
    """The units as Index entries (kind "unit"); the guide is in the Hardware lab's Power supplies section."""
    return [{"term": f"{name} ({sym})", "kind": "unit", "url": "/hardware#power", "what": plain,
             "unit": {"symbol": sym, "measures": measures, "examples": ex, "formula": formula}}
            for name, sym, measures, plain, ex, formula in UNITS]


# --------------------------------------------------------------------------------------------- power supplies
DANGER = ("Mains power supplies (laptop chargers, PC power units, phone plugs) store about 325-400 volts DC in their "
          "capacitors. That charge can stay after you unplug them, and it can kill. Never open one. Everything in this "
          "guide is checked from the outside; if a check points inside the box, replace the unit or take it to a qualified repairer.")

PHONES = [
    # (kind, volts, current, up to, notes)
    ("USB-A (older chargers)", "5 V", "0.5-2.4 A", "about 12 W", "slow; fine for earbuds, watches, old phones"),
    ("USB-C, no Power Delivery", "5 V", "1.5 or 3 A", "15 W", "basic USB-C chargers and ports"),
    ("USB-C Power Delivery (standard range)", "5, 9, 15 or 20 V", "up to 3 A; 5 A at 20 V with a 5 A cable", "60 W; 100 W with a 5 A cable", "phones, tablets, most laptops. The device and charger agree the voltage first"),
    ("USB-C Power Delivery (extended range, PD 3.1)", "28, 36 or 48 V", "5 A", "140, 180 or 240 W", "big laptops; needs an EPR cable and an EPR charger"),
    ("USB-C PPS (programmable)", "fine steps, e.g. 3.3-21 V", "up to 5 A", "varies", "some phones' 'super fast' charging adjusts the voltage as the battery fills"),
    ("Barrel (round) connector", "fixed, often 19-20 V for laptops", "printed on the label", "printed on the label", "voltage, plug size and polarity must all match exactly"),
]

PHONE_RULES = [
    ("Volts must match", "USB-C sorts this out by itself. A barrel charger must have the same voltage as the device's label, and the same polarity symbol."),
    ("Watts: same or more is fine", "A bigger charger is safe: the device only takes what it needs. A smaller one charges slowly, or a laptop may say 'plugged in, not charging'."),
    ("The cable matters", "Above 60 W, USB-C needs a 5 A cable (it has a chip inside, an 'e-marker'); above 100 W, an EPR (240 W) cable. Cheap cables limit the power and can get hot."),
    ("Buy safe chargers", "Look for UKCA or CE marking and buy from a seller you trust. Fake chargers skip the insulation inside, and they cause fires and shocks."),
    ("Public USB ports", "A USB socket in a café or airport could carry data as well as power ('juice jacking'). Use your own plug, a power bank, or a charge-only cable."),
]

PC_RAILS = [
    # (rail, wire colour, powers, ATX allows)
    ("+12 V", "yellow", "processor, graphics card, fans, drive motors: most of the power", "11.40-12.60 V (±5%)"),
    ("+5 V", "red", "USB ports, SATA drive electronics, older parts", "4.75-5.25 V (±5%)"),
    ("+3.3 V", "orange", "parts of the motherboard, memory and expansion cards", "3.14-3.47 V (±5%)"),
    ("+5 V standby", "purple", "stays on while the PC is 'off' (wake on keyboard or network)", "4.75-5.25 V"),
    ("−12 V", "blue", "old serial ports; barely used now", "−10.8 to −13.2 V (±10%)"),
    ("Ground", "black", "the return path for every rail", "0 V"),
    ("Power on (PS_ON)", "green", "the motherboard joins it to ground to switch the PSU on", "a signal, not a supply"),
    ("Power good (PWR_OK)", "grey", "the PSU says 'my voltages are steady'", "a signal, about 5 V when good"),
]

PC_NOTES = [
    ("Connectors", "24-pin motherboard; 4+4-pin processor (EPS); 6+2-pin graphics card (PCIe); the 16-pin 12V-2x6 graphics connector on ATX 3.x units (up to 600 W: push it fully home and don't bend it near the plug); SATA for drives."),
    ("How many watts?", "Add the processor's and graphics card's power, plus about 100 W for the rest, then choose a PSU that runs at roughly half to two-thirds of its rating."),
    ("Efficiency ratings", "80 PLUS White, Bronze, Silver, Gold, Platinum and Titanium: higher wastes less as heat. It says nothing about safety or quality on its own."),
    ("Laptops", "There is no separate PSU inside: the charger (brick or USB-C) is the power supply, and the battery is the backup."),
    ("Battery backup (UPS)", "Keeps a PC or router running through short cuts and lets it shut down cleanly. Check its watts as well as its VA (see the Units section of the Index)."),
]

BOARDS = [
    # (board, supply, logic level, notes)
    ("Raspberry Pi 5", "5.1 V, 5 A through USB-C Power Delivery (official supply 27 W)", "3.3 V", "on a weaker supply its USB ports are limited and it may warn about power"),
    ("Raspberry Pi 4", "5.1 V, 3 A through USB-C (official supply 15 W)", "3.3 V", "a phone charger often isn't enough under load"),
    ("Raspberry Pi Zero 2 W", "5 V, 2.5 A through micro-USB", "3.3 V", "small but still needs a steady supply"),
    ("Raspberry Pi Pico", "USB 5 V, or 1.8-5.5 V on its VSYS pin", "3.3 V", "can run from a few AA batteries"),
    ("ESP32 boards", "USB 5 V, or 3.3 V on the 3V3 pin", "3.3 V", "Wi-Fi bursts draw spikes of current: a weak cable causes resets"),
    ("Arduino Uno", "USB 5 V, or 7-12 V on the barrel jack", "5 V", "its 5 V signals can damage 3.3 V boards: use a level shifter"),
]

BOARD_RULES = [
    ("3.3 V pins mean 3.3 V", "Raspberry Pi, Pico and ESP32 pins take 3.3 V at most. Putting 5 V on one can destroy the chip."),
    ("Check for undervoltage", "On a Raspberry Pi, run  vcgencmd get_throttled : 0x0 is good. Anything else means the supply dipped (below about 4.63 V) or the Pi got too hot."),
    ("Bench power supply", "Set the voltage first, then set the current limit low (say 0.2 A) before you connect, and raise it slowly. The limit stops a mistake turning into smoke."),
    ("Lithium batteries", "A Li-ion or LiPo cell is 3.7 V nominal and 4.2 V full. Use cells with protection, a proper charger, never puncture or crush them, and stop if one swells. Keep them off soft surfaces while charging."),
]

POE = [
    # (standard, also called, power at the switch, power at the device, voltage)
    ("IEEE 802.3af (Type 1)", "PoE", "15.4 W", "12.95 W", "44-57 V"),
    ("IEEE 802.3at (Type 2)", "PoE+", "30 W", "25.5 W", "50-57 V"),
    ("IEEE 802.3bt (Type 3)", "PoE++, 4-pair", "60 W", "51 W", "50-57 V"),
    ("IEEE 802.3bt (Type 4)", "PoE++, 4-pair", "90 W", "71.3 W", "52-57 V"),
]

POE_NOTES = [
    ("What it powers", "Security cameras, Wi-Fi access points, desk phones, and a Raspberry Pi with a PoE+ HAT: one network cable carries data and power."),
    ("It asks first", "Standard PoE checks that the device wants power before sending any, so a normal laptop on a PoE port is safe."),
    ("Passive PoE: careful", "Cheap 'passive' injectors put 24 V or 48 V on the cable all the time, without asking. Plugged into a device that doesn't expect it, they can damage it. Label them."),
    ("Cable", "Cat5e or better, up to 100 metres. Thin or copper-clad aluminium cable gets warm and drops voltage."),
    ("Security", "A PoE switch port powers whatever is plugged in, so an outdoor camera's cable is a way into your network. Turn off unused ports and put cameras on their own VLAN (see the Firewall lab)."),
]

FAULT_STEPS = [
    ("1. Stop if it's dangerous", "A burning smell, smoke, crackling, a swollen case or battery, or a unit too hot to hold: unplug it at the wall (if you can do so safely) and stop. Don't use it again."),
    ("2. The simple things", "Try another wall socket; check the switch on the back of a PC power unit (I = on); swap the mains lead. In the UK, check the plug's fuse with the plug out of the wall, and replace it with the same rating."),
    ("3. Read the labels", "Compare the charger's output (volts, and amps or watts) with what the device's label or manual asks for. Wrong volts, or far too few watts, explains most 'won't charge' problems."),
    ("4. Swap one thing at a time", "Another cable, another charger of the right kind, another device on the same charger. Change one thing each time so you know which part is at fault."),
    ("5. USB-C: measure it", "A USB-C power meter (a small in-line display) shows the volts and amps actually agreed. A laptop on 5 V instead of 20 V means the cable or charger can't do Power Delivery."),
    ("6. Barrel charger: multimeter", "Set the meter to DC volts (V⎓), the 20 V range or auto. With the charger plugged in, touch the red probe inside the plug's centre and the black probe on the outside (for a centre-positive symbol). It should read close to the label, perhaps a little higher with nothing connected. Only ever measure the low-voltage plug end."),
    ("7. Desktop PC: does anything happen?", "Lights or fans but no picture usually isn't the PSU. Nothing at all: check the 24-pin and 4+4-pin plugs are fully home and the case's power button lead is on the right pins."),
    ("8. Desktop PC: a PSU tester", "A plug-in ATX tester shows each rail and the power-good signal. Compare with the ATX table above: 12 V should read 11.40-12.60 V."),
    ("9. Desktop PC: the green-wire start test", "With the unit switched off, unplugged from the wall and disconnected from every part, join the green wire (PS_ON) to any black wire (ground) on the 24-pin plug with an insulated jumper made for it. Then plug in and switch on: the fan should spin. This shows only that it starts, not that it is healthy under load. Switch off and unplug before removing the jumper."),
    ("10. When to stop", "If the unit is dead, cuts out under load, or the tester shows a rail out of range: replace it, or take it to a qualified repairer. Never open a mains PSU or charger. Recycle the old one at a WEEE (electrical waste) point."),
]

SYMPTOMS = [
    ("Completely dead", "socket, plug fuse, mains lead, back switch, then the PSU or charger itself"),
    ("Turns on, then straight off", "a short somewhere (a loose screw under the motherboard, a bad component) or a failing PSU: disconnect extras and try again"),
    ("Reboots under heavy load (games, video)", "PSU too small or failing, or overheating: check temperatures in Computer statistics"),
    ("'Plugged in, not charging' (laptop)", "charger has too few watts, the cable can't carry them, or the battery is worn"),
    ("Raspberry Pi lightning bolt or warning", "undervoltage: use the official supply and a short, thick cable"),
    ("High-pitched whine", "coil whine: usually harmless, but a new or changed noise is worth watching"),
    ("Burning smell or hot plastic", "stop at once (step 1)"),
]


def report():
    return {"danger": DANGER, "phones": PHONES, "phone_rules": PHONE_RULES, "pc_rails": PC_RAILS, "pc_notes": PC_NOTES,
            "boards": BOARDS, "board_rules": BOARD_RULES, "poe": POE, "poe_notes": POE_NOTES, "fault": FAULT_STEPS,
            "symptoms": SYMPTOMS, "units": [{"name": n, "symbol": s, "measures": m} for n, s, m, *_ in UNITS]}
