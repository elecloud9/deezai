# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Chart guides for the Index's Charts and plots section (#100): the charts data mining uses, with security examples.

Each guide says when to use the chart, how to read it and how it can mislead, shows an example (drawn by the Index page
from "draw"), and says how to make it: a short Python snippet (matplotlib), Excel steps, and where DeezAI does it.
All data is made up (usera, my-laptop, 192.168.56.x). DeezAI never runs the snippets; the learner runs them in their
own VS Code (pip install matplotlib, and networkx for the network graph).

"draw" kinds: bar {labels, values}, line {labels, values}, scatter {points: [[x, y, label?]], x, y}, hist {bins, counts},
box {groups: [[name, min, q1, median, q3, max, [outliers]]]}, heat {rows, cols, values}, pie {labels, values},
network {nodes: [[id, label]], edges: [[a, b]]}.
"""

GROUP = "Charts and plots"
WHERE = "/lab#analyse"
MPL = "Needs: python -m pip install matplotlib (in your .venv, as in the Python tutorial)."

GUIDES = [
    {"term": "Bar chart: compare amounts",
     "what": "One bar per thing, its length showing how much. The quickest way to compare a few categories.",
     "use": "Failed sign-ins per account, alerts per device, findings per level.",
     "read": "Longest bar first. Read the axis before the bars: what is counted, over what time?",
     "mislead": "An axis that doesn't start at zero makes small differences look huge. Too many bars hide the few that matter: show the top 10.",
     "draw": {"type": "bar", "labels": ["admin", "usera", "userb", "svc-backup"], "values": [120, 42, 7, 3], "x": "Account", "y": "Failed sign-ins today"},
     "python": """import matplotlib.pyplot as plt

accounts = ["admin", "usera", "userb", "svc-backup"]   # made-up data
failed = [120, 42, 7, 3]

plt.bar(accounts, failed, color="#16606b")
plt.ylabel("Failed sign-ins today")
plt.title("admin is being guessed at")
plt.ylim(bottom=0)                                      # bars always start at zero
plt.savefig("bar.png", dpi=150, bbox_inches="tight")""",
     "excel": "Put accounts in column A and counts in column B, select both, Insert > Bar or Column chart > Clustered Column. Sort the data largest first.",
     "deezai": "Data lab: after a model runs, \"Which columns it used most\" is a bar chart."},

    {"term": "Line chart: change over time",
     "what": "Points joined in time order, so rises, falls and spikes stand out.",
     "use": "Requests per hour, CPU use, sign-ins per day: anything you watch over time.",
     "read": "Time runs left to right. Look for spikes, steps (a new normal) and gaps (no data, which can matter too).",
     "mislead": "Averaging over long periods hides short spikes. Two lines on different scales can seem to move together when they don't.",
     "draw": {"type": "line", "labels": ["00", "02", "04", "06", "08", "10", "12", "14", "16", "18", "20", "22"], "values": [12, 9, 310, 8, 40, 66, 71, 64, 58, 47, 30, 18], "x": "Hour of day", "y": "Requests to the lab web server"},
     "python": """import matplotlib.pyplot as plt

hours = list(range(0, 24, 2))
requests = [12, 9, 310, 8, 40, 66, 71, 64, 58, 47, 30, 18]   # made up: a burst at 04:00

plt.plot(hours, requests, marker="o", color="#16606b")
plt.xlabel("Hour of day")
plt.ylabel("Requests")
plt.annotate("burst at 04:00", (4, 310), xytext=(8, 280), arrowprops={"arrowstyle": "->"})
plt.savefig("line.png", dpi=150, bbox_inches="tight")""",
     "excel": "Times in column A, values in column B, Insert > Line chart. Keep the times evenly spaced or use a Scatter with straight lines.",
     "deezai": "Computer statistics draws processor, memory, disk and network over time."},

    {"term": "Scatter plot: two measurements, find the odd one",
     "what": "One dot per thing, placed by two numbers. Groups and outliers (dots far from the rest) jump out.",
     "use": "Bytes sent against bytes received per device: a device that sends far more than it receives may be leaking data.",
     "read": "Look for the cloud of normal, then the dots outside it. Label the outliers.",
     "mislead": "A pattern isn't a cause. Thousands of dots overlap: make them small or see-through.",
     "draw": {"type": "scatter", "points": [[12, 40], [15, 52], [9, 31], [20, 66], [14, 47], [11, 38], [18, 60], [88, 20, "camera-2"]], "x": "MB sent", "y": "MB received"},
     "python": """import matplotlib.pyplot as plt

devices = {"my-laptop": (12, 40), "phone": (15, 52), "tv": (9, 31), "nas": (20, 66),
           "printer": (14, 47), "camera-1": (11, 38), "tablet": (18, 60), "camera-2": (88, 20)}   # made up

for name, (sent, received) in devices.items():
    plt.scatter(sent, received, color="#ba0c2f" if sent > 3 * received else "#16606b")
    if sent > 3 * received:
        plt.annotate(name, (sent, received), xytext=(5, 5), textcoords="offset points")
plt.xlabel("MB sent")
plt.ylabel("MB received")
plt.savefig("scatter.png", dpi=150, bbox_inches="tight")""",
     "excel": "Two number columns, select them, Insert > Scatter. Add data labels for the outliers only.",
     "deezai": "Data lab: Explore two columns draws a scatter plot of any two columns."},

    {"term": "Histogram: how values spread",
     "what": "Bars that count how many values fall into each range (bin). Shows what is typical and what is rare.",
     "use": "How long sessions last, file sizes, how many requests each address makes.",
     "read": "The tall bars are normal. A lonely bar far to one side is worth a look.",
     "mislead": "The bin width changes the shape: try a few. A histogram is not a bar chart: its bars touch because the ranges join.",
     "draw": {"type": "hist", "bins": ["0-5", "5-10", "10-15", "15-20", "20-25", "25-30", "30-35", "...", "235-240"], "counts": [4, 18, 31, 22, 11, 5, 2, 0, 1], "x": "Session length (minutes)", "y": "Sessions"},
     "python": """import random
import matplotlib.pyplot as plt

random.seed(7)                                                          # made-up data, the same every run
minutes = [max(1, random.gauss(14, 6)) for _ in range(93)] + [238]     # one very long session

plt.hist(minutes, bins=range(0, 245, 5), color="#16606b", edgecolor="white")
plt.xlabel("Session length (minutes)")
plt.ylabel("Sessions")
plt.savefig("hist.png", dpi=150, bbox_inches="tight")""",
     "excel": "Select the values, Insert > Statistic chart > Histogram; right-click the axis > Format Axis to set the bin width.",
     "deezai": "Data lab: step 2, Look at it first, gives each column's smallest, middle, average, largest and spread: the numbers behind a histogram."},

    {"term": "Box plot: compare spreads and spot outliers",
     "what": "A box from the lower to the upper quarter of the values, a line at the middle (median), whiskers for the normal range, and dots for outliers.",
     "use": "Response times per server, sign-in times per user: comparing groups side by side.",
     "read": "Compare the middle lines, then the box sizes (how varied), then the dots (unusual values).",
     "mislead": "It hides how many values each group has, and the shape inside the box. Say how many.",
     "draw": {"type": "box", "groups": [["web-1", 40, 55, 62, 70, 85, [190]], ["web-2", 42, 58, 66, 75, 92, []], ["db-1", 10, 14, 17, 21, 28, [64, 70]]], "y": "Response time (ms)"},
     "python": """import matplotlib.pyplot as plt

times = {"web-1": [55, 58, 62, 60, 70, 66, 48, 85, 190],                 # made-up response times (ms)
         "web-2": [58, 66, 61, 75, 70, 42, 92, 63],
         "db-1": [14, 17, 21, 16, 12, 28, 64, 70, 18]}

plt.boxplot(list(times.values()), tick_labels=list(times.keys()))
plt.ylabel("Response time (ms)")
plt.savefig("box.png", dpi=150, bbox_inches="tight")""",
     "excel": "Select the columns, Insert > Statistic chart > Box and Whisker.",
     "deezai": "Data lab: Find unusual rows flags rows more than 3 spreads from the average. A box plot's dots use quarters instead (the IQR rule): two ways to define unusual."},

    {"term": "Heat map: when things happen",
     "what": "A grid of coloured squares: darker means more. With days down the side and hours across, habits and odd hours stand out.",
     "use": "Sign-ins by weekday and hour, alerts by device and day, the correlation grid in the Data lab.",
     "read": "Find the usual block (working hours), then the dark squares outside it, such as Sunday at 3 am.",
     "mislead": "Colour scales trick the eye: use one colour getting darker, add a key, and never red-to-green alone (colour blindness).",
     "draw": {"type": "heat", "rows": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "cols": ["00", "03", "06", "09", "12", "15", "18", "21"],
              "values": [[0, 0, 1, 9, 8, 9, 3, 1], [0, 0, 1, 8, 9, 8, 2, 0], [0, 0, 2, 9, 7, 9, 3, 1], [0, 0, 1, 8, 8, 9, 2, 1], [0, 0, 1, 7, 6, 5, 1, 0], [0, 0, 0, 1, 1, 0, 0, 0], [0, 7, 0, 0, 0, 0, 0, 0]], "x": "Hour", "y": "Day"},
     "python": """import matplotlib.pyplot as plt

days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
hours = ["00", "03", "06", "09", "12", "15", "18", "21"]
signins = [[0, 0, 1, 9, 8, 9, 3, 1], [0, 0, 1, 8, 9, 8, 2, 0], [0, 0, 2, 9, 7, 9, 3, 1],
           [0, 0, 1, 8, 8, 9, 2, 1], [0, 0, 1, 7, 6, 5, 1, 0], [0, 0, 0, 1, 1, 0, 0, 0],
           [0, 7, 0, 0, 0, 0, 0, 0]]                                     # made up: Sunday 03:00 stands out

plt.imshow(signins, cmap="Blues")
plt.xticks(range(len(hours)), hours)
plt.yticks(range(len(days)), days)
plt.colorbar(label="Sign-ins")
plt.savefig("heat.png", dpi=150, bbox_inches="tight")""",
     "excel": "Put the grid in cells, select it, Home > Conditional Formatting > Color Scales, and pick a one-colour scale.",
     "deezai": "Data lab: the correlation grid is a heat map of how columns move together."},

    {"term": "Pie chart: parts of a whole (and why a bar is usually better)",
     "what": "A circle cut into slices that add up to 100%.",
     "use": "Only for two to four parts of one whole, such as alerts by kind this week.",
     "read": "Read the labels and percentages, not the slice sizes: eyes judge angles badly.",
     "mislead": "Many slices, 3-D tilt or exploded slices distort the sizes. Comparing two pies is almost impossible. A sorted bar chart shows the same thing more clearly.",
     "draw": {"type": "pie", "labels": ["Sign-in", "Network", "Files", "AI agents"], "values": [46, 28, 17, 9]},
     "python": """import matplotlib.pyplot as plt

kinds = ["Sign-in", "Network", "Files", "AI agents"]
alerts = [46, 28, 17, 9]                                                # made-up week of alerts

fig, (pie, bar) = plt.subplots(1, 2, figsize=(9, 4))
pie.pie(alerts, labels=kinds, autopct="%d%%", startangle=90)
bar.barh(kinds[::-1], alerts[::-1], color="#16606b")                   # the same data, easier to compare
bar.set_xlabel("Alerts")
fig.savefig("pie_vs_bar.png", dpi=150, bbox_inches="tight")""",
     "excel": "Labels and values, Insert > Pie. Then try Insert > Bar on the same cells and compare.",
     "deezai": "DeezAI uses counters and bars rather than pies, for this reason."},

    {"term": "Network graph: who talks to whom",
     "what": "Dots (nodes) for devices or accounts and lines (edges) for connections. Hubs and strangers stand out.",
     "use": "Which devices talk to which, which accounts sign in where, how an attack spread.",
     "read": "A dot with many lines is a hub: is it meant to be? A line to somewhere new is worth a look.",
     "mislead": "Layouts move each time you draw them, and distance on the page means nothing. Big graphs become 'hairballs': filter first.",
     "draw": {"type": "network", "nodes": [["r", "router"], ["l", "my-laptop"], ["p", "phone"], ["n", "nas"], ["c", "camera-2"], ["x", "203.0.113.50"]],
              "edges": [["r", "l"], ["r", "p"], ["r", "n"], ["r", "c"], ["l", "n"], ["c", "x"]]},
     "python": """import matplotlib.pyplot as plt
import networkx as nx                                                    # python -m pip install networkx

links = [("router", "my-laptop"), ("router", "phone"), ("router", "nas"), ("router", "camera-2"),
         ("my-laptop", "nas"), ("camera-2", "203.0.113.50")]             # made up: a camera talks out

g = nx.Graph(links)
colours = ["#f5b5c0" if n == "203.0.113.50" else "#cfe8eb" for n in g.nodes]   # pale dots, so dark labels read
nx.draw_networkx(g, pos=nx.spring_layout(g, seed=3), node_color=colours, node_size=2400, font_size=8)
plt.axis("off")
plt.savefig("network.png", dpi=150, bbox_inches="tight")""",
     "excel": "Excel has no network chart. Use draw.io (Arrange > Insert > Advanced > From Text) or Python.",
     "deezai": "The Dashboard's news web and the AI dial are network-style pictures; the Router page shows each device's traffic."},
]


def entries():
    """The guides as Index entries (kind "chart")."""
    return [{"term": g["term"], "kind": "chart", "url": WHERE, "what": g["what"], "chart": {
        "group": GROUP, "use": g["use"], "read": g["read"], "mislead": g["mislead"], "draw": g["draw"],
        "python": g["python"], "needs": MPL, "excel": g["excel"], "deezai": g["deezai"]}} for g in GUIDES]
