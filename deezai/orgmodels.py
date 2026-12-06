# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Organisation builder for the Bash tutorial (Code editors page, Part D).

Five made-up organisations, sized like a small Active Directory: departments, teams, managers,
role groups and resource groups, with realistic (invented) people. Everything is generated the
same way every time from a fixed seed, so screenshots and scripts match between runs.

The page shows each model as an org chart and offers four downloads:
  users.csv, groups.csv  the data
  build_org.sh           one generic script that reads the two CSV files (loops, functions, logging, --dry-run)
  teardown_org.sh        removes it all again, for a clean practice VM
Practice VMs only: never run these on a computer people really use.
"""
import random
import re

FIRST = ["Amelia", "Oliver", "Isla", "George", "Ava", "Noah", "Freya", "Arthur", "Mia", "Leo", "Grace", "Harry", "Sophia", "Theo",
         "Lily", "Jack", "Ella", "Oscar", "Evie", "Muhammad", "Aisha", "Yusuf", "Fatima", "Omar", "Zara", "Ibrahim", "Priya", "Arjun",
         "Ananya", "Rohan", "Sanjay", "Meera", "Kwame", "Ama", "Chinedu", "Ngozi", "Tunde", "Adaeze", "Kofi", "Abena", "Wei", "Mei",
         "Jun", "Hana", "Kenji", "Yuki", "Min-jun", "Ji-woo", "Liam", "Niamh", "Siobhan", "Cian", "Aoife", "Callum", "Eilidh", "Fraser",
         "Rhys", "Cerys", "Dylan", "Seren", "Mateusz", "Zofia", "Jakub", "Natalia", "Andrei", "Ioana", "Luca", "Giulia", "Mateo",
         "Lucia", "Diego", "Sofia", "Ines", "Tomas", "Elif", "Emre", "Leyla", "Daniel", "Hannah", "Samuel", "Chloe", "Joseph", "Ruby",
         "Ethan", "Holly", "Lewis", "Megan", "Ryan", "Katie", "Nathan", "Laura", "Ben", "Rachel", "Adam", "Sarah", "Tom", "Emma",
         "Kieran", "Jade", "Imran", "Sana", "Hamza", "Maryam", "Bilal", "Nadia", "Tariq", "Layla", "Ravi", "Kavya", "Deepak", "Asha"]
LAST = ["Smith", "Jones", "Taylor", "Brown", "Williams", "Wilson", "Johnson", "Davies", "Patel", "Robinson", "Wright", "Thompson",
        "Evans", "Walker", "White", "Roberts", "Green", "Hall", "Wood", "Jackson", "Clarke", "Khan", "Ali", "Hussain", "Ahmed",
        "Begum", "Shah", "Singh", "Kaur", "Sharma", "Gupta", "Okafor", "Mensah", "Adeyemi", "Owusu", "Nwosu", "Boateng", "Chen",
        "Wang", "Li", "Zhang", "Nguyen", "Tanaka", "Sato", "Kim", "Park", "Murphy", "Kelly", "O'Brien", "Byrne", "MacDonald",
        "Campbell", "Stewart", "Fraser", "Morgan", "Hughes", "Price", "Griffiths", "Nowak", "Kowalski", "Wisniewski", "Popescu",
        "Rossi", "Russo", "Garcia", "Fernandez", "Lopez", "Martinez", "Silva", "Santos", "Yilmaz", "Kaya", "Cohen", "Levy",
        "Andersen", "Nielsen", "Mitchell", "Turner", "Phillips", "Campbell-Reid", "Baker", "Cooper", "King", "Lee", "Harris",
        "Martin", "Allen", "Young", "Scott", "Edwards", "Collins", "Morris", "Bell", "Murray", "Ward", "Watson", "Chapman", "Mills"]

# Each model: departments, each with teams [(team, people, job title)]. The first person in each department is its manager.
MODELS = {
    "company": {
        "name": "Small company", "org": "Brightwave Ltd", "icon": "🏢", "seed": 11,
        "about": "A 50-person business with the usual departments. The classic Active Directory starter.",
        "depts": [
            ("Leadership", "lead", [("Board", 3, "Director")]),
            ("Finance", "fin", [("Accounts payable", 3, "Finance officer"), ("Payroll", 2, "Payroll officer")]),
            ("Human Resources", "hr", [("People team", 4, "HR adviser")]),
            ("Sales", "sales", [("Inside sales", 5, "Sales executive"), ("Account management", 4, "Account manager")]),
            ("Marketing", "mkt", [("Brand", 3, "Marketing executive"), ("Digital", 3, "Digital marketer")]),
            ("IT", "it", [("Service desk", 4, "Service desk analyst"), ("Infrastructure", 3, "Systems engineer"), ("Security", 2, "Security analyst")]),
            ("Operations", "ops", [("Warehouse", 5, "Operative"), ("Logistics", 3, "Logistics coordinator")]),
        ]},
    "school": {
        "name": "Secondary school", "org": "Riverside Academy", "icon": "🏫", "seed": 22,
        "about": "Teaching faculties, support staff and two year groups of students, each with very different access.",
        "depts": [
            ("Senior leadership", "slt", [("Leadership team", 4, "Assistant head")]),
            ("English", "eng", [("English teachers", 5, "English teacher")]),
            ("Maths", "maths", [("Maths teachers", 5, "Maths teacher")]),
            ("Science", "sci", [("Biology", 2, "Science teacher"), ("Chemistry", 2, "Science teacher"), ("Physics", 2, "Science teacher")]),
            ("Computing", "comp", [("Computing teachers", 3, "Computing teacher")]),
            ("Humanities", "hum", [("History", 2, "History teacher"), ("Geography", 2, "Geography teacher")]),
            ("Support staff", "sup", [("School office", 3, "Administrator"), ("IT support", 2, "IT technician"), ("SEN", 3, "Teaching assistant")]),
            ("Students", "stu", [("Year 10", 12, "Student"), ("Year 11", 12, "Student")]),
        ]},
    "hospital": {
        "name": "Hospital trust", "org": "Northfield General Hospital", "icon": "🏥", "seed": 33,
        "about": "Clinical departments, records and information governance: patient data needs the tightest folders.",
        "depts": [
            ("Executive", "exec", [("Board", 4, "Executive director")]),
            ("Emergency department", "ed", [("ED doctors", 5, "Emergency doctor"), ("ED nurses", 6, "Staff nurse")]),
            ("Wards", "wards", [("Ward 7", 5, "Staff nurse"), ("Ward 9", 5, "Staff nurse")]),
            ("Radiology", "rad", [("Radiographers", 4, "Radiographer")]),
            ("Pharmacy", "pharm", [("Pharmacists", 3, "Pharmacist"), ("Pharmacy technicians", 2, "Pharmacy technician")]),
            ("Pathology", "path", [("Lab", 4, "Biomedical scientist")]),
            ("Medical records", "records", [("Records", 4, "Records officer")]),
            ("Information governance", "ig", [("IG", 2, "IG officer")]),
            ("Clinical systems IT", "it", [("Service desk", 3, "Service desk analyst"), ("Systems", 3, "Clinical systems engineer")]),
            ("Estates", "estates", [("Estates", 4, "Estates officer")]),
        ]},
    "msp": {
        "name": "IT company with a SOC", "org": "Cobalt Cyber Services", "icon": "🛡️", "seed": 44,
        "about": "A managed service provider: service desk, cloud, networks and a security operations centre with red and blue teams.",
        "depts": [
            ("Leadership", "lead", [("Directors", 3, "Director")]),
            ("Service desk", "sd", [("1st line", 6, "1st line analyst"), ("2nd line", 4, "2nd line engineer")]),
            ("Cloud and infrastructure", "cloud", [("Cloud", 4, "Cloud engineer"), ("Datacentre", 3, "Infrastructure engineer")]),
            ("Networking", "net", [("Network team", 4, "Network engineer")]),
            ("Security operations", "soc", [("SOC tier 1", 5, "SOC analyst"), ("SOC tier 2", 3, "Incident responder"), ("Threat intel", 2, "Threat intelligence analyst")]),
            ("Offensive security", "red", [("Red team", 3, "Penetration tester")]),
            ("Governance, risk and compliance", "grc", [("GRC", 2, "GRC analyst")]),
            ("Development", "dev", [("Platform", 4, "Software developer")]),
            ("Sales and finance", "biz", [("Sales", 3, "Account manager"), ("Finance", 2, "Finance officer")]),
        ]},
    "university": {
        "name": "University school", "org": "School of Computing, Eastgate University", "icon": "🎓", "seed": 55,
        "about": "Academics, researchers, professional services and student cohorts, with lab and research shares.",
        "depts": [
            ("Head of school", "hos", [("School management", 3, "Head of school")]),
            ("Computer science", "cs", [("Lecturers", 5, "Lecturer"), ("Researchers", 3, "Research fellow")]),
            ("Cyber security", "cyber", [("Lecturers", 4, "Lecturer"), ("Cyber range", 2, "Lab technician")]),
            ("Data science and AI", "ai", [("Lecturers", 3, "Lecturer"), ("PhD students", 4, "PhD student")]),
            ("Professional services", "ps", [("School office", 3, "Administrator"), ("Placements", 2, "Placement officer")]),
            ("School IT", "it", [("Technical team", 3, "IT technician")]),
            ("Students", "stu", [("Cyber Year 1", 10, "Student"), ("Computing Year 2", 10, "Student")]),
        ]},
}

NAMING = {
    "first.last": "amelia.smith (common in business)",
    "flast": "asmith (classic AD sAMAccountName)",
    "firstl": "ameliasm (short)",
}


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower().replace("'", ""))


def _username(first, last, naming):
    f, l = _slug(first), _slug(last)
    u = {"first.last": f"{f}.{l}", "flast": f"{f[0]}{l}", "firstl": f"{f}{l[:2]}"}.get(naming) or f"{f}.{l}"
    return u[:28]


def _team_group(code, team):
    return f"g_{code}_{_slug(team)}"[:32]


def build(model_id, naming="first.last"):
    m = MODELS.get(model_id)
    if not m:
        raise ValueError("unknown model")
    naming = naming if naming in NAMING else "first.last"
    rnd = random.Random(m["seed"])
    seen, users, groups = set(), [], {}

    def group(name, kind, about):
        groups.setdefault(name, {"name": name, "kind": kind, "about": about, "members": []})
        return groups[name]

    group("g_all_staff", "organisation", f"Everyone at {m['org']} who is staff (not students)")
    group("g_managers", "role", "Every department manager: read access to all department folders")
    group("g_it_admins", "role", "IT administrators: sudo rights on the practice VM")
    group("g_remote_vpn", "access", "Allowed to connect from home over the VPN")
    group("r_shared_rw", "resource", "Write to /org/shared (AGDLP: a resource group that role groups are put in)")
    chart = []
    for dname, code, teams in m["depts"]:
        dg = f"g_{code}"
        group(dg, "department", f"Everyone in {dname}")
        group(f"{dg}_mgr", "role", f"Manager(s) of {dname}")
        node = {"dept": dname, "code": code, "group": dg, "teams": []}
        first_in_dept = True
        for team, n, title in teams:
            tg = _team_group(code, team)
            group(tg, "team", f"{team} in {dname}")
            node["teams"].append({"team": team, "group": tg, "count": n, "title": title})
            for _ in range(n):
                while True:
                    first, last = rnd.choice(FIRST), rnd.choice(LAST)
                    base = _username(first, last, naming)
                    u, k = base, 2
                    while u in seen:
                        u, k = f"{base}{k}", k + 1
                    if (first, last) not in {(x["first"], x["last"]) for x in users}:
                        break
                seen.add(u)
                student = title == "Student"
                is_mgr = first_in_dept and not student
                first_in_dept = False
                g = [dg, tg] + ([] if student else ["g_all_staff"])
                job = title
                if is_mgr:
                    g += [f"{dg}_mgr", "g_managers", "r_shared_rw", "g_remote_vpn"]
                    job = f"Head of {dname}" if title not in ("Director", "Head of school", "Executive director") else title
                if code == "it" and not student:
                    g += ["g_it_admins", "g_remote_vpn"]
                if code in ("soc", "red", "cloud", "net") and not is_mgr:
                    g += ["g_remote_vpn"]
                g = list(dict.fromkeys(g))
                for x in g:
                    groups[x]["members"].append(u)
                users.append({"username": u, "first": first, "last": last, "dept": dname, "dept_code": code, "team": team,
                              "title": job, "manager": is_mgr, "groups": g})
        chart.append(node)
    glist = sorted(groups.values(), key=lambda x: (["organisation", "role", "access", "resource", "department", "team"].index(x["kind"]), x["name"]))
    return {"id": model_id, "name": m["name"], "org": m["org"], "icon": m["icon"], "about": m["about"], "naming": naming,
            "chart": chart, "groups": [{**x, "count": len(x["members"])} for x in glist], "users": users,
            "users_csv": users_csv(users), "groups_csv": groups_csv(glist), "build_sh": BUILD_SH, "teardown_sh": TEARDOWN_SH}


def _csv_cell(s):
    """Plain CSV cells: the Bash script reads with IFS=, so commas and quotes are left out."""
    return re.sub(r'[,"\n\r]+', " ", str(s)).strip()


def users_csv(users):
    rows = ["username,first,last,department,team,title,groups"]
    for u in users:
        rows.append(",".join(_csv_cell(x) for x in (u["username"], u["first"], u["last"], u["dept_code"], u["team"], u["title"], ";".join(u["groups"]))))
    return "\n".join(rows) + "\n"


def groups_csv(glist):
    rows = ["group,kind,description"]
    rows += [",".join(_csv_cell(x) for x in (g["name"], g["kind"], g["about"])) for g in glist]
    return "\n".join(rows) + "\n"


def catalogue():
    return {"models": [{"id": k, "name": v["name"], "org": v["org"], "icon": v["icon"], "about": v["about"],
                        "people": sum(n for _, _, t in v["depts"] for _, n, _ in t), "departments": len(v["depts"])}
                       for k, v in MODELS.items()],
            "naming": NAMING}


BUILD_SH = r'''#!/bin/bash
# build_org.sh - build a whole organisation from two CSV files (DeezAI Bash tutorial, Part D)
# Run:   sudo ./build_org.sh users.csv groups.csv            (does it)
#        sudo ./build_org.sh users.csv groups.csv --dry-run  (only shows what it would do)
# Practice VM only. Safe to run twice: things that already exist are skipped.
set -u                                   # stop on a typo'd variable name

USERS_CSV="${1:-users.csv}"
GROUPS_CSV="${2:-groups.csv}"
DRY="no"; [ "${3:-}" = "--dry-run" ] && DRY="yes"
LOG="/var/log/build_org.log"
PASSFILE="/root/org_first_passwords.csv"
ORG="/org"

log() { echo "$(date '+%F %T') $1" | tee -a "$LOG"; }
run() { if [ "$DRY" = "yes" ]; then echo "  would run: $*"; else "$@"; fi; }

if [ "$EUID" -ne 0 ]; then echo "Please run with sudo"; exit 1; fi
for f in "$USERS_CSV" "$GROUPS_CSV"; do
  [ -f "$f" ] || { echo "Missing $f"; exit 1; }
done
sed -i 's/\r$//' "$USERS_CSV" "$GROUPS_CSV"   # Windows line endings would break read

log "START build_org ($([ "$DRY" = yes ] && echo dry run || echo for real))"

# 1. Groups ------------------------------------------------------------------
made=0
while IFS=, read -r group kind about; do
  [ "$group" = "group" ] && continue                  # skip the header line
  if getent group "$group" > /dev/null; then continue; fi
  run groupadd "$group" && made=$((made + 1))
done < "$GROUPS_CSV"
log "OK groups: $made new"

# 2. Users -------------------------------------------------------------------
[ "$DRY" = "no" ] && { [ -f "$PASSFILE" ] || echo "username,first_password" > "$PASSFILE"; chmod 600 "$PASSFILE"; }
made=0
while IFS=, read -r user first last dept team title groups; do
  [ "$user" = "username" ] && continue
  list="${groups//;/,}"                               # a;b;c -> a,b,c for useradd/usermod
  if id "$user" &> /dev/null; then
    run usermod -aG "$list" "$user"                   # existing user: just make sure of the groups
    continue
  fi
  run useradd -m -s /bin/bash -c "$first $last, $title" -G "$list" "$user"
  pw="$(openssl rand -base64 12)"                     # a different random first password each
  if [ "$DRY" = "no" ]; then
    echo "$user:$pw" | chpasswd
    chage -d 0 "$user"                                # must choose their own at first login
    echo "$user,$pw" >> "$PASSFILE"
  fi
  made=$((made + 1))
done < "$USERS_CSV"
log "OK users: $made new (first passwords in $PASSFILE, root only)"

# 3. IT admins get sudo --------------------------------------------------------
for a in $(getent group g_it_admins | cut -d: -f4 | tr ',' ' '); do
  run usermod -aG sudo "$a"
done

# 4. Folders: /org/<department>/<team>, plus /org/shared ----------------------
run mkdir -p "$ORG/shared"
run chown root:root "$ORG"; run chmod 755 "$ORG"
run chown root:g_all_staff "$ORG/shared"; run chmod 2750 "$ORG/shared"   # all staff read; 2 = setgid: new files keep the group
cut -d, -f4 "$USERS_CSV" | tail -n +2 | sort -u | while read -r dept; do
  run mkdir -p "$ORG/$dept"
  run chown root:"g_$dept" "$ORG/$dept"
  run chmod 2770 "$ORG/$dept"                         # department members only
done
tail -n +2 "$USERS_CSV" | while IFS=, read -r user first last dept team rest; do
  tg="$(echo "g_${dept}_${team}" | tr 'A-Z' 'a-z' | tr -cd 'a-z0-9_' | cut -c1-32)"
  t="$(echo "$team" | tr 'A-Z ' 'a-z-')"
  [ -d "$ORG/$dept/$t" ] && continue
  run mkdir -p "$ORG/$dept/$t"
  run chown root:"$tg" "$ORG/$dept/$t"
  run chmod 2770 "$ORG/$dept/$t"                      # that team only
done

# 5. ACLs: managers can read every department; r_shared_rw can write shared -----
if command -v setfacl > /dev/null; then
  for d in "$ORG"/*/; do
    [ "$d" = "$ORG/shared/" ] && continue
    run setfacl -m g:g_managers:rx "$d"
  done
  run setfacl -m g:r_shared_rw:rwx -m d:g:r_shared_rw:rwx "$ORG/shared"
else
  log "WARN setfacl not found: sudo apt install acl, then run again for the manager access"
fi

log "DONE build_org: $(tail -n +2 "$USERS_CSV" | wc -l) people, $(tail -n +2 "$GROUPS_CSV" | wc -l) groups"
'''

TEARDOWN_SH = r'''#!/bin/bash
# teardown_org.sh - remove everything build_org.sh made, for a clean practice VM
# Run: sudo ./teardown_org.sh users.csv groups.csv
set -u
USERS_CSV="${1:-users.csv}"; GROUPS_CSV="${2:-groups.csv}"
if [ "$EUID" -ne 0 ]; then echo "Please run with sudo"; exit 1; fi
read -r -p "This deletes every user in $USERS_CSV, their home folders, the groups and /org. Type YES: " ok
[ "$ok" = "YES" ] || { echo "Stopped. Nothing changed."; exit 1; }
tail -n +2 "$USERS_CSV" | cut -d, -f1 | while read -r u; do
  id "$u" &> /dev/null && userdel -r "$u" 2> /dev/null && echo "removed user $u"
done
tail -n +2 "$GROUPS_CSV" | cut -d, -f1 | while read -r g; do
  getent group "$g" > /dev/null && groupdel "$g" && echo "removed group $g"
done
rm -rf /org /root/org_first_passwords.csv
echo "$(date '+%F %T') DONE teardown_org" | tee -a /var/log/build_org.log
'''
