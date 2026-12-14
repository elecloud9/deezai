# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The C# security tutorial on the Code editors page (/code, section #csharp), issue #73.

Edit the steps here, then run:  python tools/cs_tutorial.py
It writes the steps as JSON into deezai/web/tutorials.html, between the CS-TUTORIAL markers.

Windows + VS Code + .NET 10 (LTS). The project, LogonCheck, reads a made-up export of Windows sign-in events (4624 success,
4625 failure), spots repeated failures from one address and sign-ins at odd hours, and writes a report. Topic order follows
the owner's course (used as a topic map only); every line here is written fresh. DeezAI never runs this code.
"""
import json
import pathlib
import re

PS = "Type in the VS Code terminal (PowerShell)"


def C(code, notes=None):
    """Code rows: each line with its meaning. notes maps a piece of a line to the meaning shown beside the first line containing it."""
    notes = dict(notes or {})
    rows = []
    for line in code.strip("\n").splitlines():
        hit = next((k for k in notes if k in line), None)
        rows.append([line, notes.pop(hit) if hit else ""])
    assert not notes, f"notes not used: {list(notes)}"
    return rows


LOGONS = """when,user,address,event
2026-12-14T08:58:10,usera,192.168.56.10,4624
2026-12-14T09:01:00,userb,192.168.56.21,4624
2026-12-14T09:14:02,admin,192.168.56.99,4625
2026-12-14T09:14:04,admin,192.168.56.99,4625
2026-12-14T09:14:06,admin,192.168.56.99,4625
2026-12-14T09:14:08,admin,192.168.56.99,4625
2026-12-14T09:14:10,admin,192.168.56.99,4625
2026-12-14T09:14:12,admin,192.168.56.99,4625
2026-12-14T09:20:30,usera,192.168.56.10,4625
2026-12-14T09:20:41,usera,192.168.56.10,4624
this line is broken
2026-12-15T03:12:00,userb,192.168.56.21,4624"""

LOGON_EVENT = """// LogonEvent.cs - one sign-in attempt from the Windows Security log (made-up data)
public class LogonEvent
{
    public DateTime When { get; }
    public string User { get; }
    public string Address { get; }
    public int EventId { get; }

    public LogonEvent(DateTime when, string user, string address, int eventId)
    {
        When = when;
        User = user;
        Address = address;
        EventId = eventId;
    }

    public bool Succeeded => EventId == 4624;
    public bool IsOddHour() => When.Hour < 6 || When.Hour >= 22;

    public override string ToString() =>
        $"{When:yyyy-MM-dd HH:mm} {User} from {Address} {(Succeeded ? "OK" : "FAILED")}";
}"""

ACCOUNT = """// Account.cs - one account, keeping its own failure count private
public class Account
{
    public const int LockAfter = 5;
    private int failures;

    public string Name { get; }
    public int Failures => failures;
    public bool Locked => failures >= LockAfter;

    public Account(string name)
    {
        Name = name;
    }

    public void RecordFailure() => failures++;
    public void RecordSuccess() => failures = 0;
}"""

PASSWORD = """// PasswordHash.cs - store only a salted, slow hash; compare in fixed time
using System.Security.Cryptography;
using System.Text;

public static class PasswordHash
{
    private const int Iterations = 600_000;

    public static (byte[] Salt, byte[] Hash) Make(string password)
    {
        byte[] salt = RandomNumberGenerator.GetBytes(16);
        byte[] hash = Rfc2898DeriveBytes.Pbkdf2(Encoding.UTF8.GetBytes(password), salt, Iterations, HashAlgorithmName.SHA256, 32);
        return (salt, hash);
    }

    public static bool Check(string password, byte[] salt, byte[] hash)
    {
        byte[] again = Rfc2898DeriveBytes.Pbkdf2(Encoding.UTF8.GetBytes(password), salt, Iterations, HashAlgorithmName.SHA256, 32);
        return CryptographicOperations.FixedTimeEquals(again, hash);
    }
}"""

ALERTS = """// Alert.cs - a family of alerts: one base class, two kinds
public abstract class Alert
{
    public string Severity { get; }

    protected Alert(string severity)
    {
        Severity = severity;
    }

    public abstract string Describe();
    public override string ToString() => $"[{Severity}] {Describe()}";
}

public class RepeatedFailureAlert : Alert
{
    public string Address { get; }
    public int Count { get; }

    public RepeatedFailureAlert(string address, int count) : base("Needs a look")
    {
        Address = address;
        Count = count;
    }

    public override string Describe() => $"{Count} failed sign-ins from {Address}: someone may be guessing passwords.";
}

public class OddHourAlert : Alert
{
    public LogonEvent Event { get; }

    public OddHourAlert(LogonEvent e) : base("Worth knowing")
    {
        Event = e;
    }

    public override string Describe() => $"{Event.User} signed in at {Event.When:HH:mm} from {Event.Address}: an odd hour.";
}"""

READER = """// LogReader.cs - read the export safely: only from the project folder, skip bad lines
using System.Globalization;

public static class LogReader
{
    public static List<LogonEvent> Read(string name, out int badLines)
    {
        badLines = 0;
        var events = new List<LogonEvent>();
        string baseDir = Path.GetFullPath(Environment.CurrentDirectory);
        string path = Path.GetFullPath(Path.Combine(baseDir, name));
        if (!path.StartsWith(baseDir + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException($"{name} is outside the project folder");

        string[] lines;
        try
        {
            lines = File.ReadAllLines(path);
        }
        catch (FileNotFoundException)
        {
            Console.WriteLine($"No file called {name}: nothing to check.");
            return events;
        }
        catch (UnauthorizedAccessException)
        {
            Console.WriteLine($"Not allowed to read {name}.");
            return events;
        }

        foreach (string line in lines.Skip(1))
        {
            string[] p = line.Split(',');
            if (p.Length == 4
                && DateTime.TryParse(p[0], CultureInfo.InvariantCulture, DateTimeStyles.None, out DateTime when)
                && int.TryParse(p[3], out int id))
                events.Add(new LogonEvent(when, p[1].Trim(), p[2].Trim(), id));
            else
                badLines++;
        }
        return events;
    }
}"""

PROGRAM = """// Program.cs - LogonCheck: read sign-in events, find patterns, write a report
const int Threshold = 5;

List<LogonEvent> events = LogReader.Read("logons.csv", out int bad);
Console.WriteLine($"Read {events.Count} events ({bad} bad line{(bad == 1 ? "" : "s")} skipped).");

var failures = new Dictionary<string, int>();
var alerts = new List<Alert>();
foreach (LogonEvent e in events)
{
    if (!e.Succeeded)
        failures[e.Address] = failures.GetValueOrDefault(e.Address) + 1;
    else if (e.IsOddHour())
        alerts.Add(new OddHourAlert(e));
}
foreach (var (address, count) in failures)
    if (count >= Threshold)
        alerts.Add(new RepeatedFailureAlert(address, count));

var report = new List<string> { $"LogonCheck report, {DateTime.Now:yyyy-MM-dd HH:mm}" };
report.AddRange(alerts.Select(a => a.ToString()));
File.WriteAllLines("report.txt", report);
foreach (string line in report)
    Console.WriteLine(line);"""

PORT = """// Program.cs - read a port number and refuse anything that isn't one
Console.Write("Port number: ");
string text = Console.ReadLine() ?? "";
if (!int.TryParse(text.Trim(), out int port))
{
    Console.WriteLine("That is not a number.");
    return;
}
if (port < 0 || port > 65535)
    Console.WriteLine($"{port} is out of range.");
else
    Console.WriteLine($"Port {port} looks valid.");"""

KINDS = """// Program.cs - sort ports into kinds; three tries, then stop
static string Kind(int port) =>
    port < 1024 ? "well-known (system services)" :
    port < 49152 ? "registered (applications)" : "dynamic (short-lived)";

for (int attempt = 1; attempt <= 3; attempt++)
{
    Console.Write("Port: ");
    if (int.TryParse(Console.ReadLine(), out int port) && port is >= 0 and <= 65535)
    {
        Console.WriteLine($"{port} is {Kind(port)}");
        return;
    }
    Console.WriteLine("Try again.");
}
Console.WriteLine("Three wrong tries: stopping.");"""

TRY_EVENT = """// Program.cs (for now) - make two LogonEvent objects and ask them questions
var morning = new LogonEvent(new DateTime(2026, 12, 14, 9, 1, 0), "userb", "192.168.56.21", 4624);
var night = new LogonEvent(new DateTime(2026, 12, 15, 3, 12, 0), "userb", "192.168.56.21", 4624);
Console.WriteLine(morning);
Console.WriteLine($"Odd hour? {morning.IsOddHour()} / {night.IsOddHour()}");"""

TRY_ACCOUNT = """// Program.cs (for now) - an account that locks, and a password stored safely
var account = new Account("usera");
for (int i = 0; i < 6; i++)
    account.RecordFailure();
Console.WriteLine($"{account.Name}: {account.Failures} failures, locked: {account.Locked}");

var (salt, hash) = PasswordHash.Make("Example-passphrase-2026");
Console.WriteLine($"Right password: {PasswordHash.Check("Example-passphrase-2026", salt, hash)}");
Console.WriteLine($"Wrong password: {PasswordHash.Check("guess", salt, hash)}");"""

TRY_COLLECTIONS = """// Program.cs (for now) - count failures per address with a Dictionary
var events = new List<LogonEvent>
{
    new(new DateTime(2026, 12, 14, 9, 14, 2), "admin", "192.168.56.99", 4625),
    new(new DateTime(2026, 12, 14, 9, 14, 4), "admin", "192.168.56.99", 4625),
    new(new DateTime(2026, 12, 14, 9, 20, 30), "usera", "192.168.56.10", 4625),
};
var failures = new Dictionary<string, int>();
foreach (LogonEvent e in events)
    if (!e.Succeeded)
        failures[e.Address] = failures.GetValueOrDefault(e.Address) + 1;
foreach (var (address, count) in failures.OrderByDescending(kv => kv.Value))
    Console.WriteLine($"{address,-15} {count}");"""

DEBUG = """// Program.cs (for now) - why == is the wrong way to compare hashes
using System.Security.Cryptography;

byte[] a = { 1, 2, 3 };
byte[] b = { 1, 2, 3 };
Console.WriteLine(a == b);
Console.WriteLine(a.SequenceEqual(b));
Console.WriteLine(CryptographicOperations.FixedTimeEquals(a, b));"""

CLASS_DIAGRAM = """classDiagram
    class LogonEvent {
        +DateTime When
        +string User
        +string Address
        +int EventId
        +bool Succeeded
        +IsOddHour() bool
    }
    class Account {
        -int failures
        +string Name
        +bool Locked
        +RecordFailure() void
        +RecordSuccess() void
    }
    class Alert {
        <<abstract>>
        +string Severity
        +Describe() string
    }
    class RepeatedFailureAlert {
        +string Address
        +int Count
    }
    class OddHourAlert {
        +LogonEvent Event
    }
    Alert <|-- RepeatedFailureAlert
    Alert <|-- OddHourAlert
    OddHourAlert --> LogonEvent : about"""

STEPS = [
    # ------------------------------------------------------------------ A
    {"id": "cs-ready", "part": "A. Think in objects", "title": "Get ready",
     "goal": "Install .NET and VS Code, make the LogonCheck project and run it.",
     "body": [
         ["p", "C# is the language most Windows software and many security tools are written in. In this tutorial you build LogonCheck: it reads a made-up export of Windows sign-in events (event 4624 is a successful sign-in, 4625 a failed one), spots someone guessing passwords and sign-ins at odd hours, and writes a report."],
         ["code", PS, [
             ["winget install Microsoft.DotNet.SDK.10", ".NET 10, the current long-term support version (supported until November 2028)."],
             ["winget install --id Microsoft.VisualStudioCode -e", "VS Code, if you don't have it. Then add the C# Dev Kit extension from Microsoft."],
             ["dotnet new console -n LogonCheck", "Make a new console app in a folder called LogonCheck."],
             ["cd LogonCheck", "Open this folder in VS Code (File > Open Folder)."],
             ["dotnet run", "Build and run it."],
             ["git init", "Keep every version (Git), so you can always go back."],
         ]],
         ["out", "Hello, World!"],
         ["tip", "Packages come from nuget.org. Add only what you need, check who publishes it, and run  dotnet list package --vulnerable  now and then. LogonCheck needs no packages at all."],
         ["q", "Which file did dotnet new make that holds your program, and what does it print?"],
     ]},
    {"id": "cs-ooa", "part": "A. Think in objects", "title": "Object-oriented analysis",
     "goal": "Read a short description and find the classes LogonCheck needs.",
     "body": [
         ["p", "The office manager says: 'Every sign-in to our computers is recorded with the time, the account, the address it came from and whether it worked. If one address fails many times we want to know, because someone may be guessing passwords. We also want to know about sign-ins in the middle of the night. Accounts should lock after five failures. At the end of the day we want a short report.'"],
         ["p", "Underline the nouns: they are candidate classes. Then keep the ones that hold data and do something, and drop the rest."],
         ["table", ["Candidate", "Keep?", "Why"], [
             ["sign-in (event)", "yes: LogonEvent", "holds time, account, address, result"],
             ["account", "yes: Account", "counts its failures and locks"],
             ["alert ('we want to know')", "yes: Alert", "a finding with a severity and a description"],
             ["report", "maybe", "a list of alert lines is enough for now"],
             ["office, manager, computers", "no", "outside the program (actors), not things it stores"],
             ["address, time", "no", "properties of an event, not classes of their own"]]],
         ["q", "What responsibility does each kept class have, in one sentence each?"],
     ]},
    {"id": "cs-uml", "part": "A. Think in objects", "title": "Class diagrams",
     "goal": "Draw LogonCheck's design before writing it.",
     "body": [
         ["p", "A class diagram shows each class's attributes and methods and how classes relate. The arrow with a hollow triangle means 'is a kind of' (inheritance): RepeatedFailureAlert is a kind of Alert."],
         ["code", "File: LogonCheck class diagram (Mermaid: paste into draw.io with Arrange > Insert > Mermaid)", C(CLASS_DIAGRAM, {"classDiagram": "Mermaid's class diagram", "<<abstract>>": "abstract: you can't make an Alert itself, only its kinds", "-int failures": "- means private: only Account can see it", "Alert <|-- RepeatedFailureAlert": "inheritance", "OddHourAlert --> LogonEvent": "association: an odd-hour alert is about one event"})],
         ["tip", "The Index has a full guide: Index › C › Diagrams › Class diagram, with what each arrow means."],
         ["q", "Which relationship would you use if an Account kept a list of its LogonEvents?"],
     ]},
    # ------------------------------------------------------------------ B
    {"id": "cs-input", "part": "B. C# basics", "title": "Variables, types and input",
     "goal": "Read a port number and refuse anything that isn't one: never trust input.",
     "body": [
         ["code", "File: Program.cs (replace what's there)", C(PORT, {"Console.Write(": "print without a new line", "?? \"\"": "ReadLine can give null; ?? swaps in an empty string", "int.TryParse": "turn text into a number without crashing: false if it can't", "return;": "stop the program here", "port < 0 || port > 65535": "|| means or: ports only go from 0 to 65535", "$\"Port {port}": "$\"...{x}\" puts a value into text"})],
         ["code", PS, [["dotnet run", "Try 443, then 70000, then hello."]]],
         ["out", "Port number: 70000\n70000 is out of range."],
         ["table", ["Type", "Example", "Holds"], [["int", "443", "whole numbers"], ["double", "0.5", "numbers with a point"], ["bool", "true", "yes or no"], ["string", "\"usera\"", "text"], ["DateTime", "new DateTime(2026, 12, 14)", "a date and time"]]],
         ["q", "Why use int.TryParse instead of int.Parse for something a person types?"],
     ]},
    {"id": "cs-flow", "part": "B. C# basics", "title": "Choices and loops",
     "goal": "Sort ports into kinds, and give three tries before stopping.",
     "body": [
         ["code", "File: Program.cs", C(KINDS, {"static string Kind": "a small function; ? : is a short if/else", "for (int attempt = 1": "a for loop: start at 1, stop after 3", "port is >= 0 and <= 65535": "a pattern: between 0 and 65535", "return;": "a good answer: stop", "Three wrong tries": "limiting tries is how account lockout works"})],
         ["q", "Which kind is 3389 (Remote Desktop), and why might attackers look for it?"],
     ]},
    # ------------------------------------------------------------------ C
    {"id": "cs-class", "part": "C. Classes and objects", "title": "A LogonEvent class",
     "goal": "Write your first class and make objects from it.",
     "body": [
         ["code", "File: LogonEvent.cs (new file)", C(LOGON_EVENT, {"public class LogonEvent": "a class: the plan for an object", "public DateTime When { get; }": "a property you can read but not change after it's made", "public LogonEvent(DateTime when": "the constructor: runs when you write new LogonEvent(...)", "=> EventId == 4624": "a property worked out from others", "IsOddHour()": "a method: before 6:00 or from 22:00", "override string ToString": "how the object describes itself in text"})],
         ["code", "File: Program.cs (for now)", C(TRY_EVENT, {"new LogonEvent(": "make an object (an instance) from the class"})],
         ["out", "2026-12-14 09:01 userb from 192.168.56.21 OK\nOdd hour? False / True"],
         ["q", "Why make the properties read-only ({ get; } with no set)?"],
     ]},
    {"id": "cs-account", "part": "C. Classes and objects", "title": "Co-operating classes and safe passwords",
     "goal": "Keep an account's failure count private, and store passwords only as salted hashes.",
     "body": [
         ["code", "File: Account.cs (new file)", C(ACCOUNT, {"private int failures": "private: only Account's own methods can change it (encapsulation)", "public bool Locked": "other classes can ask, but can't set it"})],
         ["code", "File: PasswordHash.cs (new file)", C(PASSWORD, {"600_000": "PBKDF2 repeats the hash 600,000 times, so each guess is slow", "RandomNumberGenerator.GetBytes(16)": "a random salt: two equal passwords get different hashes", "Rfc2898DeriveBytes.Pbkdf2(": "the slow, salted hash; store salt and hash, never the password", "FixedTimeEquals": "compares without leaking where the bytes differ"})],
         ["code", "File: Program.cs (for now)", C(TRY_ACCOUNT, {"RecordFailure();": "six failed tries", "Example-passphrase-2026": "a made-up password, for the demo only"})],
         ["out", "usera: 6 failures, locked: True\nRight password: True\nWrong password: False"],
         ["warn", "Never print, log or save a real password. Store only the salt and the hash."],
         ["q", "Why is SHA-256 on its own not good enough for passwords?"],
     ]},
    # ------------------------------------------------------------------ D
    {"id": "cs-collections", "part": "D. Collections", "title": "Lists and dictionaries",
     "goal": "Keep many events in a List and count failures per address in a Dictionary.",
     "body": [
         ["code", "File: Program.cs (for now)", C(TRY_COLLECTIONS, {"new List<LogonEvent>": "a List keeps items in order and grows as you add", "new(new DateTime(": "new(...) with the type left out: C# knows it's a LogonEvent", "new Dictionary<string, int>": "a Dictionary looks up a value (count) by a key (address)", "GetValueOrDefault": "0 if the address isn't there yet", "OrderByDescending": "LINQ: biggest count first", "{address,-15}": "pad to 15 characters so columns line up"})],
         ["out", "192.168.56.99   2\n192.168.56.10   1"],
         ["q", "What is the difference between an array (LogonEvent[]) and a List<LogonEvent>?"],
     ]},
    # ------------------------------------------------------------------ E
    {"id": "cs-inherit", "part": "E. Inheritance", "title": "A family of alerts",
     "goal": "One abstract Alert, two kinds of alert, and one list that holds both.",
     "body": [
         ["code", "File: Alert.cs (new file)", C(ALERTS, {"public abstract class Alert": "abstract: a family name; you make its kinds, not Alert itself", "protected Alert(": "protected: only the kinds can call this", "public abstract string Describe();": "every kind must say how to describe itself", ": base(\"Needs a look\")": "inherit from Alert and pass up the severity", "public override string Describe() => $\"{Count}": "this kind's own description"})],
         ["p", "Because both kinds are Alerts, one List<Alert> can hold them, and calling Describe() on each runs the right version (polymorphism)."],
         ["q", "Add a third kind, NewAddressAlert, for a successful sign-in from an address never seen before. What does it need?"],
     ]},
    # ------------------------------------------------------------------ F
    {"id": "cs-files", "part": "F. Exceptions and files", "title": "Read the log safely",
     "goal": "Read the export without crashing, skip bad lines, and refuse paths outside the project.",
     "body": [
         ["p", "Make the made-up export in the LogonCheck folder: a file called logons.csv with these lines (one is broken on purpose)."],
         ["code", "File: logons.csv (made up)", [[ln, ""] for ln in LOGONS.splitlines()]],
         ["code", "File: LogReader.cs (new file)", C(READER, {"Path.GetFullPath(Path.Combine": "work out the real full path, following any ..", "StartsWith(baseDir": "still inside the project folder? if not, refuse (path traversal)", "try": "try something that can fail...", "catch (FileNotFoundException)": "...and handle each failure you expect", "lines.Skip(1)": "skip the heading row", "DateTime.TryParse": "check every field; a bad line is counted, not fatal", "badLines++;": "count what was skipped, so nothing is silently lost"})],
         ["warn", "Don't catch every exception with an empty catch { }: you'd hide real problems. Catch the ones you expect and say what happened."],
         ["q", "What would happen without the StartsWith check if someone asked LogonCheck to read ..\\..\\Windows\\win.ini?"],
     ]},
    # ------------------------------------------------------------------ G
    {"id": "cs-debug", "part": "G. Debugging", "title": "Find the bugs",
     "goal": "Use breakpoints, and see two bugs that matter for security.",
     "body": [
         ["table", ["In VS Code", "Does"], [["F9 on a line", "set a breakpoint: the program pauses there"], ["F5", "run with the debugger"], ["F10 / F11", "step over / into the next line"], ["Variables and Watch panels", "see every value while paused"]]],
         ["code", "File: Program.cs (for now)", C(DEBUG, {"a == b": "False: == asks 'the same array?', not 'the same bytes?'", "SequenceEqual": "True, but it stops at the first difference, so timing can leak", "FixedTimeEquals": "True, and always takes the same time: use this for hashes"})],
         ["out", "False\nTrue\nTrue"],
         ["p", "Off-by-one: if LogonCheck said count > Threshold instead of count >= Threshold, exactly five failures would slip through. Set a breakpoint on that line and watch count to see it."],
         ["q", "Why does it matter if a comparison of password hashes takes longer when more bytes match?"],
     ]},
    {"id": "cs-all", "part": "G. Debugging", "title": "Put it together",
     "goal": "Run the finished LogonCheck on the made-up export and read its report.",
     "body": [
         ["code", "File: Program.cs (the finished program)", C(PROGRAM, {"const int Threshold = 5;": "five or more failures from one address is suspicious", "LogReader.Read(": "the safe reader from step 10", "failures[e.Address] =": "count failures per address", "alerts.Add(new OddHourAlert(e))": "a successful sign-in at an odd hour", "count >= Threshold": ">= not >: the off-by-one from step 11", "File.WriteAllLines(\"report.txt\"": "save the report next to the program"})],
         ["code", PS, [["dotnet run", "read logons.csv and write report.txt"]]],
         ["out", "Read 11 events (1 bad line skipped).\nLogonCheck report, 2026-12-14 10:30\n[Worth knowing] userb signed in at 03:12 from 192.168.56.21: an odd hour.\n[Needs a look] 6 failed sign-ins from 192.168.56.99: someone may be guessing passwords."],
         ["table", ["Try next", "You will practise"], [["Use Account to lock accounts after five failures", "co-operating classes"], ["A NewAddressAlert kind", "inheritance"], ["Read the file name from the command line (args)", "input, safely"], ["Write the report as HTML with HtmlEncoder", "output encoding (see the HTML and CSS tutorial)"], ["Unit tests with  dotnet new xunit", "testing"]]],
         ["tip", "On a real Windows computer the Security log holds these events (Event Viewer > Windows Logs > Security). Reading it needs admin rights, so practise on the made-up file first."],
     ]},
    # ------------------------------------------------------------------ reference
    {"id": "cs-ref", "part": "Quick reference", "title": "Commands and errors",
     "goal": "The commands and compiler errors you'll meet most.",
     "body": [
         ["table", ["Command", "Does"], [["dotnet new console -n Name", "a new console app"], ["dotnet run", "build and run"], ["dotnet build", "build only, and show errors"], ["dotnet add package Name", "add a NuGet package"], ["dotnet list package --vulnerable", "check packages for known flaws"], ["dotnet new xunit", "a test project"]]],
         ["table", ["Error", "Usually means"], [["CS0103 The name 'x' does not exist", "a typo, or it's declared somewhere else"], ["CS1002 ; expected", "a missing semicolon"], ["CS0029 Cannot implicitly convert type", "wrong type: for example text where a number is needed"], ["CS0122 is inaccessible due to its protection level", "it's private: use a public method instead"], ["CS0144 Cannot create an instance of the abstract type", "make one of its kinds, not the abstract class"]]],
     ]},
]

FILES = {"LogonEvent.cs": LOGON_EVENT, "Account.cs": ACCOUNT, "PasswordHash.cs": PASSWORD, "Alert.cs": ALERTS, "LogReader.cs": READER}
PROGRAMS = {"port": PORT, "kinds": KINDS, "event": TRY_EVENT, "account": TRY_ACCOUNT, "collections": TRY_COLLECTIONS, "debug": DEBUG, "final": PROGRAM}


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    page = root / "deezai" / "web" / "tutorials.html"
    data = json.dumps(STEPS, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")   # no <script or <!-- can end the block early
    block = f'<!-- CS-TUTORIAL (made by tools/cs_tutorial.py: edit the steps there) -->\n<script type="application/json" id="csData">{data}</script>\n<!-- /CS-TUTORIAL -->'
    html = page.read_text(encoding="utf-8")
    new, n = re.subn(r"<!-- CS-TUTORIAL .*?<!-- /CS-TUTORIAL -->", lambda m: block, html, flags=re.S)
    if n != 1:
        raise SystemExit("CS-TUTORIAL markers not found in tutorials.html")
    page.write_text(new, encoding="utf-8")
    print(f"{len(STEPS)} steps written to {page.relative_to(root)}")


if __name__ == "__main__":
    main()
