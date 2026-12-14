# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The SCADA and ladder logic tutorial on the Code editors page (/code, section #scada), issues #73 and #112.

Edit the steps here, then run:  python tools/scada_tutorial.py
It writes the steps as JSON into deezai/web/tutorials.html, between the SCADA-TUTORIAL markers.

Body items as the other tutorials (p, code, out, tip, warn, q, table) plus:
  ["ladder", label, rungs]   rungs drawn by the page; rung = {"or": [[el, ...], ...], "and": [el, ...], "out": el, "note": text}
                             el = ["no", tag] | ["nc", tag] | ["cmp", text] | ["fb", name, text] | ["coil", tag] | ["reset", tag] | ["move", text]
  ["demo", "traffic" | "tank"]  a live simulation drawn in the browser (nothing runs on the computer, nothing goes on the network)
  ["circuit"]                 the main circuit and control circuit drawing
  ["links", title, [[text, url], ...]]  links that open in the browser when clicked (free sources only)

Ground rules: a lab you own, in throwaway VMs on a host-only network (192.168.56.0/24); a simulated process only; recognise
and defend: no exploit code and nothing aimed at real plants. Real panel wiring is for qualified electricians.
"""
import json
import pathlib
import re
from urllib.parse import quote_plus

PS = "Type in the VS Code terminal (PowerShell)"
SH = "Type in the VM's terminal (Ubuntu)"


def photos(words):
    return "https://commons.wikimedia.org/w/index.php?title=Special:MediaSearch&type=image&search=" + quote_plus(words)


def wiki(words):
    return "https://en.wikipedia.org/w/index.php?go=Go&search=" + quote_plus(words)


# PLC makers (no shopping links: photos and reading only)
MAKERS = [
    ("Siemens", "SIMATIC LOGO!, S7-1200, S7-1500 (older S7-300/400)", "TIA Portal", "Siemens SIMATIC S7-1200 PLC", "Simatic S7"),
    ("Rockwell Automation (Allen-Bradley)", "Micro800, CompactLogix, ControlLogix", "Studio 5000, Connected Components Workbench", "Allen-Bradley ControlLogix PLC", "Allen-Bradley"),
    ("Schneider Electric", "Modicon M221, M241/M251, M580", "EcoStruxure Machine Expert and Control Expert", "Modicon M580 PLC", "Modicon"),
    ("Mitsubishi Electric", "MELSEC iQ-F (FX5), iQ-R", "GX Works3", "Mitsubishi MELSEC PLC", "Mitsubishi Electric MELSEC"),
    ("Omron", "CP series, NX1P, NJ", "Sysmac Studio, CX-Programmer", "Omron PLC", "Omron"),
    ("ABB", "AC500", "Automation Builder", "ABB AC500 PLC", "ABB AC500"),
    ("Beckhoff", "CX embedded PCs (soft PLC)", "TwinCAT 3", "Beckhoff CX embedded PC", "TwinCAT"),
    ("WAGO", "PFC100, PFC200, CC100", "e!COCKPIT, CODESYS", "WAGO PFC200 controller", "WAGO Kontakttechnik"),
    ("Phoenix Contact", "PLCnext Control (AXC F)", "PLCnext Engineer", "Phoenix Contact PLCnext", "PLCnext"),
    ("Unitronics", "Vision, UniStream (PLC with a built-in screen)", "VisiLogic, UniLogic", "Unitronics Vision PLC HMI", "Unitronics"),
    ("Eaton", "easyE4 (small relay-style controller)", "easySoft", "Eaton easyE4 controller", "Eaton Corporation"),
    ("Open and hobby", "OpenPLC (software PLC), Arduino Opta, Revolution Pi", "OpenPLC Editor, Arduino PLC IDE, CODESYS", "OpenPLC Raspberry Pi PLC", "OpenPLC"),
]

TAGS = [
    # (tag, address, Modbus (OpenPLC v3 default), written by, meaning)
    ("StopOK", "%IX0.0", "discrete input 0", "the stop circuit (simulated by PSM)", "1 while the normally closed Stop wire is whole"),
    ("Level", "%IW0", "input register 0", "the level sensor (simulated by PSM)", "tank level, 0-1000 = 0-100.0 %"),
    ("Pump", "%QX0.0", "coil 0", "the PLC", "pump running"),
    ("Valve", "%QX0.1", "coil 1", "the PLC", "drain valve open"),
    ("HighAlarm", "%QX0.2", "coil 2", "the PLC", "level above 95 % for 2 seconds"),
    ("StartCmd", "%QX0.3", "coil 3", "the HMI (Start button); the PLC clears it", "start request"),
    ("StopCmd", "%QX0.4", "coil 4", "the HMI (Stop button); the PLC clears it", "stop request"),
    ("ValveCmd", "%QX0.5", "coil 5", "the HMI (Drain switch)", "drain wanted"),
    ("SetpointRaw", "%QW0", "holding register 0", "the HMI", "fill to this level (the PLC keeps it between 100 and 900)"),
    ("Starts", "%QW1", "holding register 1", "the PLC", "how many times the pump has started"),
]

ST_TANK = """PROGRAM tank
  VAR
    StopOK AT %IX0.0 : BOOL;         (* normally closed stop circuit: TRUE = whole *)
    Level AT %IW0 : INT;             (* 0-1000 = 0-100.0 % *)
    Pump AT %QX0.0 : BOOL;
    Valve AT %QX0.1 : BOOL;
    HighAlarm AT %QX0.2 : BOOL;
    StartCmd AT %QX0.3 : BOOL;       (* written by the HMI *)
    StopCmd AT %QX0.4 : BOOL;        (* written by the HMI *)
    ValveCmd AT %QX0.5 : BOOL;       (* written by the HMI *)
    SetpointRaw AT %QW0 : INT;       (* written by the HMI *)
    Starts AT %QW1 : INT;
    SP : INT;
    HighLevel : BOOL;
    AlarmDelay : TON;
    StartEdge : R_TRIG;
    StartCount : CTU;
  END_VAR

  IF SetpointRaw = 0 THEN SetpointRaw := 800; END_IF;       (* a safe default *)
  SP := LIMIT(100, SetpointRaw, 900);                       (* clamp: the HMI can't push it outside 10-90 % *)
  HighLevel := Level >= SP;

  Pump := (StartCmd OR Pump) AND StopOK AND NOT StopCmd AND NOT HighLevel AND NOT Valve;
  Valve := ValveCmd AND NOT Pump;                           (* interlock: never fill and drain at once *)
  StartCmd := FALSE;                                        (* a button press is used once *)
  StopCmd := FALSE;

  AlarmDelay(IN := Level >= 950, PT := T#2s);
  HighAlarm := AlarmDelay.Q;

  StartEdge(CLK := Pump);
  StartCount(CU := StartEdge.Q, R := FALSE, PV := 32767);
  Starts := StartCount.CV;
END_PROGRAM"""

ST_TRAFFIC = """PROGRAM junction
  VAR
    RedA AT %QX0.0 : BOOL; AmberA AT %QX0.1 : BOOL; GreenA AT %QX0.2 : BOOL;
    RedB AT %QX0.3 : BOOL; AmberB AT %QX0.4 : BOOL; GreenB AT %QX0.5 : BOOL;
    Fault AT %QX0.6 : BOOL;
    Stage : INT := 1;
    StageTimer : TON;
    StageTime : TIME;
  END_VAR

  CASE Stage OF                         (* how long each stage lasts *)
    1, 4: StageTime := T#5s;                 (* a green *)
    2, 5: StageTime := T#3s;                 (* an amber *)
    3, 6: StageTime := T#2s;                 (* red and amber together *)
  END_CASE;
  StageTimer(IN := NOT Fault, PT := StageTime);
  IF StageTimer.Q THEN
    Stage := Stage + 1;
    IF Stage > 6 THEN Stage := 1; END_IF;
    StageTimer(IN := FALSE);            (* restart the timer for the next stage *)
  END_IF;

  GreenA := Stage = 1 AND NOT GreenB;   (* interlock: never both greens *)
  AmberA := Stage = 2 OR Stage = 6;
  RedA := Stage >= 3;
  GreenB := Stage = 4 AND NOT GreenA;
  AmberB := Stage = 5 OR Stage = 3;
  RedB := Stage <= 3 OR Stage = 6;

  IF GreenA AND GreenB THEN Fault := TRUE; END_IF;   (* conflict monitor: latch a fault *)
  IF Fault THEN
    RedA := FALSE; AmberA := FALSE; GreenA := FALSE;
    RedB := FALSE; AmberB := FALSE; GreenB := FALSE;  (* lights go dark: drivers treat the junction as unmarked *)
  END_IF;
END_PROGRAM"""

PSM = """import psm
import time

level = 300            # made-up starting level: 0-1000 = 0-100.0 %
STOP_WIRE_OK = 1       # change to 0, save and restart the PLC to 'break' the stop wire

def hardware_init():
    psm.start()

def update_inputs():
    psm.set_var("IX0.0", STOP_WIRE_OK)    # the normally closed stop circuit
    psm.set_var("IW0", level)             # the level sensor

def update_outputs():
    global level
    pump = psm.get_var("QX0.0")
    valve = psm.get_var("QX0.1")
    level = level + (6 if pump else 0) - (4 if valve else 0) - 1   # fills, drains, and a small leak
    level = max(0, min(1000, level))

if __name__ == "__main__":
    hardware_init()
    while not psm.should_quit():
        update_inputs()
        update_outputs()
        time.sleep(0.1)
    psm.stop()"""

WATCH = """import csv
import subprocess
from datetime import datetime

HMI = "192.168.56.31"                   # the only machine allowed to write to the PLC
WRITES = "modbus.func_code == 5 || modbus.func_code == 6 || modbus.func_code == 15 || modbus.func_code == 16"
cmd = ["tshark", "-i", "eth0", "-l", "-Y", WRITES, "-T", "fields", "-e", "ip.src", "-e", "modbus.func_code"]

with open("modbus_writes.csv", "a", newline="", encoding="utf-8") as f:
    log = csv.writer(f)
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as p:   # a list of arguments, no shell
        for line in p.stdout:
            src, func = (line.strip().split("\\t") + [""])[:2]
            when = datetime.now().isoformat(timespec="seconds")
            log.writerow([when, src, func]); f.flush()
            if src != HMI:
                print(f"ALERT {when}: write (function {func}) from {src}, not the HMI")"""

STEPS = [
    # ------------------------------------------------------------------ A. understand
    {"id": "sc-what", "part": "A. Understand", "title": "What SCADA, PLC, HMI and RTU mean",
     "goal": "Know the parts of a control system and why they are defended differently from office computers.",
     "body": [
         ["p", "Factories, water works, power grids and building heating are run by small rugged computers. They switch motors, valves and lights in real time, and people watch and steer them from screens. This tutorial builds a tiny one in your own lab, a junction of traffic lights and then a water tank, so you can see how it works and how to defend it."],
         ["table", ["Part", "What it is", "In this lab"], [
             ["PLC", "Programmable logic controller: reads sensors and buttons, runs a program many times a second, switches outputs", "OpenPLC on a VM"],
             ["HMI", "Human-machine interface: the operator's screen with gauges and buttons", "a Node-RED dashboard"],
             ["SCADA", "Supervisory control and data acquisition: the whole system of screens, alarms, history and links to many PLCs", "the three VMs together"],
             ["RTU", "Remote terminal unit: a PLC-like box at a far site (a pumping station), often on radio or mobile links", "not used"],
             ["Sensor and actuator", "Sensors measure (level, pressure); actuators act (pumps, valves, motors)", "simulated in Python"]]],
         ["tip", "In OT (operational technology) the order of importance is safety, then availability, then confidentiality: a plant that stops can hurt people. Office IT usually puts confidentiality first."],
         ["q", "Why can't you just restart a PLC to install a security update the way you restart a laptop?"],
     ]},
    {"id": "sc-plcs", "part": "A. Understand", "title": "PLC types and makers",
     "goal": "Recognise the main kinds of PLC and who makes them.",
     "body": [
         ["table", ["Kind", "Looks like", "Used for"], [
             ["Compact (micro) PLC", "one small box with a few inputs and outputs", "single machines, pumps, gates"],
             ["Modular PLC", "a rail of plug-in cards: power, processor, input and output modules", "production lines, plants"],
             ["Safety PLC", "a PLC with two processors checking each other, certified (SIL)", "emergency stops, burners, guards"],
             ["Soft PLC", "PLC software on an industrial PC or a Raspberry Pi", "flexible systems, learning (OpenPLC)"],
             ["PLC with built-in HMI", "a PLC with a touch screen on the front", "small machines; often reachable over the network"],
             ["DCS", "distributed control system: many controllers run as one", "refineries, power stations"]]],
         ["table", ["Maker", "PLC families", "Programming software"], [[m[0], m[1], m[2]] for m in MAKERS]],
         ["links", "Photos and reading (free sources; opens in your browser)", [[f"{m[0]}: photos ↗", photos(m[3])] for m in MAKERS] + [[f"{m[0]}: read more ↗", wiki(m[4])] for m in MAKERS]],
         ["tip", "Most makers' PLCs speak the same languages (IEC 61131-3: ladder, structured text, function blocks) and the same protocols (Modbus, and their own). What you learn on OpenPLC carries over."],
         ["q", "Which kind of PLC would you expect to find guarding a machine's safety door, and why two processors?"],
     ]},
    {"id": "sc-purdue", "part": "A. Understand", "title": "The Purdue model and zones",
     "goal": "Place each part of a control system in a level, and see where the walls between them should be.",
     "body": [
         ["table", ["Level", "What lives there", "Example"], [
             ["5 and 4: enterprise", "office IT, email, the internet", "laptops, ERP"],
             ["3.5: industrial DMZ", "the only meeting point between office and plant", "a jump server, a historian copy"],
             ["3: operations", "SCADA servers, historians, engineering PCs", "the monitor VM"],
             ["2: supervisory", "HMIs, local control", "the Node-RED HMI"],
             ["1: control", "PLCs, RTUs, safety controllers", "OpenPLC"],
             ["0: process", "sensors, motors, valves", "the simulated tank"]]],
         ["p", "Zones are groups of things that trust each other; conduits are the only allowed paths between zones. A flat network, where an office laptop can reach a PLC, is how many real attacks reached the plant."],
         ["tip", "Draw your lab with the Index's network diagram guide (Index › N › Diagrams), one box per level."],
         ["q", "Which level should be able to reach port 502 on the PLC, and which never should?"],
     ]},
    {"id": "sc-proto", "part": "A. Understand", "title": "Protocols in plain words",
     "goal": "Know what each industrial protocol is and how much security it has built in.",
     "body": [
         ["table", ["Protocol", "Port", "Security built in"], [
             ["Modbus TCP", "502", "none: anyone who can reach it can read and write"],
             ["Modbus RTU", "RS-485 wires", "none"],
             ["DNP3", "20000", "optional Secure Authentication, often not turned on"],
             ["OPC UA", "4840", "can sign and encrypt, and check users: turn it on"],
             ["EtherNet/IP (CIP)", "44818", "CIP Security exists; older devices lack it"],
             ["S7comm (Siemens)", "102", "newer firmware adds protection; older has little"]]],
         ["table", ["Modbus function code", "Means"], [["1", "read coils (outputs)"], ["2", "read discrete inputs"], ["3", "read holding registers"], ["4", "read input registers"], ["5", "write one coil"], ["6", "write one register"], ["15", "write many coils"], ["16", "write many registers"]]],
         ["warn", "Because Modbus trusts everyone, the defence is the network: only the HMI may reach the PLC (step 19)."],
         ["q", "Which function codes change the plant, and which only look?"],
     ]},
    # ------------------------------------------------------------------ B. how a PLC works
    {"id": "sc-circuit", "part": "B. How a PLC works", "title": "Main circuit and control circuit",
     "goal": "See how mains power, the 24 V control circuit, the PLC and a contactor work together to run a motor.",
     "body": [
         ["warn", "This drawing explains how a real panel works. Real panels use 230 V and 400 V, which can kill: building or changing them is for qualified electricians only. Your lab is simulated and uses no mains wiring."],
         ["circuit"],
         ["table", ["Part", "Circuit", "What it does"], [
             ["Breaker (MCB) and fuse", "main", "cuts the supply if too much current flows"],
             ["24 V DC power supply", "control", "turns mains into safe 24 V for buttons, sensors and the PLC"],
             ["Emergency stop", "control", "wired normally closed: pressing it, or a broken wire, opens the circuit and stops everything"],
             ["PLC inputs", "control", "read 24 V from buttons and sensors as 1, nothing as 0"],
             ["PLC output", "control", "switches 24 V to a contactor's coil"],
             ["Contactor", "both", "a heavy-duty relay: its small 24 V coil pulls in big contacts that switch the motor's mains supply"],
             ["Overload relay", "main", "trips if the motor draws too much current for too long, and tells the PLC"],
             ["Motor", "main", "the pump, fan or conveyor"]]],
         ["tip", "The PLC never switches the motor's power itself: it only drives a small coil. That keeps dangerous voltages out of the control cabinet's logic side."],
         ["q", "Why is the emergency stop wired into the control circuit as normally closed, and not just read by the PLC from a screen button?"],
     ]},
    {"id": "sc-ladder", "part": "B. How a PLC works", "title": "Ladder logic: rails, rungs, contacts and coils",
     "goal": "Read a ladder rung left to right as electricity flowing through switches to a lamp.",
     "body": [
         ["p", "Ladder logic looks like the relay wiring it replaced: two upright rails (power on the left), and rungs across them. If there is a path of closed contacts from left to right, the coil on the right switches on. The PLC reads every rung, top to bottom, many times a second (one 'scan')."],
         ["table", ["Symbol", "Name", "Passes power when"], [["–[ ]–", "normally open contact", "its tag is 1"], ["–[/]–", "normally closed contact", "its tag is 0"], ["–( )–", "coil", "sets its tag to 1 while power reaches it"], ["–(R)–", "reset coil", "sets its tag to 0"], ["[ TON ]", "on-delay timer", "its input has been on for the set time"], ["[ CTU ]", "up counter", "counts rising edges"]]],
         ["ladder", "Two rungs", [
             {"and": [["no", "Button"]], "out": ["coil", "Lamp"], "note": "Lamp on while Button is pressed"},
             {"and": [["nc", "Door"]], "out": ["coil", "Warning"], "note": "Warning on while the door switch is not closed"}]],
         ["code", "The same in structured text (IEC 61131-3)", [["Lamp := Button;", "a rung is an assignment: the coil gets the result"], ["Warning := NOT Door;", "a normally closed contact is NOT"]]],
         ["q", "In the first rung, what happens to Lamp the moment Button is released?"],
     ]},
    {"id": "sc-traffic", "part": "B. How a PLC works", "title": "Traffic lights: timers and a sequence",
     "goal": "Run a two-way junction through the UK light sequence with timers, and see an interlock stop both roads going green.",
     "body": [
         ["p", "A crossroads with two roads, A and B. The PLC steps through six stages; a timer decides when to move on. UK order: red, red and amber, green, amber, red."],
         ["table", ["Stage", "Road A", "Road B", "Lasts"], [["1", "green", "red", "5 s"], ["2", "amber", "red", "3 s"], ["3", "red", "red and amber", "2 s"], ["4", "red", "green", "5 s"], ["5", "red", "amber", "3 s"], ["6", "red and amber", "red", "2 s"]]],
         ["demo", "traffic"],
         ["ladder", "The green lamps, with the interlock", [
             {"and": [["cmp", "Stage = 1"], ["nc", "GreenB"], ["nc", "Fault"]], "out": ["coil", "GreenA"], "note": "road A green only in stage 1, and never while B is green"},
             {"and": [["cmp", "Stage = 4"], ["nc", "GreenA"], ["nc", "Fault"]], "out": ["coil", "GreenB"]},
             {"and": [["no", "GreenA"], ["no", "GreenB"]], "out": ["coil", "Fault"], "note": "conflict monitor: both green is impossible unless something is wrong"}]],
         ["code", "File: junction.st (structured text)", [[ln, ""] for ln in ST_TRAFFIC.splitlines()]],
         ["tip", "Try 'Force road B green' in the demo. It stands for someone writing to the PLC over the network. The interlock refuses it; real junctions also have a separate hardware conflict monitor that switches the lights off if both greens are ever powered."],
         ["q", "Why put the interlock in the PLC (and in hardware) rather than only on the operator's screen?"],
     ]},
    # ------------------------------------------------------------------ C. build the lab
    {"id": "sc-net", "part": "C. Build the lab", "title": "Make the network",
     "goal": "Three throwaway VMs on a host-only network that can't reach the internet or your home network.",
     "body": [
         ["table", ["VM", "Address", "Runs"], [["plc-sim", "192.168.56.30", "OpenPLC Runtime v3 (Ubuntu Server)"], ["hmi", "192.168.56.31", "Node-RED with the dashboard"], ["monitor", "192.168.56.32", "Wireshark and tshark (Ubuntu Desktop)"]]],
         ["p", "In VirtualBox or Proxmox, create a host-only network 192.168.56.0/24 and give each VM one network card on it. For installing software, add a second NAT card, then remove it before the exercises."],
         ["warn", "Never bridge these VMs to your home network, and never connect a real PLC or plant equipment. Take a snapshot of each VM before every session."],
         ["tip", "The VMs, containers and cloud page shows how to make host-only networks in VirtualBox and Proxmox."],
         ["q", "Why remove the NAT card before the exercises?"],
     ]},
    {"id": "sc-openplc", "part": "C. Build the lab", "title": "Install the soft PLC",
     "goal": "Install OpenPLC Runtime v3 on plc-sim and lock its web page before anything else.",
     "body": [
         ["code", SH, [
             ["sudo apt update && sudo apt install -y git", "Get git, to download OpenPLC."],
             ["git clone https://github.com/thiagoralves/OpenPLC_v3.git", "Download OpenPLC Runtime v3."],
             ["cd OpenPLC_v3", ""],
             ["./install.sh linux", "Build and install it (takes a while)."],
             ["./start_openplc.sh", "Start it, if it isn't already running."],
         ]],
         ["p", "On your laptop, open http://192.168.56.30:8080 in the browser. Sign in with the default name and password (both openplc), then go straight to Users and change both."],
         ["warn", "Several real attacks on water works began with a PLC still using its factory password and reachable from the internet. Changing it is the first job, every time."],
         ["tip", "OpenPLC version 4 has a desktop editor and a runtime without this web page. This tutorial uses version 3 because its web page and Python simulator hook make a self-contained lab. Install the free OpenPLC Editor on your laptop to write programs."],
         ["q", "Who else on your lab network could reach port 8080, and should they?"],
     ]},
    {"id": "sc-tags", "part": "C. Build the lab", "title": "The tank's tag list",
     "goal": "Agree the names and addresses the PLC, the simulator and the HMI all use.",
     "body": [
         ["table", ["Tag", "PLC address", "Modbus (OpenPLC v3)", "Written by", "Means"], [list(t) for t in TAGS]],
         ["tip", "These Modbus numbers are OpenPLC v3's defaults (%QX0.0 is coil 0; %QW0 is holding register 0; %IW0 is input register 0). Other PLCs, and OpenPLC v4, can lay them out differently: always check the mapping table."],
         ["q", "Which tags can the HMI change, and which can only the PLC change? Why does that matter?"],
     ]},
    {"id": "sc-psm", "part": "C. Build the lab", "title": "Simulate the tank",
     "goal": "Make a pretend tank in Python so the PLC has a level to read and a pump to drive.",
     "body": [
         ["p", "In the OpenPLC web page, go to Hardware and choose 'Python on Linux (PSM)'. Replace the example code with this, then Save changes. PSM feeds the PLC's inputs and reads its outputs, here pretending to be the level sensor, the stop circuit and the tank itself."],
         ["code", "File: PSM code (OpenPLC Hardware page)", [[ln, ""] for ln in PSM.splitlines()]],
         ["tip", "PSM takes only whole numbers and true or false, so the level is in tenths of a per cent: 1000 means full."],
         ["q", "What happens to the level when neither the pump nor the valve is on?"],
     ]},
    # ------------------------------------------------------------------ D. ladder logic for the tank
    {"id": "sc-sealin", "part": "D. Ladder logic for the tank", "title": "Start and stop with a seal-in",
     "goal": "Keep the pump running after the Start button is released, and stop it safely.",
     "body": [
         ["ladder", "The pump rung", [
             {"or": [[["no", "StartCmd"]], [["no", "Pump"]]], "and": [["no", "StopOK"], ["nc", "StopCmd"], ["nc", "HighLevel"], ["nc", "Valve"]], "out": ["coil", "Pump"],
              "note": "Pump stays on through its own contact (the seal-in) until something in the chain opens"}]],
         ["code", "The same in structured text", [["Pump := (StartCmd OR Pump) AND StopOK AND NOT StopCmd AND NOT HighLevel AND NOT Valve;", "OR is a parallel branch; AND is contacts in a row"]]],
         ["warn", "StopOK is a normally closed circuit, read here as a normally open contact: it passes power only while the stop wire is whole. A broken wire therefore stops the pump. That's fail-safe."],
         ["q", "If the stop button were wired normally open instead, what would a cut wire do?"],
     ]},
    {"id": "sc-compare", "part": "D. Ladder logic for the tank", "title": "Compare, clamp and alarm",
     "goal": "Stop filling at the set point, keep the set point safe, and raise an alarm only when it's real.",
     "body": [
         ["ladder", "Set point and alarms", [
             {"and": [["fb", "LIMIT", "MN 100, IN SetpointRaw, MX 900"]], "out": ["move", "→ SP"], "note": "clamp: whatever the HMI sends, SP stays between 10 % and 90 %"},
             {"and": [["cmp", "Level ≥ SP"]], "out": ["coil", "HighLevel"]},
             {"and": [["cmp", "Level ≥ 950"], ["fb", "TON", "PT T#2s"]], "out": ["coil", "HighAlarm"], "note": "only after 2 seconds above 95 %, so a splash doesn't sound the alarm"}]],
         ["code", "The same in structured text", [["SP := LIMIT(100, SetpointRaw, 900);", ""], ["HighLevel := Level >= SP;", ""], ["AlarmDelay(IN := Level >= 950, PT := T#2s);", "a timer block"], ["HighAlarm := AlarmDelay.Q;", ""]]],
         ["tip", "The clamp is a security control: even if someone writes 1000 to the set point over Modbus, the PLC won't overfill."],
         ["q", "Where else could you put a clamp like this, and why is the PLC the best place?"],
     ]},
    {"id": "sc-interlock", "part": "D. Ladder logic for the tank", "title": "Interlocks, counters and one-shot buttons",
     "goal": "Never fill and drain at once, count pump starts, and use each button press once.",
     "body": [
         ["ladder", "Valve, buttons and counter", [
             {"and": [["no", "ValveCmd"], ["nc", "Pump"]], "out": ["coil", "Valve"], "note": "interlock: the drain stays shut while the pump runs"},
             {"and": [["no", "StartCmd"]], "out": ["reset", "StartCmd"], "note": "the PLC clears the HMI's button after reading it"},
             {"and": [["no", "Pump"], ["fb", "R_TRIG", "rising edge"], ["fb", "CTU", "PV 32767"]], "out": ["move", "CV → Starts"], "note": "count each start, not each scan"}]],
         ["tip", "A pump starting many times an hour is a warning sign: wear, a faulty sensor, or someone toggling it remotely."],
         ["q", "Why does the counter need R_TRIG in front of it?"],
     ]},
    {"id": "sc-program", "part": "D. Ladder logic for the tank", "title": "The whole program, and try it live",
     "goal": "Load the complete tank program into OpenPLC, and try the same logic in the live demo first.",
     "body": [
         ["demo", "tank"],
         ["code", "File: tank.st (structured text)", [[ln, ""] for ln in ST_TANK.splitlines()]],
         ["p", "In the OpenPLC Editor, make a new project with a Structured Text program, paste this in (or draw the rungs from steps 12-14 in Ladder), set the task cycle to 100 ms, and Generate the program. Upload the .st file on the OpenPLC web page under Programs, then Start PLC."],
         ["tip", "Keep the program file: you'll hash it in step 20 to notice changes."],
         ["q", "In the demo, tick 'Break the Stop wire' while the pump runs. Which rung stops it, and why?"],
     ]},
    # ------------------------------------------------------------------ E. connect and watch
    {"id": "sc-hmi", "part": "E. Connect and watch", "title": "The HMI",
     "goal": "Build an operator screen in Node-RED that reads and writes the PLC's tags.",
     "body": [
         ["code", SH, [
             ["bash <(curl -sL https://github.com/node-red/linux-installers/releases/latest/download/install-update-nodered-deb)", "Node-RED's own installer for Debian and Ubuntu (as on the Hardware lab's Node-RED page)."],
             ["cd ~/.node-red && npm install node-red-contrib-modbus @flowfuse/node-red-dashboard", "the Modbus nodes and the dashboard"],
             ["sudo systemctl enable --now nodered", "start it now and at every boot"],
         ]],
         ["table", ["Dashboard part", "Node", "Tag (OpenPLC v3 address)"], [["Level gauge", "Modbus Read, input registers, address 0, every 1 s", "Level"], ["Pump and valve lamps", "Modbus Read, coils 0-2", "Pump, Valve, HighAlarm"], ["Start and Stop buttons", "Modbus Write, coil 3 or 4, value true", "StartCmd, StopCmd"], ["Drain switch", "Modbus Write, coil 5", "ValveCmd"], ["Set point slider (10-90 %)", "Modbus Write, holding register 0", "SetpointRaw"]]],
         ["warn", "Node-RED's editor has no password at first. Set adminAuth in ~/.node-red/settings.js before anything else (the Hardware lab's Node-RED page shows how)."],
         ["q", "The HMI writes the set point. Which rung stops a mistyped 100 % from overfilling the tank?"],
     ]},
    {"id": "sc-wire", "part": "E. Connect and watch", "title": "See normal traffic",
     "goal": "Capture the HMI talking to the PLC and learn what normal looks like.",
     "body": [
         ["code", SH, [["sudo apt install -y wireshark tshark", "on the monitor VM (put its network card in promiscuous mode in the hypervisor)"], ["sudo tshark -i eth0 -Y modbus -c 20", "show 20 Modbus packets"]]],
         ["table", ["In the capture", "Normal looks like"], [["who talks to the PLC", "only 192.168.56.31"], ["how often", "a steady read every second"], ["function codes", "mostly 1 and 4 (reads); 5 and 6 only when an operator presses something"]]],
         ["tip", "Write down your baseline: sources, rate, function codes. Unusual means 'different from this'."],
         ["q", "What would a scan of the PLC from another machine look like in this capture?"],
     ]},
    {"id": "sc-watch", "part": "E. Connect and watch", "title": "Log every write and alert on strangers",
     "goal": "Record every Modbus write with its source, and alert when the writer isn't the HMI.",
     "body": [
         ["code", "File: watch_writes.py (on the monitor VM; run with sudo python3 watch_writes.py)", [[ln, ""] for ln in WATCH.splitlines()]],
         ["p", "Practise only in your own lab: from the monitor VM, use the Node-RED editor or a Modbus test tool to write coil 3 once, and watch the alert appear. That is the defender's view of an unwanted write."],
         ["warn", "Never send Modbus commands to equipment you don't own. On a real plant a single write can start a pump or open a valve."],
         ["q", "This only logs writes it can see. Where must the monitor sit on the network to see them?"],
     ]},
    # ------------------------------------------------------------------ F. defend and respond
    {"id": "sc-segment", "part": "F. Defend and respond", "title": "Segment the plant",
     "goal": "Allow only the HMI to reach the PLC, and log everything else.",
     "body": [
         ["table", ["Rule", "From", "To", "Port", "Action"], [["1", "hmi 192.168.56.31", "plc-sim", "502 (Modbus)", "allow"], ["2", "your engineering laptop", "plc-sim", "8080 (web page)", "allow, only when changing the program"], ["3", "any", "plc-sim", "any", "block and log"], ["4", "plant VLAN", "office and internet", "any", "block"]]],
         ["tip", "The Firewall lab (OPNsense or pfSense) shows how to make a plant VLAN and these rules."],
         ["q", "Why is rule 3 'block and log' rather than just 'block'?"],
     ]},
    {"id": "sc-harden", "part": "F. Defend and respond", "title": "Harden and protect the program",
     "goal": "Change defaults, switch off what isn't used, and notice any change to the PLC program.",
     "body": [
         ["code", SH, [["sha256sum tank.st > tank.st.sha256", "record the program's fingerprint"], ["sha256sum -c tank.st.sha256", "later: check it still matches (OK or FAILED)"]]],
         ["table", ["Do", "Why"], [["Change every default password (OpenPLC, Node-RED, the VMs)", "factory passwords are public"], ["Turn off unused protocols in OpenPLC Settings (DNP3, EtherNet/IP)", "fewer doors"], ["Keep programs under version control and hashed", "an unexplained change is an incident"], ["Keep a known-good copy offline", "to restore quickly"]]],
         ["q", "Stuxnet changed PLC programs while showing operators normal values. Which of these would have helped?"],
     ]},
    {"id": "sc-respond", "part": "F. Defend and respond", "title": "Respond, and learn from real incidents",
     "goal": "Practise a small incident, and see how real attacks would have been stopped.",
     "body": [
         ["table", ["Drill step", "Who"], [["1. The write alert fires", "monitor"], ["2. Switch the tank to manual and stop the pump", "operator"], ["3. Isolate the strange machine (firewall rule)", "security"], ["4. Save the capture and logs", "security"], ["5. Check the program hash; restore the known-good program if it changed", "engineer"], ["6. Write up what happened and what to change", "everyone"]]],
         ["tip", "Draw the drill with the Index's activity diagram guide, one swimlane each for operator, engineer and security."],
         ["table", ["Incident", "What made it possible", "Which step would have stopped it"], [
             ["Stuxnet (Iran, found 2010)", "infected USB sticks; PLC programs changed while screens showed normal values", "program hashing (20), removable media rules"],
             ["Ukraine power grid (2015, 2016)", "phishing into the office network, then remote control of SCADA", "segmentation (19), MFA on remote access"],
             ["Triton (2017)", "malware aimed at a safety controller", "safety systems kept separate, key switch in RUN"],
             ["US water utilities (2023)", "PLCs with built-in screens left on the internet with default passwords", "changing defaults (9), no internet exposure (19)"],
             ["FrostyGoop (Ukraine, 2024)", "Modbus TCP commands sent to heating controllers", "segmentation (19), write alerts (18)"]]],
         ["q", "Which single step from this tutorial would have helped in the most of these incidents?"],
     ]},
    # ------------------------------------------------------------------ reference
    {"id": "sc-ref", "part": "Quick reference", "title": "Symbols, ports and a hardening checklist",
     "goal": "The ladder symbols, ports and checks you'll use most.",
     "body": [
         ["table", ["Ladder", "Means"], [["–[ ]–", "normally open contact"], ["–[/]–", "normally closed contact"], ["–( )–", "coil"], ["–(S)– / –(R)–", "set / reset coil"], ["TON / TOF", "on-delay / off-delay timer"], ["CTU / CTD", "count up / down"], ["R_TRIG", "rising edge (one scan only)"]]],
         ["table", ["Port", "Protocol"], [["502", "Modbus TCP"], ["20000", "DNP3"], ["4840", "OPC UA"], ["44818", "EtherNet/IP"], ["102", "S7comm"], ["8080", "OpenPLC v3 web page"], ["1880", "Node-RED"]]],
         ["table", ["Checklist", "Done?"], [["Default passwords changed everywhere", ""], ["Nothing reachable from the internet", ""], ["Only the HMI can reach the PLC", ""], ["Unused protocols off", ""], ["Program hashed and backed up offline", ""], ["Writes logged and alerted", ""], ["Emergency stops wired normally closed", ""], ["Interlocks in the PLC, not only on the screen", ""]]],
     ]},
]


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    page = root / "deezai" / "web" / "tutorials.html"
    data = json.dumps(STEPS, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")   # no <script or <!-- can end the block early
    block = f'<!-- SCADA-TUTORIAL (made by tools/scada_tutorial.py: edit the steps there) -->\n<script type="application/json" id="scadaData">{data}</script>\n<!-- /SCADA-TUTORIAL -->'
    html = page.read_text(encoding="utf-8")
    new, n = re.subn(r"<!-- SCADA-TUTORIAL .*?<!-- /SCADA-TUTORIAL -->", lambda m: block, html, flags=re.S)
    if n != 1:
        raise SystemExit("SCADA-TUTORIAL markers not found in tutorials.html")
    page.write_text(new, encoding="utf-8")
    print(f"{len(STEPS)} steps written to {page.relative_to(root)}")


if __name__ == "__main__":
    main()
