# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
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

# Application access groups (AD: a security group per application, filled from departments).
APPS = {
    "company": [("crm", "Customer system (CRM)", ["sales", "mkt", "lead"]), ("payroll", "Payroll system", ["fin", "hr"]), ("erp", "Stock and orders (ERP)", ["ops", "fin"])],
    "school": [("mis", "School information system (MIS)", ["slt", "sup"]), ("lms", "Learning platform", ["eng", "maths", "sci", "comp", "hum", "stu"]), ("exams", "Exam board portal", ["slt"])],
    "hospital": [("epr", "Electronic patient record", ["ed", "wards", "rad", "pharm", "path", "records"]), ("pacs", "X-ray images (PACS)", ["rad", "ed"]), ("eprescribe", "Prescribing", ["pharm", "ed", "wards"])],
    "msp": [("siem", "SIEM (Wazuh)", ["soc", "red"]), ("edr", "Endpoint detection console", ["soc", "sd"]), ("ticketing", "Service desk tickets", ["sd", "cloud", "net", "soc"]), ("git", "Code repositories", ["dev", "red"])],
    "university": [("lms", "Virtual learning environment", ["cs", "cyber", "ai", "stu"]), ("hpc", "GPU cluster", ["ai", "cs"]), ("range", "Cyber range", ["cyber", "stu"])],
}
KINDS = ["organisation", "role", "access", "application", "resource", "department", "team"]
MAX_EXTRA = 200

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


def build(model_id, naming="first.last", extra=0):
    """One organisation. extra adds that many new starters (joiners) on top, from a separate seed,
    so the original people never change; they come back marked new and in new_users_csv."""
    m = MODELS.get(model_id)
    if not m:
        raise ValueError("unknown model")
    naming = naming if naming in NAMING else "first.last"
    extra = int(extra or 0)
    if not 0 <= extra <= MAX_EXTRA:
        raise ValueError("extra out of range")
    rnd = random.Random(m["seed"])
    seen, users, groups = set(), [], {}

    def group(name, kind, about, member_of=()):
        g = groups.setdefault(name, {"name": name, "kind": kind, "about": about, "members": [], "member_of": []})
        g["member_of"] += [x for x in member_of if x not in g["member_of"]]
        return g

    group("g_all_staff", "organisation", f"Everyone at {m['org']} who is staff (not students)")
    group("g_managers", "role", "Every department manager: read access to all department folders")
    group("g_it_admins", "role", "IT administrators: sudo rights on the practice VM")
    group("g_remote_vpn", "access", "Allowed to connect from home over the VPN")
    group("r_shared_rw", "resource", "Write to /org/shared (AGDLP: a resource group that role groups are put in)")
    group("svc_accounts", "role", "Service accounts (no login): backups, web server, scanners")
    apps = APPS.get(model_id, [])
    app_of = {}
    for a, label, codes in apps:
        group(f"app_{a}", "application", f"Can use {label}")
        for c in codes:
            app_of.setdefault(c, []).append(f"app_{a}")
    chart = []
    for dname, code, teams in m["depts"]:
        dg = f"g_{code}"
        group(f"r_{code}_modify", "resource", f"Read and write /org/{code} (AGDLP: {dg} is nested in it)")
        group(f"r_{code}_read", "resource", f"Read /org/{code} (AGDLP: g_managers is nested in it)")
        group(dg, "department", f"Everyone in {dname}", [f"r_{code}_modify"] + app_of.get(code, []))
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
                users.append(_person(u, first, last, dname, code, team, job, is_mgr, g))
        chart.append(node)
    # nesting (AGDLP): g_managers goes in every r_<dept>_read
    group("g_managers", "role", "", [f"r_{c}_read" for _, c, _ in m["depts"]])
    # joiners: new starters spread over the existing teams, from their own seed
    jr = random.Random(m["seed"] * 1000 + 7)
    slots = [(d, c, t, title) for d, c, ts in m["depts"] for t, _, title in ts]
    names = {(x["first"], x["last"]) for x in users}
    for _ in range(extra):
        dname, code, team, title = jr.choice(slots)
        for _try in range(500):
            first, last = jr.choice(FIRST), jr.choice(LAST)
            if (first, last) not in names:
                break
        names.add((first, last))
        base = _username(first, last, naming)
        u, k = base, 2
        while u in seen:
            u, k = f"{base}{k}", k + 1
        seen.add(u)
        g = [f"g_{code}", _team_group(code, team)] + ([] if title == "Student" else ["g_all_staff"])
        p = _person(u, first, last, dname, code, team, title, False, g)
        p["new"] = True
        users.append(p)
    # expand nesting into real Linux memberships (Linux groups cannot contain groups)
    for x in users:
        x["groups"] = _expand(x["groups"], groups)
        for gname in x["groups"]:
            groups[gname]["members"].append(x["username"])
    for node in chart:
        for t in node["teams"]:
            t["count"] = sum(1 for x in users if x["dept_code"] == node["code"] and x["team"] == t["team"])
    glist = sorted(groups.values(), key=lambda x: (KINDS.index(x["kind"]), x["name"]))
    joiners = [x for x in users if x.get("new")]
    return {"id": model_id, "name": m["name"], "org": m["org"], "icon": m["icon"], "about": m["about"], "naming": naming,
            "chart": chart, "groups": [{**x, "count": len(x["members"])} for x in glist], "users": users, "joiners": len(joiners),
            "users_csv": users_csv(users), "groups_csv": groups_csv(glist), "new_users_csv": users_csv(joiners) if joiners else "",
            "build_sh": BUILD_SH, "teardown_sh": TEARDOWN_SH, "manage_sh": MANAGE_SH, "tasks": TASKS}


def _person(u, first, last, dname, code, team, title, mgr, g):
    return {"username": u, "first": first, "last": last, "dept": dname, "dept_code": code, "team": team,
            "title": title, "manager": mgr, "groups": list(dict.fromkeys(g))}


def _expand(direct, groups):
    """Direct groups plus every group they are nested in, all the way up (AD would do this for you)."""
    out, todo = [], list(direct)
    while todo:
        g = todo.pop(0)
        if g in out:
            continue
        out.append(g)
        todo += groups[g]["member_of"]
    return out


def _csv_cell(s):
    """Plain CSV cells: the Bash script reads with IFS=, so commas and quotes are left out."""
    return re.sub(r'[,"\n\r]+', " ", str(s)).strip()


def users_csv(users):
    rows = ["username,first,last,department,team,title,groups"]
    for u in users:
        rows.append(",".join(_csv_cell(x) for x in (u["username"], u["first"], u["last"], u["dept_code"], u["team"], u["title"], ";".join(u["groups"]))))
    return "\n".join(rows) + "\n"


def groups_csv(glist):
    rows = ["group,kind,description,member_of"]
    rows += [",".join(_csv_cell(x) for x in (g["name"], g["kind"], g["about"], ";".join(g.get("member_of", [])))) for g in glist]
    return "\n".join(rows) + "\n"


def catalogue():
    return {"models": [{"id": k, "name": v["name"], "org": v["org"], "icon": v["icon"], "about": v["about"],
                        "people": sum(n for _, _, t in v["depts"] for _, n, _ in t), "departments": len(v["depts"])}
                       for k, v in MODELS.items()],
            "naming": NAMING, "max_extra": MAX_EXTRA, "tasks": TASKS}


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
while IFS=, read -r group kind about member_of; do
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

# 5. ACLs (AGDLP): r_<dept>_modify can write, r_<dept>_read can read; r_shared_rw writes shared
#    The d: entries are default ACLs, so new files and folders inside get them too.
if command -v setfacl > /dev/null; then
  for d in "$ORG"/*/; do
    dept="$(basename "$d")"
    [ "$dept" = "shared" ] && continue
    getent group "r_${dept}_modify" > /dev/null || continue
    run setfacl -R -m g:"r_${dept}_modify":rwX -m d:g:"r_${dept}_modify":rwX \
                   -m g:"r_${dept}_read":rX   -m d:g:"r_${dept}_read":rX "$d"
  done
  run setfacl -m g:r_shared_rw:rwx -m d:g:r_shared_rw:rwx "$ORG/shared"
else
  log "WARN setfacl not found: sudo apt install acl, then run again for the manager access"
fi

# 6. Remember the nesting (AGDLP) so manage_org.sh can keep it true later ------
if [ "$DRY" = "no" ]; then
  : > "$ORG/.nesting"; chmod 600 "$ORG/.nesting"
  tail -n +2 "$GROUPS_CSV" | while IFS=, read -r group kind about member_of; do
    for parent in ${member_of//;/ }; do echo "$group $parent" >> "$ORG/.nesting"; done
  done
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
for s in $(getent group svc_accounts | cut -d: -f4 | tr ',' ' '); do userdel "$s" && echo "removed service account $s"; done
getent group svc_accounts > /dev/null && groupdel svc_accounts
rm -f /etc/cron.d/deezai-org /etc/sudoers.d/org_delegate_* /usr/local/sbin/manage_org.sh
for f in /etc/security/time.conf /etc/security/access.conf /etc/security/pwquality.conf /etc/security/faillock.conf; do
  [ -f "$f" ] && sed -i '/^# deezai-org .* begin$/,/^# deezai-org .* end$/d' "$f"
done
rm -rf /org /etc/deezai-org /root/org_first_passwords.csv /root/org_leavers.csv
echo "Backups in /var/backups/org were kept: delete them yourself when you are sure."
echo "$(date '+%F %T') DONE teardown_org" | tee -a /var/log/build_org.log
'''


# Part E: the day-to-day of a directory. Each manage_org.sh command next to what an AD admin would use.
TASKS = [
    {"cmd": "add-user", "args": "First Last dept \"Team\" \"Job title\"", "ad": "New-ADUser, Add-ADGroupMember", "what": "A joiner: makes the username from your rule, puts them in their department, team and all-staff groups (and every group those are nested in), a random first password they must change."},
    {"cmd": "add-users", "args": "new_users.csv", "ad": "Import-Csv | New-ADUser", "what": "Many joiners at once from a CSV in the same columns as users.csv (use the Grow button above)."},
    {"cmd": "move", "args": "user dept \"Team\" [\"New title\"]", "ad": "Move-ADObject, Set-ADUser, group changes", "what": "A mover: leaves the old department, team and their groups, joins the new ones; manager rights are removed."},
    {"cmd": "promote", "args": "user", "ad": "Add-ADGroupMember (manager groups)", "what": "Makes someone the manager of their department: manager groups, read on every department, shared write, VPN."},
    {"cmd": "leave", "args": "user", "ad": "Disable-ADAccount, move to a Leavers OU", "what": "A leaver: locks and expires the account, no login shell, removes every group (saved so it can be undone) and archives the home folder."},
    {"cmd": "return", "args": "user", "ad": "Enable-ADAccount", "what": "Undo a leaver: groups back, unlocked, new first password."},
    {"cmd": "delete", "args": "user", "ad": "Remove-ADUser", "what": "Removes a leaver for good, after the usual 30 to 90 days. Only works on leavers and asks you to type YES."},
    {"cmd": "reset-password", "args": "user", "ad": "Set-ADAccountPassword -Reset; must change at next logon", "what": "New random first password, kept root-only; they must change it at login."},
    {"cmd": "unlock", "args": "user", "ad": "Unlock-ADAccount", "what": "Clears a lock and failed-login count."},
    {"cmd": "add-dept", "args": "code \"Department name\"", "ad": "New-ADOrganizationalUnit + groups + share", "what": "A new department: g_code, g_code_mgr, r_code_read, r_code_modify, folder /org/code with AGDLP ACLs."},
    {"cmd": "add-team", "args": "dept \"Team name\"", "ad": "New-ADGroup + sub-folder", "what": "A new team group and its own folder inside the department."},
    {"cmd": "add-group", "args": "name kind \"Description\" [parent;parent]", "ad": "New-ADGroup", "what": "Any group: role, access, application, resource. Optional parents to nest it in."},
    {"cmd": "add-member", "args": "group user [user ...]", "ad": "Add-ADGroupMember", "what": "Puts people in a group, and in every group it is nested in."},
    {"cmd": "remove-member", "args": "group user", "ad": "Remove-ADGroupMember", "what": "Takes someone out of a group."},
    {"cmd": "nest", "args": "child parent", "ad": "Add-ADGroupMember parent child (group in a group)", "what": "Records that child is inside parent and copies the child's members across (Linux groups cannot hold groups)."},
    {"cmd": "sync-nesting", "args": "", "ad": "(automatic in AD)", "what": "Makes every recorded nesting true again after changes."},
    {"cmd": "add-service", "args": "svc_name \"Description\"", "ad": "New-ADServiceAccount / gMSA", "what": "A service account with no home and no login, in svc_accounts."},
    {"cmd": "restrict-hours", "args": "group Wk0800-1800 | clear", "ad": "Logon Hours", "what": "That group can only log in at those times (pam_time). Re-applied nightly as members change."},
    {"cmd": "deny-remote", "args": "group  (allow-remote to undo)", "ad": "Log On To / Deny log on through Remote Desktop", "what": "No SSH for that group, local login only (pam_access). Good for students and shared accounts."},
    {"cmd": "expire", "args": "user 2027-07-31 | never", "ad": "Set-ADAccountExpiration", "what": "Contractors and temporary staff stop working on that date by themselves."},
    {"cmd": "password-policy", "args": "", "ad": "Default Domain Policy (password and lockout)", "what": "90-day passwords, 12+ characters of 3 kinds, lock for 15 minutes after 5 wrong tries."},
    {"cmd": "delegate", "args": "group  (undelegate to undo)", "ad": "Delegate Control (reset passwords)", "what": "Lets a group such as the service desk reset passwords and unlock accounts through sudo, never root or system accounts."},
    {"cmd": "restrictions", "args": "", "ad": "RSoP / gpresult", "what": "Every restriction in force: hours, remote, delegation, password policy, end dates."},
    {"cmd": "backup", "args": "", "ad": "Windows Server Backup (System State)", "what": "Accounts with password hashes, groups and members, /org and homes with ACLs, settings; a SHA-256 checksum; keeps 14."},
    {"cmd": "test-restore", "args": "[backup file]", "ad": "Restore to an isolated test server", "what": "Restores into a scratch folder and checks checksum, accounts, hashes, groups, setgid folders, ACLs and age. Live system untouched."},
    {"cmd": "restore", "args": "[backup file] [--yes]", "ad": "Authoritative restore (DSRM)", "what": "Takes a safety backup, then puts back accounts, hashes, groups, memberships, files with ACLs and settings."},
    {"cmd": "install", "args": "", "ad": "(one-off)", "what": "Copies the script to /usr/local/sbin and the CSVs to /etc/deezai-org so cron and delegation can use them."},
    {"cmd": "schedule", "args": "(unschedule to undo)", "ad": "Task Scheduler", "what": "cron: nesting and restrictions 01:00, backup 01:30, test restore Sundays 03:00, report weekdays 07:00, audit Mondays."},
    {"cmd": "who", "args": "user", "ad": "Get-ADUser -Properties *", "what": "One person: their CSV row, groups, password ages and whether they are locked."},
    {"cmd": "report", "args": "", "ad": "Get-ADUser / Get-ADGroupMember reports", "what": "Head count by department, leavers, empty groups, people on the system but not in the CSV and the other way round, passwords not yet changed."},
    {"cmd": "audit", "args": "", "ad": "Privileged group review (Domain Admins)", "what": "Who has sudo, who is in g_it_admins and g_managers, and service accounts that can log in."},
]

MANAGE_SH = r"""#!/bin/bash
# manage_org.sh - day-to-day Active Directory-style admin for the organisation build_org.sh made
# (DeezAI Bash tutorial, Part E: joiners, movers, leavers, groups and reports)
# Run:   sudo ./manage_org.sh help
#        sudo ./manage_org.sh --dry-run add-user Ada Lovelace it "Service desk" "Service desk analyst"
# Keeps users.csv and groups.csv (in this folder, or USERS_CSV= / GROUPS_CSV=) up to date as it goes.
# Practice VM only.
set -u

DRY="no"; [ "${1:-}" = "--dry-run" ] && { DRY="yes"; shift; }
CMD="${1:-help}"; [ $# -gt 0 ] && shift
ETC="/etc/deezai-org"                                # after "install", the CSV files live here (cron uses them)
if [ -f "$ETC/users.csv" ]; then DEF_U="$ETC/users.csv"; DEF_G="$ETC/groups.csv"; else DEF_U="users.csv"; DEF_G="groups.csv"; fi
USERS_CSV="${USERS_CSV:-$DEF_U}"; GROUPS_CSV="${GROUPS_CSV:-$DEF_G}"
NAMING="${NAMING:-first.last}"                        # first.last, flast or firstl: the same rule as the page
ORG="/org"; LOG="/var/log/build_org.log"; PASSFILE="/root/org_first_passwords.csv"
LEAVERS="/root/org_leavers.csv"; NEST="$ORG/.nesting"; ARCHIVE="$ORG/.archive"
BACKUPS="${BACKUPS:-/var/backups/org}"; KEEP="${KEEP:-14}"  # nightly backups kept for 14 days
SBIN="/usr/local/sbin/manage_org.sh"; CRON="/etc/cron.d/deezai-org"

log()  { if [ "$DRY" = "yes" ]; then echo "(dry run, nothing changed) $1"; else echo "$(date '+%F %T') $1" | tee -a "$LOG"; fi; }
run()  { if [ "$DRY" = "yes" ]; then echo "  would run: $*"; else "$@"; fi; }
die()  { echo "Error: $1" >&2; exit 1; }
clean(){ printf '%s' "$1" | tr -d ',"\r\n'; }           # CSV cells: no commas or quotes
slug() { printf '%s' "$1" | tr 'A-Z' 'a-z' | tr -cd 'a-z0-9'; }
valid(){ [[ "$1" =~ ^[a-z_][a-z0-9_.-]{0,31}$ ]] || die "'$1' is not a valid name (a-z 0-9 . _ -, up to 32, starting with a letter)"; }
team_group() { echo "g_${1}_$(slug "$2")" | cut -c1-32; }
team_dir()   { printf '%s' "$1" | tr 'A-Z ' 'a-z-'; }
is_user()  { id "$1" &> /dev/null; }
is_group() { getent group "$1" > /dev/null; }
is_locked(){ passwd -S "$1" 2> /dev/null | awk '$2=="L"{f=1} END{exit !f}'; }
leavers()  { tail -n +2 "$LEAVERS" 2> /dev/null | cut -d, -f1 | sort -u | while read -r x; do is_user "$x" && is_locked "$x" && echo "$x"; done; }
need_user()  { is_user "$1"  || die "no user called $1"; }
need_group() { is_group "$1" || die "no group called $1 (add it first: add-group, add-team or add-dept)"; }
members()  { getent group "$1" | cut -d: -f4 | tr ',' ' '; }

# CSV helpers ------------------------------------------------------------------
csv_add() {                                          # file line
  grep -q "^${2%%,*}," "$1" 2> /dev/null && return
  if [ "$DRY" = "yes" ]; then echo "  would add to $1: $2"; else echo "$2" >> "$1"; fi
}
csv_get() { grep -m1 "^$2," "$1" 2> /dev/null; }      # file key -> the row
csv_set() {                                          # file key newline (empty newline deletes the row)
  [ -f "$1" ] || return 0
  if [ "$DRY" = "yes" ]; then echo "  would update $2 in $1"; return; fi
  local tmp; tmp="$(mktemp)"
  awk -F, -v k="$2" -v line="$3" '$1==k { if (line != "") print line; next } { print }' "$1" > "$tmp" && cat "$tmp" > "$1"; rm -f "$tmp"
}
csv_groups() {                                       # keep the groups column of users.csv true
  local u="$1" row; row="$(csv_get "$USERS_CSV" "$u")" || return 0
  local g; g="$(id -nG "$u" 2> /dev/null | tr ' ' '\n' | grep -vx "$u" | paste -sd';')"
  csv_set "$USERS_CSV" "$u" "$(echo "$row" | cut -d, -f1-6),$g"
}

# Nesting (AGDLP). AD lets a group sit inside a group; Linux does not, so the
# nesting is written down in /org/.nesting and members are copied up the chain.
parents_of() { [ -f "$NEST" ] && awk -v c="$1" '$1==c {print $2}' "$NEST"; }
add_with_parents() {                                 # user group: join group and everything above it
  local u="$1" g="$2" p seen=" "
  local todo=("$g")
  while [ ${#todo[@]} -gt 0 ]; do
    g="${todo[0]}"; todo=("${todo[@]:1}")
    [[ "$seen" == *" $g "* ]] && continue; seen="$seen$g "
    is_group "$g" || { [ "$DRY" = "yes" ] || continue; }
    run usermod -aG "$g" "$u"
    for p in $(parents_of "$g"); do todo+=("$p"); done
  done
}
sync_nesting() {
  [ -f "$NEST" ] || { echo "No nesting recorded yet."; return; }
  local child parent u n=0
  for _ in 1 2 3 4; do                               # a few passes reach nesting several levels deep
    while read -r child parent; do
      for u in $(members "$child"); do
        id -nG "$u" | tr ' ' '\n' | grep -qx "$parent" || { run usermod -aG "$parent" "$u"; n=$((n + 1)); }
      done
    done < "$NEST"
  done
  log "OK sync-nesting: $n memberships added"
}

not_system() {                                       # never touch root or system accounts
  local n; n="$(id -u "$1" 2> /dev/null)" || die "no user called $1"
  [ "$n" -ge 1000 ] || die "$1 is a system account: not managed here"
}
block() {                                            # file tag body: our lines live between two markers
  local f="$1" tag="$2" body="$3" tmp
  if [ "$DRY" = "yes" ]; then echo "  would write the $tag lines in $f:"; [ -n "$body" ] && printf '%s\n' "$body" | sed 's/^/    /'; return; fi
  touch "$f"; tmp="$(mktemp)"
  awk -v b="# deezai-org $tag begin" -v e="# deezai-org $tag end" '$0==b{skip=1;next} $0==e{skip=0;next} !skip' "$f" > "$tmp"
  [ -n "$body" ] && printf '%s\n%s\n%s\n' "# deezai-org $tag begin" "$body" "# deezai-org $tag end" >> "$tmp"
  cat "$tmp" > "$f"; rm -f "$tmp"
}
pam_on() {                                           # module service...: make PAM check it
  local m="$1" p; shift
  for p in "$@"; do [ -f "/etc/pam.d/$p" ] || continue
    grep -qE "^account[[:space:]]+required[[:space:]]+$m" "/etc/pam.d/$p" || run sed -i "1a account required $m" "/etc/pam.d/$p"
  done
}
rules() { [ -f "$ETC/$1" ] && cat "$ETC/$1"; }      # saved restriction rules
rule_set() {                                         # file key value ("" removes)
  [ "$DRY" = "yes" ] && { echo "  would save rule $2 $3 in $ETC/$1"; return; }
  mkdir -p "$ETC"; chmod 700 "$ETC"; touch "$ETC/$1"
  local tmp; tmp="$(mktemp)"; awk -v k="$2" '$1!=k' "$ETC/$1" > "$tmp"; [ -n "$3" ] && echo "$2 $3" >> "$tmp"; cat "$tmp" > "$ETC/$1"; rm -f "$tmp"
}
apply_hours() {                                      # pam_time works per user, so each rule is expanded to its members
  local body="" g t u
  while read -r g t; do [ -n "$g" ] || continue
    for u in $(members "$g"); do body="${body}login;*;$u;$t"$'\n'"sshd;*;$u;$t"$'\n'; done
  done < <(rules hours)
  block /etc/security/time.conf hours "${body%$'\n'}"
}
apply_remote() {                                     # pam_access understands (group) itself
  local body="" g x
  while read -r g x; do [ -n "$g" ] && body="${body}-:($g):ALL EXCEPT LOCAL"$'\n'; done < <(rules noremote)
  block /etc/security/access.conf remote "${body%$'\n'}"
}
latest() { ls -1t "$BACKUPS"/org-*.tar.gz 2> /dev/null | head -1; }
checksum_ok() { (cd "$(dirname "$1")" && sha256sum -c "$(basename "$1").sha256" > /dev/null 2>&1); }
org_users() { tail -n +2 "$USERS_CSV" | cut -d, -f1; members svc_accounts; }
org_groups() { tail -n +2 "$GROUPS_CSV" | cut -d, -f1; echo svc_accounts; }

new_password() {                                     # user: random first password, must change at login
  local pw; pw="$(openssl rand -base64 12)"
  if [ "$DRY" = "yes" ]; then echo "  would set a random first password for $1"; return; fi
  [ -f "$PASSFILE" ] || echo "username,first_password" > "$PASSFILE"; chmod 600 "$PASSFILE"
  echo "$1:$pw" | chpasswd; chage -d 0 "$1"
  echo "$1,$pw" >> "$PASSFILE"
}

make_username() {                                    # first last -> a free username
  local f l base u k=2; f="$(slug "$1")"; l="$(slug "$2")"
  case "$NAMING" in flast) base="${f:0:1}$l" ;; firstl) base="$f${l:0:2}" ;; *) base="$f.$l" ;; esac
  base="${base:0:28}"; u="$base"
  while is_user "$u" || grep -q "^$u," "$USERS_CSV" 2> /dev/null; do u="$base$k"; k=$((k + 1)); done
  echo "$u"
}

joiner() {                                           # user first last dept team title groups(;)
  local u="$1" first="$2" last="$3" dept="$4" team="$5" title="$6" groups="$7" g
  valid "$u"
  if is_user "$u"; then echo "  $u already exists: skipped"; return 1; fi
  for g in ${groups//;/ }; do
    is_group "$g" || { [ "$DRY" = "yes" ] && echo "  note: group $g does not exist yet" || die "group $g does not exist (add-dept / add-team first)"; }
  done
  run useradd -m -s /bin/bash -c "$first $last, $title" "$u"
  for g in ${groups//;/ }; do add_with_parents "$u" "$g"; done
  new_password "$u"
  csv_add "$USERS_CSV" "$u,$first,$last,$dept,$team,$title,$groups"
  [ "$DRY" = "no" ] && csv_groups "$u"
  log "JOINER $u ($first $last, $title, $dept / $team)"
}

usage() {
  sed -n '/^# Commands/,/^# End/p' "$0" | sed 's/^# \{0,1\}//' | sed '1d;$d'
}
# Commands
#   add-user First Last dept "Team" "Job title"   a joiner (username from NAMING)
#   add-users new_users.csv                       many joiners from a CSV
#   move user dept "Team" ["New title"]           a mover
#   promote user                                  make them their department's manager
#   leave user | return user | delete user [--yes] leaver, undo, remove for good
#   reset-password user | unlock user
#   add-dept code "Name" | add-team dept "Team"
#   add-group name kind "Description" [parent;parent]
#   add-member group user [user...] | remove-member group user
#   nest child parent | sync-nesting
#   add-service svc_name "Description"
#   who user | report | audit
# Access restrictions (AD: logon hours, logon workstations, account expiry, password policy, delegation)
#   restrict-hours group Wk0800-1800 | restrict-hours group clear
#   deny-remote group | allow-remote group         no SSH for that group, local login only
#   expire user 2027-07-31 | expire user never     contractors and temporary staff
#   password-policy                                90-day passwords, 12+ characters, lock after 5 tries
#   delegate group | undelegate group              let a group reset passwords and unlock (sudo)
#   restrictions                                   show every rule in force
# Backups (run them, then prove they restore)
#   backup                                         accounts, groups, /org with ACLs, settings; checksum; keeps KEEP=14
#   test-restore [file]                            restore into a scratch folder and check it, live system untouched
#   restore [file] [--yes]                         put a backup back (takes a safety backup first)
#   backups                                        list them
# Automation
#   install                                        copy this script to /usr/local/sbin and the CSVs to /etc/deezai-org
#   schedule | unschedule                          nightly backup, weekly test restore, daily report (cron)
#   refresh-restrictions                           re-apply logon hours to current group members
#   Put --dry-run first to only show what would happen.
# End

[ "$CMD" = "help" ] || [ "$CMD" = "-h" ] || [ "$CMD" = "--help" ] && { usage; exit 0; }
[ "$EUID" -eq 0 ] || die "please run with sudo"
[ -f "$USERS_CSV" ] && sed -i 's/\r$//' "$USERS_CSV"
[ -f "$GROUPS_CSV" ] && sed -i 's/\r$//' "$GROUPS_CSV"

case "$CMD" in
  add-user)
    [ $# -ge 5 ] || die 'usage: add-user First Last dept "Team" "Job title"'
    first="$(clean "$1")"; last="$(clean "$2")"; dept="$(slug "$3")"; team="$(clean "$4")"; title="$(clean "$5")"
    need_group "g_$dept"; tg="$(team_group "$dept" "$team")"; need_group "$tg"
    groups="g_$dept;$tg"; [ "$title" = "Student" ] || groups="$groups;g_all_staff"
    joiner "$(make_username "$first" "$last")" "$first" "$last" "$dept" "$team" "$title" "$groups"
    ;;
  add-users)
    f="${1:-new_users.csv}"; [ -f "$f" ] || die "missing $f"; sed -i 's/\r$//' "$f"; n=0
    while IFS=, read -r u first last dept team title groups; do
      [ "$u" = "username" ] && continue
      joiner "$u" "$first" "$last" "$dept" "$team" "$title" "$groups" && n=$((n + 1))
    done < "$f"
    log "OK add-users: $n joiners from $f"
    ;;
  move)
    [ $# -ge 3 ] || die 'usage: move user dept "Team" ["New title"]'
    u="$1"; need_user "$u"; not_system "$u"; dept="$(slug "$2")"; team="$(clean "$3")"
    need_group "g_$dept"; tg="$(team_group "$dept" "$team")"; need_group "$tg"
    row="$(csv_get "$USERS_CSV" "$u")" || die "$u is not in $USERS_CSV"
    old="$(echo "$row" | cut -d, -f4)"; title="${4:-$(echo "$row" | cut -d, -f6)}"
    drop="$(id -nG "$u" | tr ' ' '\n' | grep -E "^(g_${old}(_|$)|r_|app_)")"          # old department, its resources and apps
    [ "$old" = "it" ] && drop="$drop g_it_admins sudo"
    for g in $drop g_managers g_remote_vpn; do
      id -nG "$u" | tr ' ' '\n' | grep -qx "$g" && run gpasswd -d "$u" "$g" > /dev/null
    done
    for g in "g_$dept" "$tg"; do add_with_parents "$u" "$g"; done
    csv_set "$USERS_CSV" "$u" "$(echo "$row" | cut -d, -f1-3),$dept,$team,$(clean "$title"),"
    [ "$DRY" = "no" ] && csv_groups "$u"
    log "MOVER $u: $old -> $dept / $team"
    ;;
  promote)
    u="${1:-}"; need_user "$u"; not_system "$u"; row="$(csv_get "$USERS_CSV" "$u")" || die "$u is not in $USERS_CSV"
    dept="$(echo "$row" | cut -d, -f4)"
    for g in "g_${dept}_mgr" g_managers r_shared_rw g_remote_vpn; do add_with_parents "$u" "$g"; done
    [ "$DRY" = "no" ] && csv_groups "$u"
    log "PROMOTE $u: manager of $dept"
    ;;
  leave)
    u="${1:-}"; need_user "$u"; not_system "$u"
    groups="$(id -nG "$u" | tr ' ' '\n' | grep -vx "$u" | paste -sd';')"
    if [ "$DRY" = "no" ]; then
      [ -f "$LEAVERS" ] || echo "username,left,groups" > "$LEAVERS"; chmod 600 "$LEAVERS"
      echo "$u,$(date +%F),$groups" >> "$LEAVERS"
    fi
    run usermod -G "" "$u"                           # out of every group
    run usermod -L "$u"                              # lock the password
    run chage -E 0 "$u"                              # account expired
    run usermod -s /usr/sbin/nologin "$u"            # no login shell
    run pkill -KILL -u "$u" 2> /dev/null             # end any running sessions
    home="$(getent passwd "$u" | cut -d: -f6)"
    run mkdir -p "$ARCHIVE"; run chmod 700 "$ARCHIVE"
    [ -d "$home" ] && run tar -czf "$ARCHIVE/$u-$(date +%F).tar.gz" -C "$(dirname "$home")" "$(basename "$home")"
    row="$(csv_get "$USERS_CSV" "$u")" && csv_set "$USERS_CSV" "$u" "$(echo "$row" | cut -d, -f1-5),Left $(date +%F) - $(echo "$row" | cut -d, -f6),"
    log "LEAVER $u (groups saved in $LEAVERS; home archived in $ARCHIVE)"
    ;;
  return)
    u="${1:-}"; need_user "$u"; not_system "$u"; groups="$(grep "^$u," "$LEAVERS" 2> /dev/null | tail -1 | cut -d, -f3)"
    [ -n "$groups" ] || die "$u is not in $LEAVERS"
    run usermod -U "$u"; run chage -E -1 "$u"; run usermod -s /bin/bash "$u"
    run usermod -aG "${groups//;/,}" "$u"
    new_password "$u"
    row="$(csv_get "$USERS_CSV" "$u")" && csv_set "$USERS_CSV" "$u" "$(echo "$row" | cut -d, -f1-5),$(echo "$row" | cut -d, -f6 | sed 's/^Left [0-9-]* - //'),$groups"
    log "RETURNER $u"
    ;;
  delete)
    u="${1:-}"; need_user "$u"; not_system "$u"
    grep -q "^$u," "$LEAVERS" 2> /dev/null || die "$u is not a leaver: run leave first (AD admins disable before they delete)"
    is_locked "$u" || die "$u has returned (not locked): nothing deleted"
    if [ "$DRY" = "no" ] && [ "${2:-}" != "--yes" ]; then read -r -p "Delete $u and their home folder for good? Type YES: " ok; [ "$ok" = "YES" ] || die "stopped, nothing changed"; fi
    run userdel -r "$u" 2> /dev/null; csv_set "$USERS_CSV" "$u" ""
    log "DELETED $u (archive kept in $ARCHIVE)"
    ;;
  reset-password) u="${1:-}"; need_user "$u"; not_system "$u"; new_password "$u"; log "RESET password for $u (must change at next login)" ;;
  unlock)
    u="${1:-}"; need_user "$u"; not_system "$u"; run usermod -U "$u"
    command -v faillock > /dev/null && run faillock --user "$u" --reset
    log "UNLOCK $u"
    ;;
  add-dept)
    [ $# -ge 2 ] || die 'usage: add-dept code "Department name"'
    code="$(slug "$1")"; name="$(clean "$2")"; valid "g_$code"
    for g in "r_${code}_modify" "r_${code}_read" "g_$code" "g_${code}_mgr"; do is_group "$g" || run groupadd "$g"; done
    csv_add "$GROUPS_CSV" "r_${code}_modify,resource,Read and write /org/$code,"
    csv_add "$GROUPS_CSV" "r_${code}_read,resource,Read /org/$code,"
    csv_add "$GROUPS_CSV" "g_$code,department,Everyone in $name,r_${code}_modify"
    csv_add "$GROUPS_CSV" "g_${code}_mgr,role,Manager(s) of $name,"
    if [ "$DRY" = "no" ]; then touch "$NEST"; chmod 600 "$NEST"
      grep -qx "g_$code r_${code}_modify" "$NEST" || echo "g_$code r_${code}_modify" >> "$NEST"
      grep -qx "g_managers r_${code}_read" "$NEST" || echo "g_managers r_${code}_read" >> "$NEST"; fi
    run mkdir -p "$ORG/$code"; run chown root:"g_$code" "$ORG/$code"; run chmod 2770 "$ORG/$code"
    command -v setfacl > /dev/null && run setfacl -m g:"r_${code}_modify":rwX -m d:g:"r_${code}_modify":rwX -m g:"r_${code}_read":rX -m d:g:"r_${code}_read":rX "$ORG/$code"
    sync_nesting
    log "NEW DEPARTMENT $code ($name)"
    ;;
  add-team)
    [ $# -ge 2 ] || die 'usage: add-team dept "Team name"'
    dept="$(slug "$1")"; team="$(clean "$2")"; need_group "g_$dept"; tg="$(team_group "$dept" "$team")"; valid "$tg"
    is_group "$tg" || run groupadd "$tg"
    csv_add "$GROUPS_CSV" "$tg,team,$team in $dept,"
    d="$ORG/$dept/$(team_dir "$team")"; run mkdir -p "$d"; run chown root:"$tg" "$d"; run chmod 2770 "$d"
    log "NEW TEAM $tg ($d)"
    ;;
  add-group)
    [ $# -ge 3 ] || die 'usage: add-group name kind "Description" [parent;parent]'
    g="$1"; valid "$g"; kind="$(slug "$2")"; about="$(clean "$3")"; parents="${4:-}"
    case "$kind" in organisation|role|access|application|resource|department|team) ;; *) die "kind must be organisation, role, access, application, resource, department or team" ;; esac
    is_group "$g" || run groupadd "$g"
    csv_add "$GROUPS_CSV" "$g,$kind,$about,$parents"
    for p in ${parents//;/ }; do need_group "$p"; [ "$DRY" = "no" ] && { touch "$NEST"; grep -qx "$g $p" "$NEST" || echo "$g $p" >> "$NEST"; }; done
    log "NEW GROUP $g ($kind)"
    ;;
  add-member)
    [ $# -ge 2 ] || die "usage: add-member group user [user...]"
    g="$1"; shift; need_group "$g"
    for u in "$@"; do need_user "$u"; add_with_parents "$u" "$g"; [ "$DRY" = "no" ] && csv_groups "$u"; log "ADD $u -> $g"; done
    ;;
  remove-member)
    [ $# -ge 2 ] || die "usage: remove-member group user"
    g="$1"; u="$2"; need_group "$g"; need_user "$u"
    run gpasswd -d "$u" "$g" > /dev/null; [ "$DRY" = "no" ] && csv_groups "$u"
    log "REMOVE $u from $g (groups it was nested in stay: check with who $u)"
    ;;
  nest)
    [ $# -ge 2 ] || die "usage: nest child parent"
    need_group "$1"; need_group "$2"
    if [ "$DRY" = "no" ]; then touch "$NEST"; chmod 600 "$NEST"; grep -qx "$1 $2" "$NEST" || echo "$1 $2" >> "$NEST"; fi
    sync_nesting; log "NEST $1 inside $2"
    ;;
  sync-nesting) sync_nesting ;;
  add-service)
    [ $# -ge 2 ] || die 'usage: add-service svc_name "Description"'
    s="$1"; valid "$s"; [[ "$s" == svc_* ]] || die "service accounts start with svc_"
    is_group svc_accounts || run groupadd svc_accounts
    is_user "$s" && die "$s already exists"
    run useradd -r -M -d /nonexistent -s /usr/sbin/nologin -c "$(clean "$2")" -G svc_accounts "$s"
    log "SERVICE ACCOUNT $s (no home, no login)"
    ;;
  who)
    u="${1:-}"; need_user "$u"
    echo "CSV:      $(csv_get "$USERS_CSV" "$u" || echo 'not in the CSV')"
    echo "Groups:   $(id -nG "$u")"
    echo "Status:   $(passwd -S "$u" 2> /dev/null | awk '{print ($2=="L"?"locked":"active")}')"
    chage -l "$u" | sed -n '1,4p' | sed 's/^/          /'
    ;;
  report)
    echo "== People by department"
    for g in $(tail -n +2 "$GROUPS_CSV" | awk -F, '$2=="department"{print $1}'); do
      printf '  %-14s %3s\n' "$g" "$(members "$g" | wc -w)"
    done
    echo "== Leavers (locked)"
    for x in $(leavers); do echo "  $x  left $(grep "^$x," "$LEAVERS" | tail -1 | cut -d, -f2)"; done
    echo "== Empty groups"
    for g in $(tail -n +2 "$GROUPS_CSV" | cut -d, -f1); do is_group "$g" && [ -z "$(members "$g")" ] && echo "  $g"; done
    echo "== On the system but not in $USERS_CSV"
    for u in $(members g_all_staff) $(getent group | awk -F: '$1 ~ /^g_stu$/ {gsub(","," ",$4); print $4}'); do
      grep -q "^$u," "$USERS_CSV" || echo "  $u"; done | sort -u
    echo "== In $USERS_CSV but not on the system"
    tail -n +2 "$USERS_CSV" | cut -d, -f1 | while read -r u; do is_user "$u" || echo "  $u"; done
    echo "== Must still change their first password"
    tail -n +2 "$USERS_CSV" | cut -d, -f1 | while read -r u; do
      is_user "$u" && chage -l "$u" | grep -q "password must be changed" && echo "  $u"; done
    true
    ;;
  audit)
    echo "== sudo (admin rights):        $(members sudo)"
    echo "== g_it_admins:                $(members g_it_admins)"
    echo "== g_managers:                 $(members g_managers)"
    echo "== g_remote_vpn:               $(members g_remote_vpn)"
    echo "== Service accounts that can log in (should be none):"
    for s in $(members svc_accounts); do getent passwd "$s" | grep -qE 'nologin|false' || echo "  $s"; done
    echo "== Leavers still in any group (should be none):"
    for u in $(leavers); do [ -n "$(id -nG "$u" | tr ' ' '\n' | grep -vx "$u")" ] && echo "  $u"; done
    true
    ;;
  restrict-hours)
    [ $# -ge 2 ] || die 'usage: restrict-hours group Wk0800-1800  (Mo Tu We Th Fr Sa Su, Wk weekdays, Wd weekend, Al every day) or: clear'
    g="$1"; need_group "$g"; t="$2"
    if [ "$t" = "clear" ]; then rule_set hours "$g" ""; apply_hours; log "HOURS cleared for $g"; exit 0; fi
    [[ "$t" =~ ^(Mo|Tu|We|Th|Fr|Sa|Su|Wk|Wd|Al)+[0-2][0-9][0-5][0-9]-[0-2][0-9][0-5][0-9]$ ]] || die "times look like Wk0800-1800 or MoTuWe0900-1700"
    rule_set hours "$g" "$t"; apply_hours; pam_on pam_time.so sshd login
    log "HOURS $g may log in $t only (AD: Logon Hours)"
    ;;
  refresh-restrictions) apply_hours; apply_remote; log "OK restrictions re-applied to current members" ;;
  deny-remote|allow-remote)
    g="${1:-}"; need_group "$g"
    if [ "$CMD" = "deny-remote" ]; then rule_set noremote "$g" "yes"; else rule_set noremote "$g" ""; fi
    apply_remote; pam_on pam_access.so sshd
    log "REMOTE $([ "$CMD" = deny-remote ] && echo blocked || echo allowed) for $g (AD: Log On To / deny logon through RDP)"
    ;;
  expire)
    [ $# -ge 2 ] || die "usage: expire user 2027-07-31 | expire user never"
    u="$1"; need_user "$u"; not_system "$u"
    if [ "$2" = "never" ]; then run chage -E -1 "$u"
    else [[ "$2" =~ ^20[0-9]{2}-[01][0-9]-[0-3][0-9]$ ]] || die "date like 2027-07-31"; run chage -E "$2" "$u"; fi
    log "EXPIRE $u: $2 (AD: Account expires)"
    ;;
  password-policy)
    # AD Default Domain Policy: max age 90, min age 1, warn 14, length 12, lockout 5 tries for 15 minutes
    run sed -i -E 's/^#?PASS_MAX_DAYS.*/PASS_MAX_DAYS\t90/; s/^#?PASS_MIN_DAYS.*/PASS_MIN_DAYS\t1/; s/^#?PASS_WARN_AGE.*/PASS_WARN_AGE\t14/' /etc/login.defs
    if [ -f /etc/security/pwquality.conf ]; then
      block /etc/security/pwquality.conf policy "minlen = 12"$'\n'"minclass = 3"$'\n'"dictcheck = 1"
    else echo "  note: sudo apt install libpam-pwquality for the length rule"; fi
    if [ -f /etc/security/faillock.conf ]; then
      block /etc/security/faillock.conf policy "deny = 5"$'\n'"unlock_time = 900"$'\n'"fail_interval = 900"
    else echo "  note: faillock (lock after 5 wrong passwords) needs pam_faillock in /etc/pam.d/common-auth"; fi
    n=0; for u in $(tail -n +2 "$USERS_CSV" | cut -d, -f1); do is_user "$u" && { run chage -M 90 -m 1 -W 14 "$u"; n=$((n + 1)); }; done
    log "POLICY passwords: 90 days, 12+ characters, 3 kinds, lock after 5 tries for 15 min; applied to $n people"
    ;;
  delegate|undelegate)
    g="${1:-}"; need_group "$g"; f="/etc/sudoers.d/org_delegate_$g"
    if [ "$CMD" = "undelegate" ]; then run rm -f "$f"; log "UNDELEGATE $g"; exit 0; fi
    [ -x "$SBIN" ] || die "run: sudo ./manage_org.sh install   (delegation points at $SBIN)"
    line="%$g ALL=(root) NOPASSWD: $SBIN reset-password *, $SBIN unlock *, $SBIN who *"
    if [ "$DRY" = "yes" ]; then echo "  would write $f: $line"
    else tmp="$(mktemp)"; echo "$line" > "$tmp"
      visudo -cf "$tmp" > /dev/null || { rm -f "$tmp"; die "sudoers check failed: nothing changed"; }
      install -m 440 "$tmp" "$f"; rm -f "$tmp"; fi
    log "DELEGATE $g can reset passwords and unlock accounts (not root or system accounts) (AD: Delegate Control)"
    ;;
  restrictions)
    echo "== Logon hours (pam_time)";      rules hours    | sed 's/^/  /'
    echo "== No remote login (pam_access)"; rules noremote | cut -d' ' -f1 | sed 's/^/  /'
    echo "== Delegated (sudo)";             ls /etc/sudoers.d/org_delegate_* 2> /dev/null | sed 's#.*/org_delegate_#  #'
    echo "== Password policy";              grep -E '^PASS_(MAX|MIN)_DAYS|^PASS_WARN_AGE' /etc/login.defs | sed 's/^/  /'
    echo "== Accounts with an end date"
    for u in $(tail -n +2 "$USERS_CSV" | cut -d, -f1); do is_user "$u" || continue
      e="$(chage -l "$u" | awk -F': ' '/Account expires/{print $2}')"; [ "$e" != "never" ] && echo "  $u  $e"; done
    true
    ;;
  install)
    run install -m 750 -o root -g root "$0" "$SBIN"
    run mkdir -p "$ETC"; run chmod 700 "$ETC"
    for f in "$USERS_CSV" "$GROUPS_CSV"; do [ "$(readlink -f "$f")" = "$(readlink -f "$ETC/$(basename "$f")")" ] || run install -m 600 "$f" "$ETC/$(basename "$f")"; done
    log "INSTALL $SBIN; CSV files now in $ETC (cd there or just run manage_org.sh from anywhere)"
    ;;
  schedule)
    [ -x "$SBIN" ] || die "run: sudo ./manage_org.sh install   first"
    body="SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
# min hour day month weekday  user  command
0  1 * * *    root  manage_org.sh sync-nesting         >> /var/log/org_cron.log 2>&1
5  1 * * *    root  manage_org.sh refresh-restrictions >> /var/log/org_cron.log 2>&1
30 1 * * *    root  manage_org.sh backup               >> /var/log/org_cron.log 2>&1
0  3 * * 0    root  manage_org.sh test-restore         >> /var/log/org_cron.log 2>&1
0  7 * * 1-5  root  manage_org.sh report  > /var/log/org_report.txt 2>&1
15 7 * * 1    root  manage_org.sh audit   > /var/log/org_audit.txt 2>&1"
    if [ "$DRY" = "yes" ]; then echo "  would write $CRON:"; echo "$body" | sed 's/^/    /'
    else echo "$body" > "$CRON"; chmod 644 "$CRON"; fi
    log "SCHEDULE nightly nesting, restrictions and backup; Sunday test restore; weekday report; Monday audit ($CRON)"
    ;;
  unschedule) run rm -f "$CRON"; log "UNSCHEDULE removed $CRON" ;;
  backups) ls -lh "$BACKUPS"/org-*.tar.gz 2> /dev/null | awk '{print "  " $9 "  " $5 "  " $6 " " $7 " " $8}' || echo "No backups yet." ;;
  backup)
    stamp="$(date +%Y%m%d-%H%M%S)"; out="$BACKUPS/org-$stamp.tar.gz"
    if [ "$DRY" = "yes" ]; then echo "  would back up $(org_users | wc -l) accounts, $(org_groups | wc -l) groups, /org with ACLs and settings to $out"; exit 0; fi
    mkdir -p "$BACKUPS"; chmod 700 "$BACKUPS"
    work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT; mkdir -p "$work/id" "$work/conf"
    for u in $(org_users); do getent passwd "$u"; done > "$work/id/passwd"
    for u in $(org_users); do getent shadow "$u"; done > "$work/id/shadow"         # password hashes: the file stays root-only
    for g in $(org_groups) sudo; do getent group "$g"; done > "$work/id/group"
    cp "$USERS_CSV" "$work/users.csv"; cp "$GROUPS_CSV" "$work/groups.csv"
    for f in "$LEAVERS" "$ETC/hours" "$ETC/noremote" /etc/sudoers.d/org_delegate_*; do [ -f "$f" ] && cp -p "$f" "$work/conf/"; done
    homes=""; for u in $(tail -n +2 "$USERS_CSV" | cut -d, -f1); do h="$(getent passwd "$u" | cut -d: -f6)"; [ -d "$h" ] && homes="$homes ${h#/}"; done
    tar --acls --xattrs -cpf "$work/data.tar" -C / org $homes 2> /dev/null
    tar -czf "$out" -C "$work" .
    (cd "$BACKUPS" && sha256sum "$(basename "$out")" > "$(basename "$out").sha256")
    chmod 600 "$out" "$out.sha256"
    ls -1t "$BACKUPS"/org-*.tar.gz | tail -n +$((KEEP + 1)) | while read -r old; do rm -f "$old" "$old.sha256"; done
    log "BACKUP $out ($(du -h "$out" | cut -f1), $(wc -l < "$work/id/passwd") accounts, keeping $KEEP)"
    ;;
  test-restore)
    f="${1:-$(latest)}"; [ -n "$f" ] && [ -f "$f" ] || die "no backup found in $BACKUPS (run backup first)"
    work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT; pass=0; fail=0
    ok()  { echo "  PASS $1"; pass=$((pass + 1)); }
    bad() { echo "  FAIL $1"; fail=$((fail + 1)); }
    echo "Test restore of $(basename "$f") into a scratch folder (the live system is not touched)"
    checksum_ok "$f" && ok "checksum matches" || bad "checksum does not match: the file is damaged or was changed"
    tar -xzf "$f" -C "$work" 2> /dev/null && ok "archive opens" || bad "archive will not open"
    mkdir -p "$work/root"
    tar --acls --xattrs -xpf "$work/data.tar" -C "$work/root" 2> /dev/null && ok "files extract with owners and permissions" || bad "files will not extract"
    n="$(tail -n +2 "$work/users.csv" 2> /dev/null | wc -l)"; a="$(wc -l < "$work/id/passwd" 2> /dev/null || echo 0)"
    [ "$a" -gt 0 ] && [ "$a" -ge "$((n / 2))" ] && ok "$a accounts saved for $n people in the CSV" || bad "accounts missing ($a saved, $n in the CSV)"
    [ "$(wc -l < "$work/id/shadow")" -eq "$a" ] && ok "a password hash for every account" || bad "password hashes missing"
    [ -s "$work/id/group" ] && ok "$(wc -l < "$work/id/group") groups with their members" || bad "no groups saved"
    d="$(find "$work/root/org" -mindepth 1 -maxdepth 1 -type d ! -name 'shared' ! -name '.*' | head -1)"
    if [ -n "$d" ]; then
      [ "$(stat -c %a "$d")" = "2770" ] && ok "setgid folders kept (2770 on $(basename "$d"))" || bad "folder modes changed ($(stat -c %a "$d") on $(basename "$d"))"
      if command -v getfacl > /dev/null; then getfacl -p "$d" 2> /dev/null | grep -q "group:r_" && ok "ACLs kept" || bad "ACLs missing"; fi
    else bad "no department folders in the backup"; fi
    live="$(find /org -type f 2> /dev/null | wc -l)"; saved="$(find "$work/root/org" -type f | wc -l)"
    echo "  INFO files: $saved in the backup, $live live now"
    age=$(( ($(date +%s) - $(stat -c %Y "$f")) / 3600 ))
    [ "$age" -le 48 ] && ok "backup is $age hours old" || bad "backup is $age hours old: is the nightly job running?"
    echo "RESULT: $pass passed, $fail failed"
    log "TEST-RESTORE $(basename "$f"): $pass passed, $fail failed"
    [ "$fail" -eq 0 ]
    ;;
  restore)
    f="${1:-$(latest)}"; [ "$f" = "--yes" ] && f="$(latest)"
    [ -n "$f" ] && [ -f "$f" ] || die "no backup found in $BACKUPS"
    checksum_ok "$f" || die "checksum does not match: not restoring a damaged backup"
    if [ "$DRY" = "yes" ]; then echo "  would take a safety backup, then restore accounts, groups, memberships, /org with ACLs and settings from $f"; exit 0; fi
    case " $* " in *" --yes "*) ;; *) read -r -p "Restore $(basename "$f") over the live system? Type YES: " ok; [ "$ok" = "YES" ] || die "stopped, nothing changed" ;; esac
    "$0" backup > /dev/null && log "SAFETY backup taken before restore"
    work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT; tar -xzf "$f" -C "$work"
    while IFS=: read -r name x gid rest; do
      [ "$name" = "sudo" ] && continue
      is_group "$name" || { getent group "$gid" > /dev/null && groupadd "$name" || groupadd -g "$gid" "$name"; }
    done < "$work/id/group"
    while IFS=: read -r name x uid gid gecos home shell; do
      is_user "$name" && continue
      if getent passwd "$uid" > /dev/null; then useradd -M -d "$home" -s "$shell" -c "$gecos" "$name"
      else useradd -M -u "$uid" -d "$home" -s "$shell" -c "$gecos" "$name"; fi
    done < "$work/id/passwd"
    while IFS=: read -r name hash rest; do usermod -p "$hash" "$name"; done < "$work/id/shadow"
    while IFS=: read -r name x gid mem; do
      for u in ${mem//,/ }; do is_user "$u" && usermod -aG "$name" "$u"; done
    done < "$work/id/group"
    tar --acls --xattrs -xpf "$work/data.tar" -C /
    mkdir -p "$ETC"; chmod 700 "$ETC"
    cp "$work/users.csv" "$USERS_CSV"; cp "$work/groups.csv" "$GROUPS_CSV"
    for c in "$work"/conf/*; do [ -f "$c" ] || continue
      case "$(basename "$c")" in
        org_delegate_*) visudo -cf "$c" > /dev/null && install -m 440 "$c" "/etc/sudoers.d/$(basename "$c")" ;;
        org_leavers.csv) install -m 600 "$c" "$LEAVERS" ;;
        *) install -m 600 "$c" "$ETC/$(basename "$c")" ;;
      esac
    done
    apply_hours; apply_remote
    log "RESTORE from $(basename "$f") done; run test-restore and report to check"
    ;;
  *) usage; die "unknown command: $CMD" ;;
esac
"""
