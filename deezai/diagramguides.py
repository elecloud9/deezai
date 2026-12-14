# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Diagram guides for the Index (#90): how to draw the diagrams a security learner needs, each with an example.

Each guide says when to use the diagram, names its parts, shows a small example (drawn by the Index page from
"draw"), and gives the same example as Mermaid text. In draw.io (free and open source) choose Arrange > Insert >
Mermaid, paste the text and pick Diagram to get shapes you can keep editing. Examples use made-up names and
addresses only (my-laptop, 192.168.56.x, example.org).

"draw" is one of two kinds:
  {"type": "boxes", "rows": [[node, ...], ...], "edges": [[from, to, label, style], ...]}
      node = {"id", "title", "lines": [[...], ...] (sections under the title), "shape": box | diamond | round | db | note}
      style = "" (arrow), "dash" (dashed arrow), "line" (no arrowhead), "open" (dashed, hollow: an instance or a dependency)
  {"type": "sequence", "actors": [...], "msgs": [[from, to, text, reply?], ...]}
"""

DRAWIO = "https://app.diagrams.net/"
DRAWIO_HELP = "https://www.drawio.com/docs/manual/insert/insert-mermaid/"
HOW = ("In draw.io choose Arrange > Insert > Mermaid (or + > Mermaid), paste the text, choose Diagram and press Insert. "
       "You get draw.io shapes you can move, restyle and add to. Save it to your own computer (Device).")


def _n(i, title, *lines, shape="box"):
    return {"id": i, "title": title, "lines": [list(s) for s in lines], "shape": shape}


GUIDES = [
    {"term": "Class diagram (UML): classes, attributes and methods",
     "url": "/tutorials#bash",
     "what": "Plan a program before you write it: each class is a box with its name, its attributes (the data it holds) and its methods (what it can do). Lines show how classes relate.",
     "use": "Before writing C#, JavaScript or Python classes; to explain a program to someone else.",
     "parts": [["Top section", "The class name, such as Device."],
               ["Middle section", "Attributes: name and type, such as + Name : string."],
               ["Bottom section", "Methods: what it does, such as + Scan() : void."],
               ["+ and -", "+ is public (other classes may use it), - is private (only this class)."],
               ["Diamond line ◇—", "Aggregation: one thing holds many others (a device runs many AI programs)."],
               ["Arrow →", "Association: one class uses or creates another."],
               ["1 and *", "Multiplicity: exactly one, or any number."]],
     "draw": {"type": "boxes",
              "rows": [[_n("d", "Device", ["+ Name : string", "+ IpAddress : string", "- programs : List<AiProgram>"], ["+ Scan() : void", "+ Programs() : List<AiProgram>"])],
                       [_n("a", "AiProgram", ["+ Name : string", "+ State : string", "+ IsCloud : bool"], ["+ Freeze() : void", "+ Unfreeze() : void"]),
                        _n("f", "Finding", ["+ Level : string", "+ Text : string", "+ When : DateTime"], ["+ Acknowledge() : void"])]],
              "edges": [["d", "a", "runs  1 ◇— *", ""], ["a", "f", "raises  1 → *", ""]]},
     "mermaid": """classDiagram
    class Device {
        +string Name
        +string IpAddress
        -List~AiProgram~ programs
        +Scan() void
        +Programs() List~AiProgram~
    }
    class AiProgram {
        +string Name
        +string State
        +bool IsCloud
        +Freeze() void
        +Unfreeze() void
    }
    class Finding {
        +string Level
        +string Text
        +DateTime When
        +Acknowledge() void
    }
    Device "1" o-- "*" AiProgram : runs
    AiProgram "1" --> "*" Finding : raises"""},

    {"term": "Object diagram (UML): objects made from a class",
     "url": "/tutorials#bash",
     "what": "One moment in a running program: real objects made from a class, with the values their attributes hold right now.",
     "use": "To check you understand the difference between a class (the plan) and an object (one thing built from it).",
     "parts": [["Box title", "objectName : ClassName, underlined in UML, such as myLaptop : Device."],
               ["Lines inside", "Attribute = value, such as Name = my-laptop. No methods: they belong to the class."],
               ["Dashed arrow", "'instance of': this object was made from that class."]],
     "draw": {"type": "boxes",
              "rows": [[_n("c", "Device (class)", ["Name : string", "IpAddress : string"])],
                       [_n("o1", "myLaptop : Device", ["Name = my-laptop", "IpAddress = 192.168.56.10"]),
                        _n("o2", "labPi : Device", ["Name = lab-pi", "IpAddress = 192.168.56.20"])]],
              "edges": [["o1", "c", "instance of", "open"], ["o2", "c", "instance of", "open"]]},
     "mermaid": """classDiagram
    class Device {
        +string Name
        +string IpAddress
    }
    class myLaptop["myLaptop : Device"] {
        Name = my-laptop
        IpAddress = 192.168.56.10
    }
    class labPi["labPi : Device"] {
        Name = lab-pi
        IpAddress = 192.168.56.20
    }
    myLaptop ..> Device : instance of
    labPi ..> Device : instance of"""},

    {"term": "Flowchart: steps and decisions",
     "url": "/ctf#people",
     "what": "The steps of a process, with a diamond wherever a yes or no question changes the path.",
     "use": "Incident and reporting procedures, scripts with if and else, how to decide what to do.",
     "parts": [["Rounded box", "Start or end."], ["Box", "A step: something you do."],
               ["Diamond", "A question with yes and no paths."], ["Arrow", "Which way to go next."]],
     "draw": {"type": "boxes",
              "rows": [[_n("s", "An email asks you to act", shape="round")],
                       [_n("q1", "Do you know the sender?", shape="diamond")],
                       [_n("q2", "Password, payment or download?", shape="diamond"), _n("r", "Report it as phishing")],
                       [_n("c", "Check with them another way"), _n("ok", "Read it; hover over links first", shape="round")]],
              "edges": [["s", "q1", "", ""], ["q1", "q2", "yes", ""], ["q1", "r", "no", ""], ["q2", "c", "yes", ""], ["q2", "ok", "no", ""], ["c", "r", "not them", "dash"]]},
     "mermaid": """flowchart TD
    A([An email asks you to act]) --> B{Do you know the sender?}
    B -- No --> R[Report it as phishing]
    B -- Yes --> C{Password, payment or download?}
    C -- Yes --> D[Check with them another way: phone or in person]
    C -- No --> E([Read it; hover over links first])
    D -- Not them --> R
    D -- It was them --> E"""},

    {"term": "Sequence diagram: who sends what, in order",
     "url": "/hosting",
     "what": "People and programs side by side, with time running down the page and an arrow for every message between them.",
     "use": "Sign-in and network conversations: seeing where a password or code travels, and where an attacker could sit.",
     "parts": [["Column", "A person or program (a participant)."], ["Solid arrow", "A message or request."],
               ["Dashed arrow", "A reply."], ["Down the page", "Time: the first message is at the top."]],
     "draw": {"type": "sequence", "actors": ["You", "Browser", "Website", "Authenticator app"],
              "msgs": [["You", "Browser", "username + password"], ["Browser", "Website", "sign-in (over TLS)"],
                       ["Website", "Browser", "ask for the code", True], ["You", "Authenticator app", "open it"],
                       ["Authenticator app", "You", "6-digit code", True], ["Browser", "Website", "the code"],
                       ["Website", "Browser", "signed in", True]]},
     "mermaid": """sequenceDiagram
    actor You
    participant Browser
    participant Site as Website
    participant App as Authenticator app
    You->>Browser: Type username and password
    Browser->>Site: Send sign-in (over TLS)
    Site-->>Browser: Ask for the 6-digit code
    You->>App: Open the app
    App-->>You: Show the code
    You->>Browser: Type the code
    Browser->>Site: Send the code
    Site-->>Browser: Signed in"""},

    {"term": "Network diagram: a home network split into VLANs",
     "url": "/hardware#fw",
     "what": "The devices on a network and how they connect, with separate networks (VLANs) kept apart by the firewall.",
     "use": "Planning a firewall lab, showing which devices can reach which, spotting a camera that can reach your laptop.",
     "parts": [["Cloud", "The internet."], ["Box", "A device or a network segment."],
               ["Line", "A connection."], ["Dashed line", "A connection the firewall blocks."]],
     "draw": {"type": "boxes",
              "rows": [[_n("i", "Internet", shape="round")],
                       [_n("r", "Router and firewall")],
                       [_n("t", "VLAN 10", ["laptops, phones"]), _n("o", "VLAN 20", ["cameras, plugs"]), _n("g", "VLAN 30", ["guests"]), _n("l", "VLAN 56", ["lab 192.168.56.0/24"])]],
              "edges": [["i", "r", "", "line"], ["r", "t", "", "line"], ["r", "o", "", "line"], ["r", "g", "", "line"], ["r", "l", "", "line"], ["o", "t", "blocked", "dash"]]},
     "mermaid": """flowchart TB
    Internet((Internet)) --- Router[Router and firewall]
    Router --- Trusted[VLAN 10: laptops and phones]
    Router --- IoT[VLAN 20: cameras and smart plugs]
    Router --- Guest[VLAN 30: guest Wi-Fi]
    Router --- Lab[VLAN 56: practice lab 192.168.56.0/24]
    IoT -. blocked .-> Trusted"""},

    {"term": "Entity-relationship diagram: tables and how they link",
     "url": "/tutorials#orgs",
     "what": "The tables of a database, the columns in each, and how rows in one table link to rows in another.",
     "use": "Designing users and groups (as in the Bash and Active Directory tutorial), a CSV file layout, or any database.",
     "parts": [["Box", "A table (an entity), with its columns."], ["PK", "Primary key: the column that names each row once."],
               ["FK", "Foreign key: a column that points at a row in another table."],
               ["Crow's foot", "'many': one user can be in many groups."]],
     "draw": {"type": "boxes",
              "rows": [[_n("dep", "DEPARTMENT", ["code PK", "name"])],
                       [_n("u", "USER", ["username PK", "full_name", "department FK"]), _n("g", "GROUP", ["name PK", "purpose"])],
                       [_n("m", "MEMBERSHIP", ["username FK", "group_name FK"])]],
              "edges": [["dep", "u", "employs  1 — *", ""], ["u", "m", "1 — *", ""], ["g", "m", "1 — *", ""]]},
     "mermaid": """erDiagram
    DEPARTMENT ||--|{ USER : employs
    USER ||--o{ MEMBERSHIP : has
    GROUP ||--o{ MEMBERSHIP : has
    DEPARTMENT {
        string code PK
        string name
    }
    USER {
        string username PK
        string full_name
        string department FK
    }
    GROUP {
        string name PK
        string purpose
    }
    MEMBERSHIP {
        string username FK
        string group_name FK
    }"""},

    {"term": "Data-flow diagram: threat modelling",
     "url": "/security",
     "what": "Where data goes in a system and where it crosses a trust boundary, so you can ask what could go wrong at each crossing.",
     "use": "Threat modelling a web app or an AI tool: each arrow over a boundary needs checking (STRIDE asks six questions).",
     "parts": [["Box", "A person or system outside your control."], ["Round box", "A process: your program."],
               ["Cylinder", "A data store: database, log or file."], ["Dashed frame", "A trust boundary."],
               ["Arrow", "Data moving, labelled with what it is."]],
     "draw": {"type": "boxes",
              "rows": [[_n("u", "User"), _n("a", "Attacker", shape="note")],
                       [_n("w", "Web app", ["(trust boundary: the server)"], shape="round")],
                       [_n("db", "Database", shape="db"), _n("lg", "Logs", shape="db")]],
              "edges": [["u", "w", "sign-in details", ""], ["a", "w", "tries injection", "dash"], ["w", "db", "query", ""], ["w", "lg", "events", ""]]},
     "mermaid": """flowchart LR
    U[User] -->|sign-in details| W
    A[Attacker] -.->|tries injection| W
    subgraph Server [Trust boundary: the server]
        W([Web app]) -->|query| D[(Database)]
        W -->|events| L[(Logs)]
    end"""},

    {"term": "Attack tree: ways in, and the defence for each",
     "url": "/hardware#iothack",
     "what": "An attacker's goal at the top, the ways to reach it below, and the defence that stops each way.",
     "use": "Deciding which defences matter most for something you own, such as your home Wi-Fi.",
     "parts": [["Top box", "The attacker's goal."], ["Branches", "Different ways to reach it (any one is enough)."],
               ["Leaves", "Your defence for each way."]],
     "draw": {"type": "boxes",
              "rows": [[_n("g", "Goal: get onto the home Wi-Fi")],
                       [_n("p", "Guess the password"), _n("w", "Use the WPS PIN"), _n("s", "Trick someone")],
                       [_n("pd", "Long WPA3 passphrase", shape="round"), _n("wd", "Turn WPS off", shape="round"), _n("sd", "Guest network", shape="round")]],
              "edges": [["g", "p", "", ""], ["g", "w", "", ""], ["g", "s", "", ""], ["p", "pd", "defence", "dash"], ["w", "wd", "defence", "dash"], ["s", "sd", "defence", "dash"]]},
     "mermaid": """flowchart TD
    G[Goal: get onto the home Wi-Fi] --> P[Guess the Wi-Fi password]
    G --> W[Use the WPS PIN]
    G --> S[Trick someone into sharing it]
    P -.-> P1([Defence: long WPA3 passphrase])
    W -.-> W1([Defence: turn WPS off])
    S -.-> S1([Defence: guest network with its own password])"""},

    {"term": "State diagram: the states something moves through",
     "url": "/#agents",
     "what": "Every state a thing can be in and the event that moves it from one to the next. This one is an AI agent as DeezAI sees it.",
     "use": "Programs that wait, wake and change mode; game and device logic; checking you have handled every case.",
     "parts": [["Black dot", "Where it starts."], ["Rounded box", "A state."], ["Arrow with a label", "The event that changes the state."]],
     "draw": {"type": "boxes",
              "rows": [[_n("i", "Installed", shape="round")],
                       [_n("a", "Active", shape="round")],
                       [_n("sl", "Sleeping", shape="round"), _n("st", "Stasis", shape="round"), _n("fr", "Frozen", shape="round")]],
              "edges": [["i", "a", "you start it", ""], ["a", "sl", "no work", ""], ["a", "st", "waiting", ""], ["a", "fr", "you press Freeze", ""]]},
     "mermaid": """stateDiagram-v2
    [*] --> Installed
    Installed --> Active : you start it
    Active --> Sleeping : no work for a while
    Sleeping --> Active : wakes on its own
    Active --> Stasis : waiting for a task
    Stasis --> Active : task arrives
    Active --> Frozen : you press Freeze
    Frozen --> Active : you press Unfreeze"""},
    {"term": "Use case diagram (UML): who uses the system for what",
     "url": "/tutorials#orgs",
     "what": "The people (actors) outside a system and the goals they use it for, inside the system's boundary. The first diagram in most design analysis.",
     "use": "Starting a design: agreeing what the system must do and for whom, before any classes or screens.",
     "parts": [["Stick figure", "An actor: a person or another system."], ["Oval", "A use case: one goal, named verb first (Reset a password)."],
               ["Frame", "The system boundary."], ["Line", "This actor takes part in this use case."],
               ["<<include>>", "A use case that always runs inside another (Check identity inside Reset a password)."]],
     "draw": {"type": "boxes",
              "rows": [[_n("u", "Actor: Staff member", shape="note"), _n("sd", "Actor: Service desk", shape="note")],
                       [_n("r", "Reset my password", shape="round"), _n("v", "View my groups", shape="round"), _n("a", "Unlock an account", shape="round")],
                       [_n("c", "Check identity", ["<<include>>"], shape="round")]],
              "edges": [["u", "r", "", "line"], ["u", "v", "", "line"], ["sd", "a", "", "line"], ["sd", "r", "", "line"], ["r", "c", "include", "open"], ["a", "c", "include", "open"]]},
     "mermaid": """flowchart LR
    Staff([Actor: Staff member])
    Desk([Actor: Service desk])
    subgraph System [Account system]
        R((Reset my password))
        V((View my groups))
        U((Unlock an account))
        C((Check identity))
    end
    Staff --- R
    Staff --- V
    Desk --- U
    Desk --- R
    R -. include .-> C
    U -. include .-> C"""},

    {"term": "Activity diagram (UML): a process with swimlanes",
     "url": "/ctf#soc",
     "what": "The actions in a process, in order, with decisions and with a lane for each person or team so you can see who does what.",
     "use": "Business processes and procedures, such as how a security alert is handled from first sight to closing.",
     "parts": [["Black dot", "Start; a ringed dot is the end."], ["Rounded box", "An action."], ["Diamond", "A decision."],
               ["Lanes", "One column per person, team or system."], ["Bar", "Fork and join: actions that happen at the same time."]],
     "draw": {"type": "boxes",
              "rows": [[_n("s", "SIEM: alert raised", shape="round")],
                       [_n("t1", "Tier 1: triage", shape="round")],
                       [_n("d", "Real attack?", shape="diamond")],
                       [_n("c", "Tier 1: close as false alarm", shape="round"), _n("t2", "Tier 2: investigate and contain", shape="round")]],
              "edges": [["s", "t1", "", ""], ["t1", "d", "", ""], ["d", "c", "no", ""], ["d", "t2", "yes", ""]]},
     "mermaid": """flowchart TB
    subgraph SIEM
        A([Alert raised])
    end
    subgraph Tier1 [Tier 1 analyst]
        B([Triage the alert]) --> D{Real attack?}
        D -- No --> E([Close as a false alarm])
    end
    subgraph Tier2 [Tier 2 analyst]
        F([Investigate and contain]) --> G([Write the report])
    end
    A --> B
    D -- Yes --> F"""},

    {"term": "Component diagram (UML): the parts of a system",
     "url": "/trust",
     "what": "The big building blocks of a system and the interfaces they use to talk to each other.",
     "use": "Design analysis of a whole application: what depends on what, and what would break if one part changed.",
     "parts": [["Box with a tab", "A component: a replaceable part, such as a web server or a module."],
               ["Lollipop", "An interface a component offers."], ["Dashed arrow", "Depends on: uses that interface."]],
     "draw": {"type": "boxes",
              "rows": [[_n("b", "Browser pages", ["deezai/web"])],
                       [_n("ui", "Local web server", ["ui.py: /api"])],
                       [_n("core", "Findings and verdict", ["core.py"]), _n("help", "Helper's AI", ["brains.py"]), _n("ix", "Index", ["infoindex.py"])]],
              "edges": [["b", "ui", "/api calls with the token", "dash"], ["ui", "core", "", "dash"], ["ui", "help", "", "dash"], ["ui", "ix", "", "dash"]]},
     "mermaid": """flowchart TB
    B[Browser pages: deezai/web] -. /api with the token .-> UI[Local web server: ui.py]
    UI -.-> Core[Findings and verdict: core.py]
    UI -.-> Helper[Helper's AI: brains.py]
    UI -.-> Index[Index: infoindex.py]"""},

    {"term": "Deployment diagram (UML): what runs where",
     "url": "/cloud#proxmox",
     "what": "The machines (nodes) in a system and which software runs on each, with the network links between them.",
     "use": "Planning a lab or a cluster: which VM runs what, and which connections a firewall must allow.",
     "parts": [["3-D box", "A node: a physical or virtual machine."], ["Box inside", "Software deployed on that node."],
               ["Line", "A network link, labelled with the protocol."]],
     "draw": {"type": "boxes",
              "rows": [[_n("pc", "my-laptop", ["browser"])],
                       [_n("px", "Proxmox node pve1", ["192.168.56.11"])],
                       [_n("vm1", "VM: Kali", ["192.168.56.101"]), _n("vm2", "VM: Ubuntu target", ["192.168.56.102"]), _n("ct", "LXC: Wazuh", ["192.168.56.103"])]],
              "edges": [["pc", "px", "HTTPS 8006", "line"], ["px", "vm1", "", "line"], ["px", "vm2", "", "line"], ["px", "ct", "", "line"]]},
     "mermaid": """flowchart TB
    subgraph Laptop [Node: my-laptop]
        Br[Browser]
    end
    subgraph PVE [Node: Proxmox pve1 192.168.56.11]
        K[VM: Kali 192.168.56.101]
        T[VM: Ubuntu target 192.168.56.102]
        W[LXC: Wazuh 192.168.56.103]
    end
    Br -- HTTPS 8006 --- PVE"""},
]

# The group each guide belongs to, shown above it in the Index
GROUPS = {"Class": "Visual modelling (UML)", "Object": "Visual modelling (UML)", "Sequence": "Visual modelling (UML)",
          "State": "Visual modelling (UML)", "Use case": "Visual modelling (UML)", "Activity": "Visual modelling (UML)",
          "Component": "Visual modelling (UML)", "Deployment": "Visual modelling (UML)", "Flowchart": "Design analysis",
          "Entity-relationship": "Design analysis", "Network": "Security design analysis", "Data-flow": "Security design analysis",
          "Attack tree": "Security design analysis"}


def group(term):
    return next((g for k, g in GROUPS.items() if term.startswith(k)), "Design analysis")


def entries():
    """The guides as Index entries (kind "diagram")."""
    return [{"term": g["term"], "kind": "diagram", "url": g["url"], "what": g["what"], "guide": {
        "group": group(g["term"]), "use": g["use"], "parts": g["parts"], "draw": g["draw"], "mermaid": g["mermaid"], "how": HOW,
        "drawio": DRAWIO, "help": DRAWIO_HELP}} for g in GUIDES]
