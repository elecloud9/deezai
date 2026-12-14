# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The Bash scripting tutorial on the Code editors page (/code, section #bash).

Edit the steps here, then run:  python tools/bash_tutorial.py
It writes the steps as JSON into deezai/web/tutorials.html, between the BASH-TUTORIAL markers.

Each step has a part, a title, a goal and a body. Body items:
  ["p", text]                         a paragraph
  ["code", label, [[line, meaning]]]  a code block, one row per line ("" meaning = no note)
  ["out", text]                       what you should see
  ["tip", text] / ["warn", text]      a teal tip box / an amber watch-out box
  ["q", text]                         a check-yourself question
  ["table", [head], [[row]]]          a small table
"""
import json
import pathlib
import re

RUN = "Type in the terminal"

STEPS = [
    # ------------------------------------------------------------------ part A
    {"id": "ready", "part": "A. Bash basics", "title": "Get ready", "goal": "Make a safe place to practise, and learn the three keys you need in nano.",
     "body": [
         ["p", "Bash is the program that reads what you type in the Ubuntu terminal. A Bash script is a text file full of those same commands, run top to bottom. On Ubuntu, a \"batch file\" means a Bash script (a .sh file)."],
         ["tip", "Take a VM snapshot before every session (VMware: VM > Snapshot; VirtualBox: Machine > Take Snapshot). Name it after the step, for example S01-start. If anything breaks, roll back."],
         ["code", RUN, [
             ["mkdir -p ~/scripts", "Make a folder for your scripts. ~ means your home folder. -p means \"no error if it is already there\"."],
             ["cd ~/scripts", "Go into that folder. From now on, files you make land here."],
             ["nano hello.sh", "Open a new file called hello.sh in nano, a simple text editor inside the terminal."],
         ]],
         ["table", ["In nano, press", "To"], [["Ctrl + O, then Enter", "Save the file"], ["Ctrl + X", "Exit nano"], ["Ctrl + K", "Cut the whole line (handy for mistakes)"]]],
         ["q", "Where is ~/scripts on the disk? (Hint: run pwd while you are in it.)"],
     ]},
    {"id": "first", "part": "A. Bash basics", "title": "Your first script", "goal": "Write a script, make it runnable and run it.",
     "body": [
         ["code", "File: hello.sh", [
             ["#!/bin/bash", "The shebang. It tells Ubuntu which program runs this file (bash). It must be the very first line."],
             ["# hello.sh - my first script", "A comment. Bash ignores everything from # to the end of the line. Comments are notes for people (and markers like them)."],
             ["echo \"Hello, $USER\"", "echo prints text. $USER is a variable Ubuntu already set: your username."],
             ["echo \"Today is $(date)\"", "$( ) runs the command inside it and puts its answer into the line."],
             ["echo \"You are in: $(pwd)\"", "pwd prints the folder you are in."],
         ]],
         ["code", RUN, [
             ["ls -l hello.sh", "Show the file's details. There is no x in -rw-r--r-- yet, so it cannot run."],
             ["chmod +x hello.sh", "Add the x (execute) permission, so the file can be run as a program."],
             ["bash -n hello.sh", "Check the spelling of the script without running it. No output means no mistakes."],
             ["./hello.sh", "Run it. ./ means \"the file in this folder\". Without it Bash says command not found."],
         ]],
         ["out", "Hello, useros\nToday is Sat  5 Dec 12:00:00 GMT 2026\nYou are in: /home/useros/scripts"],
         ["tip", "bash -x hello.sh runs the script and prints each line before it runs. Use it when a script does something you did not expect."],
         ["q", "Explain the shebang, chmod +x and ./ without looking."],
     ]},
    {"id": "vars", "part": "A. Bash basics", "title": "Variables, quotes and checks", "goal": "Store values, choose the right quotes, and stop a script that is not run with sudo.",
     "body": [
         ["code", "File: vars.sh", [
             ["#!/bin/bash", "Shebang, as always."],
             ["name=\"usera\"", "Make a variable called name. No spaces around =, or Bash thinks name is a command."],
             ["echo \"User is $name\"", "Double quotes: $name is swapped for its value. Prints User is usera."],
             ["echo 'User is $name'", "Single quotes: nothing is swapped. Prints User is $name exactly."],
             ["today=$(date +%F)", "Save the answer of a command. date +%F gives the date as 2026-12-05."],
             ["echo \"Today is $today\"", "Use the saved value."],
             ["if [ \"$EUID\" -ne 0 ]; then", "if starts a test. $EUID is 0 only for root (sudo). -ne means \"not equal\". The spaces inside [ ] are needed."],
             ["  echo \"Please run with sudo\"", "Runs only when the test is true (you are not root)."],
             ["  exit 1", "Stop the script now. 1 means \"it failed\"; 0 means \"it worked\"."],
             ["fi", "fi (if backwards) ends the if."],
             ["echo \"You are root, carrying on\"", "Only reached when you ran it with sudo."],
         ]],
         ["code", RUN, [
             ["chmod +x vars.sh", "Make it runnable."],
             ["./vars.sh", "Run without sudo: it stops with Please run with sudo."],
             ["sudo ./vars.sh", "Run as root: it carries on to the last line."],
             ["echo $?", "$? holds the exit code of the last command: 0 = worked, anything else = failed."],
         ]],
         ["warn", "The $$ trap. Inside double quotes, $$ is swapped for the script's process number. So \"My$$pass1\" becomes something like My4821pass1. Any text that contains $ (passwords especially) goes in single quotes: 'My$$pass1'."],
         ["table", ["Test", "True when"], [["[ -d \"$p\" ]", "$p is a folder"], ["[ -f \"$p\" ]", "$p is a file"], ["[ -z \"$s\" ]", "$s is empty"], ["[ \"$a\" = \"$b\" ]", "the two texts match"], ["[ \"$n\" -eq 0 ]", "the numbers are equal (also -ne, -lt, -gt)"]]],
         ["q", "What does echo 'Cost: $5' print, and what would echo \"Cost: $5\" print?"],
     ]},
    # ------------------------------------------------------------------ part B
    {"id": "plan", "part": "B. Users, groups and folders (Task 3)", "title": "The plan", "goal": "Know exactly what you are building before you type it.",
     "body": [
         ["p", "Two teams, six users and one folder tree. The manager is in both teams and gets admin rights (the sudo group)."],
         ["table", ["Group", "Members"], [["team01", "usera, userb, userc, manager"], ["team02", "userd, usere, manager"], ["sudo", "manager (admin rights)"]]],
         ["out", "/main              everyone: read only\n|-- team01/        manager: read/write, team01: read only\n|   |-- usera/     usera only\n|   |-- userb/     userb only\n|   `-- userc/     userc only\n`-- team02/        manager: read/write, team02: read only\n    |-- userd/     userd only\n    `-- usere/     usere only"],
         ["table", ["Folder", "Owner : group", "Mode", "Effect"], [
             ["/main", "root : root", "755", "everyone reads and enters; only root changes it"],
             ["/main/team01, team02", "manager : team", "750", "manager read/write; team read only; others nothing"],
             ["personal folders", "user : team", "700", "that user only"]]],
         ["warn", "The brief's text lists usere in team01, but the diagram shows usera. Follow the diagram and mention the mismatch in your write-up. Keep every name lowercase."],
     ]},
    {"id": "groups", "part": "B. Users, groups and folders (Task 3)", "title": "Make the groups", "goal": "Create team01 and team02.",
     "body": [
         ["code", "Script lines", [
             ["# 1. Create the groups", "A heading comment, so a reader can find this part."],
             ["groupadd team01", "Create a group called team01."],
             ["groupadd team02", "Create a group called team02."],
         ]],
         ["code", RUN, [["getent group team01 team02", "Look the groups up. getent reads Ubuntu's list of groups."]]],
         ["out", "team01:x:1001:\nteam02:x:1002:"],
         ["p", "Each line reads name : x : group number : members. The members list is empty until the next step."],
         ["tip", "groupadd -f team01 gives no error if the group already exists, so the script can be run twice."],
     ]},
    {"id": "users", "part": "B. Users, groups and folders (Task 3)", "title": "Make the users", "goal": "Create all six accounts, each with a home folder and the bash shell.",
     "body": [
         ["code", "Script lines", [
             ["# 2. Create the users (-m makes a home folder)", "Heading comment."],
             ["useradd -m -s /bin/bash usera", "Create usera. -m makes /home/usera. -s /bin/bash gives them the bash shell when they log in."],
             ["useradd -m -s /bin/bash userb", "The same for userb."],
             ["useradd -m -s /bin/bash userc", "The same for userc."],
             ["useradd -m -s /bin/bash userd", "The same for userd."],
             ["useradd -m -s /bin/bash usere", "The same for usere."],
             ["useradd -m -s /bin/bash manager", "The same for manager."],
         ]],
         ["code", RUN, [["id usera", "Show a user's number and groups."]]],
         ["out", "uid=1001(usera) gid=1003(usera) groups=1003(usera)"],
         ["p", "Ubuntu gives every user a private group with the same name (usera here). That is normal."],
         ["tip", "Use useradd in scripts, not adduser: adduser stops and asks questions. To skip users that already exist: id usera &> /dev/null || useradd -m -s /bin/bash usera (|| runs the right side only if the left side failed)."],
     ]},
    {"id": "members", "part": "B. Users, groups and folders (Task 3)", "title": "Put users in their groups", "goal": "Add each user to their team, and the manager to both teams and sudo.",
     "body": [
         ["code", "Script lines", [
             ["# 3. Add users to groups (manager gets sudo)", "Heading comment."],
             ["usermod -aG team01 usera", "usermod changes a user. -G names the group, -a means ADD to their groups."],
             ["usermod -aG team01 userb", "userb into team01."],
             ["usermod -aG team01 userc", "userc into team01."],
             ["usermod -aG team02 userd", "userd into team02."],
             ["usermod -aG team02 usere", "usere into team02."],
             ["usermod -aG team01,team02,sudo manager", "manager into three groups at once: commas, no spaces. Being in sudo gives admin rights."],
         ]],
         ["code", RUN, [["getent group team01 team02 sudo", "Check who is in each group."]]],
         ["out", "team01:x:1001:usera,userb,userc,manager\nteam02:x:1002:userd,usere,manager\nsudo:x:27:useros,manager"],
         ["warn", "Never leave out the a. usermod -G team01 usera REPLACES all of usera's groups instead of adding one."],
         ["tip", "Group changes take effect at the user's next login. Check with id or getent, not with groups in a terminal that was already open."],
     ]},
    {"id": "passwords", "part": "B. Users, groups and folders (Task 3)", "title": "Set the passwords", "goal": "Give each account a password, and know why passwords in a script are a weak spot.",
     "body": [
         ["code", "Script lines (example passwords: make up your own)", [
             ["# 4. Set passwords", "Heading comment."],
             ["chpasswd <<< 'usera:Change.Me1'", "chpasswd reads user:password and sets it. <<< feeds the text in, so you do not need the | key. Single quotes keep $ and # exactly as typed."],
             ["chpasswd <<< 'manager:Change.Me0'", "The same for each of the other users."],
             ["chage -d 0 usera", "Optional: makes usera choose a new password the first time they log in."],
         ]],
         ["code", RUN, [
             ["su - usera", "Log in as usera to prove the password works. Type exit to come back."],
             ["sudo passwd usera", "The safest way: set one password by hand, typed where nobody can see it."],
         ]],
         ["warn", "A password written in a script can be read by anyone who sees the file. Blank passwords out in screenshots, and say in your write-up that this was a shortcut on a practice VM. If a password contains $, it must be in single quotes (see the $$ trap in step 3)."],
     ]},
    {"id": "folders", "part": "B. Users, groups and folders (Task 3)", "title": "Make the folders", "goal": "Build the whole /main tree.",
     "body": [
         ["code", "Script lines", [
             ["# 5. Create the folder tree", "Heading comment."],
             ["mkdir -p /main/team01/usera", "Make usera's folder. -p also makes /main and /main/team01 on the way, if they are missing."],
             ["mkdir -p /main/team01/userb", "userb's folder."],
             ["mkdir -p /main/team01/userc", "userc's folder."],
             ["mkdir -p /main/team02/userd", "userd's folder (and team02 on the way)."],
             ["mkdir -p /main/team02/usere", "usere's folder."],
         ]],
         ["code", RUN, [["find /main -type d", "List every folder (-type d) under /main."]]],
         ["out", "/main\n/main/team01\n/main/team01/usera\n/main/team01/userb\n/main/team01/userc\n/main/team02\n/main/team02/userd\n/main/team02/usere"],
         ["tip", "sudo apt install tree, then tree /main, draws the same thing as a picture. Good for screenshots."],
     ]},
    {"id": "owners", "part": "B. Users, groups and folders (Task 3)", "title": "Set the owners", "goal": "Say which user and which group owns each folder.",
     "body": [
         ["p", "Every folder has an owner user and an owner group. The owner gets the first set of permissions, the group the second, everybody else the third."],
         ["code", "Script lines", [
             ["# 6. Set owners (chown user:group folder)", "Heading comment."],
             ["chown root:root /main", "root owns the top folder, so only root can change it."],
             ["chown manager:team01 /main/team01", "manager owns team01's folder; the group is team01."],
             ["chown manager:team02 /main/team02", "The same for team02."],
             ["chown usera:team01 /main/team01/usera", "Each user owns their own folder."],
             ["chown userb:team01 /main/team01/userb", "userb's folder."],
             ["chown userc:team01 /main/team01/userc", "userc's folder."],
             ["chown userd:team02 /main/team02/userd", "userd's folder, group team02."],
             ["chown usere:team02 /main/team02/usere", "usere's folder."],
         ]],
         ["warn", "chown: invalid user means the user does not exist yet. Users must be created before this part of the script."],
     ]},
    {"id": "perms", "part": "B. Users, groups and folders (Task 3)", "title": "Set the permissions", "goal": "Lock each folder to the right people with chmod.",
     "body": [
         ["p", "Each digit adds up: read = 4, write = 2, enter = 1. The three digits are owner, group, everyone else. On a folder, r lists the names inside, w creates or deletes files, and x lets you go in or pass through."],
         ["table", ["Number", "Letters", "Means"], [["7", "rwx", "read, write and enter"], ["5", "r-x", "read and enter, but not change"], ["0", "---", "no access"]]],
         ["code", "Script lines", [
             ["# 7. Set permissions (chmod)", "Heading comment."],
             ["chmod 755 /main", "rwxr-xr-x: root does everything; everyone else can look and go in."],
             ["chmod 750 /main/team01", "rwxr-x---: manager writes, team01 reads, others are blocked."],
             ["chmod 750 /main/team02", "The same for team02."],
             ["chmod 700 /main/team01/usera", "rwx------: usera only. Nobody else, not even teammates."],
             ["chmod 700 /main/team01/userb", "userb only."],
             ["chmod 700 /main/team01/userc", "userc only."],
             ["chmod 700 /main/team02/userd", "userd only."],
             ["chmod 700 /main/team02/usere", "usere only."],
         ]],
         ["code", RUN, [["stat -c '%A %a %U:%G %n' /main /main/team0? /main/team0?/user?", "Show letters, number, owner:group and name for every folder. ? matches any one character."]]],
         ["out", "drwxr-xr-x 755 root:root /main\ndrwxr-x--- 750 manager:team01 /main/team01\ndrwx------ 700 usera:team01 /main/team01/usera\n..."],
         ["q", "Why does usera need x on /main/team01 to reach their own folder?"],
     ]},
    {"id": "test", "part": "B. Users, groups and folders (Task 3)", "title": "Test as other users", "goal": "Prove the permissions work. A \"Permission denied\" for the wrong person is good evidence.",
     "body": [
         ["code", RUN, [
             ["sudo -u usera touch /main/team01/usera/a.txt", "Allowed: a user writes in their own folder. sudo -u runs one command as that user; touch makes an empty file."],
             ["sudo -u userb ls /main/team01/usera", "Denied: a teammate cannot look in usera's folder."],
             ["sudo -u userb ls /main/team01", "Allowed: a team member can read the team folder."],
             ["sudo -u userb touch /main/team01/b.txt", "Denied: a team member cannot write in the team folder."],
             ["sudo -u userd ls /main/team01", "Denied: the other team cannot get in."],
             ["sudo -u manager touch /main/team01/m.txt", "Allowed: the manager writes in the team folder."],
             ["sudo -u usera touch /main/x.txt", "Denied: nobody but root changes /main."],
         ]],
         ["out", "ls: cannot open directory '/main/team01/usera': Permission denied"],
         ["tip", "Your own account (useros) is in neither team, so ls -lR /main without sudo is denied at team01 and team02. That is correct too."],
         ["table", ["Screenshot", "Proves"], [["getent group team01 team02 sudo", "group members"], ["id for every user", "manager is in team01, team02 and sudo"], ["find /main -type d (or tree /main)", "the folder tree"], ["the stat command from step 11", "owners and permissions"], ["each test above", "allowed and denied at every level"]]],
     ]},
    {"id": "whole", "part": "B. Users, groups and folders (Task 3)", "title": "Put it together and run it", "goal": "Join steps 5 to 11 into one script, run it once and save the output.",
     "body": [
         ["p", "Your script is the script lines from steps 5 to 11, in that order, under one shebang. Order matters: groups, users, memberships, passwords, folders, owners, permissions."],
         ["code", RUN, [
             ["nano filesyscpt.sh", "Open your script file."],
             ["bash -n filesyscpt.sh", "Check for typing mistakes. No output means none found."],
             ["chmod +x filesyscpt.sh", "Make it runnable."],
             ["mkdir -p ~/evidence", "A folder for saved output."],
             ["sudo ./filesyscpt.sh 2>&1 | tee ~/evidence/run1.txt", "Run it as root. 2>&1 joins errors with normal output; tee shows it on screen AND saves it to a file."],
         ]],
         ["warn", "Without groupadd -f and the id check, a second run prints \"already exists\". That is harmless, but take your evidence from a first run on a fresh snapshot."],
         ["tip", "Windows line endings break scripts ($'\\r': command not found). Fix with: sed -i 's/\\r$//' filesyscpt.sh"],
     ]},
    # ------------------------------------------------------------------ part C
    {"id": "logs", "part": "C. Logs and backups (Task 4)", "title": "Read and write logs", "goal": "See what Ubuntu already logs about your users, and make a script keep its own log.",
     "body": [
         ["p", "A log is a text file where a program writes one line for each thing it did, with the time. Ubuntu keeps its logs in /var/log."],
         ["code", RUN, [
             ["sudo grep useradd /var/log/auth.log", "Find the lines Ubuntu wrote when your users were made. grep shows only lines containing the word."],
             ["sudo grep 'su:' /var/log/auth.log", "Every time someone switched user with su."],
             ["sudo tail -n 20 /var/log/auth.log", "The last 20 lines of the sign-in log."],
             ["last", "Who logged in recently."],
         ]],
         ["code", "File: logdemo.sh", [
             ["#!/bin/bash", "Shebang."],
             ["LOG=\"/var/log/task3_backup.log\"", "A variable with the log file's path, so it is typed once."],
             ["echo \"Script started\" >> \"$LOG\"", ">> ADDS a line to the end of the file. A single > would wipe the file first."],
             ["echo \"$(date '+%Y-%m-%d %H:%M:%S') Time stamp first\" >> \"$LOG\"", "Put the date and time at the front, so you know when it happened."],
             ["log() {", "Make our own command called log (a function). Everything up to } is its recipe."],
             ["  echo \"$(date '+%Y-%m-%d %H:%M:%S') $1\" | tee -a \"$LOG\"", "$1 is the text given to log. tee -a shows it on screen AND adds it to the log file."],
             ["}", "End of the function."],
             ["log \"START demo\"", "Use it: one line on screen and in the log, with the time."],
             ["log \"DONE demo\"", "And again."],
         ]],
         ["code", RUN, [
             ["sudo bash logdemo.sh", "Run it as root (only root can write in /var/log)."],
             ["sudo cat /var/log/task3_backup.log", "Show the whole log."],
         ]],
         ["out", "Script started\n2026-12-05 12:00:01 Time stamp first\n2026-12-05 12:00:01 START demo\n2026-12-05 12:00:01 DONE demo"],
     ]},
    {"id": "testdata", "part": "C. Logs and backups (Task 4)", "title": "Add test files", "goal": "Put one file in each user's folder, so the backup has something to save.",
     "body": [
         ["code", "File: create_test_data.sh", [
             ["#!/bin/bash", "Shebang."],
             ["# create_test_data.sh - one test file in each user's folder", "What the script is for."],
             ["for U in usera userb userc; do", "A loop: the lines up to done run three times, with U = usera, then userb, then userc."],
             ["  echo \"Test file for $U\" > /main/team01/$U/test.txt", "Write a line of text into a new file test.txt in that user's folder."],
             ["  chown $U:team01 /main/team01/$U/test.txt", "Give the file to the user and team01. Otherwise root would own it."],
             ["done", "End of the loop."],
             ["for U in userd usere; do", "The same loop for team02."],
             ["  echo \"Test file for $U\" > /main/team02/$U/test.txt", "Make the file."],
             ["  chown $U:team02 /main/team02/$U/test.txt", "Give it to the user and team02."],
             ["done", "End of the loop."],
             ["ls -l /main/team01/* /main/team02/*", "Show the new files. * matches every user folder."],
         ]],
         ["out", "/main/team01/usera:\n-rw-r--r-- 1 usera team01 20 Dec  5 12:05 test.txt"],
         ["tip", "The file says r for the group, but the folder is 700, so teammates still cannot reach it. The folder protects everything inside."],
     ]},
    {"id": "backup", "part": "C. Logs and backups (Task 4)", "title": "The backup script", "goal": "Pack /main into one dated file, check it, tidy old ones, and log every step.",
     "body": [
         ["code", "File: backup.sh", [
             ["#!/bin/bash", "Shebang."],
             ["# backup.sh - run: sudo ./backup.sh daily (or weekly, monthly)", "How to use it."],
             ["TYPE=\"$1\"", "$1 is the first word typed after the script name: daily, weekly or monthly."],
             ["DEST=\"/backup/$TYPE\"", "The folder this backup goes in, for example /backup/daily."],
             ["LOG=\"/var/log/task3_backup.log\"", "The log file."],
             ["DATE=$(date +%Y-%m-%d_%H-%M)", "Date and time for the file name, for example 2026-12-05_01-00."],
             ["FILE=\"$DEST/task3_${TYPE}_$DATE.tar.gz\"", "The full backup file name. { } show where the name TYPE ends."],
             ["log() {", "The log function from step 14."],
             ["  echo \"$(date '+%Y-%m-%d %H:%M:%S') $1\" | tee -a \"$LOG\"", "Time stamp + message, on screen and in the log."],
             ["}", "End of the function."],
             ["if [ \"$TYPE\" != \"daily\" ] && [ \"$TYPE\" != \"weekly\" ] && [ \"$TYPE\" != \"monthly\" ]; then", "If the word is none of the three (&& means \"and\")…"],
             ["  echo \"Usage: sudo ./backup.sh daily|weekly|monthly\"", "…say how to use it…"],
             ["  exit 1", "…and stop."],
             ["fi", "End of the if."],
             ["if [ \"$(whoami)\" != \"root\" ]; then", "If not run with sudo…"],
             ["  echo \"Please run with sudo\"; exit 1", "…say so and stop. ; puts two commands on one line."],
             ["fi", "End of the if."],
             ["mkdir -p \"$DEST\"", "Make the backup folder if it is missing."],
             ["log \"START $TYPE backup of /main\"", "First log line."],
             ["if tar -czpf \"$FILE\" -C / main; then", "Pack /main into one file. c = create, z = compress, p = keep permissions, f = file name. -C / means \"start from /\"."],
             ["  log \"OK Created $FILE\"", "Worked: log it."],
             ["else", "Otherwise…"],
             ["  log \"ERROR Backup failed\"; exit 1", "…log the error and stop."],
             ["fi", "End of the if."],
             ["if tar -tzf \"$FILE\" > /dev/null; then", "Read the file back (t = list) to prove it is not broken. > /dev/null hides the list."],
             ["  log \"OK Archive checked - it can be read\"", "Good."],
             ["else", ""],
             ["  log \"ERROR Archive is damaged\"; exit 1", "Bad: log and stop."],
             ["fi", ""],
             ["if [ \"$TYPE\" = \"daily\" ]; then DAYS=7; fi", "How long to keep each type: daily 7 days…"],
             ["if [ \"$TYPE\" = \"weekly\" ]; then DAYS=31; fi", "…weekly 31 days…"],
             ["if [ \"$TYPE\" = \"monthly\" ]; then DAYS=365; fi", "…monthly a year."],
             ["find \"$DEST\" -name \"*.tar.gz\" -mtime +$DAYS -delete", "Delete backups older than that, so the disk does not fill up."],
             ["log \"OK Removed $TYPE backups older than $DAYS days\"", "Log it."],
             ["log \"DONE $TYPE backup finished\"", "Last log line."],
         ]],
         ["code", RUN, [
             ["chmod +x backup.sh", "Make it runnable."],
             ["sudo ./backup.sh daily", "Make a daily backup now."],
             ["sudo ls -l /backup/daily", "See the dated file."],
         ]],
         ["out", "2026-12-05 12:10:00 START daily backup of /main\n2026-12-05 12:10:00 OK Created /backup/daily/task3_daily_2026-12-05_12-10.tar.gz\n2026-12-05 12:10:00 OK Archive checked - it can be read\n2026-12-05 12:10:00 OK Removed daily backups older than 7 days\n2026-12-05 12:10:00 DONE daily backup finished"],
     ]},
    {"id": "restore", "part": "C. Logs and backups (Task 4)", "title": "Test a restore", "goal": "Prove the newest backup can really be unpacked, without touching your real files.",
     "body": [
         ["code", "File: restore_test.sh", [
             ["#!/bin/bash", "Shebang."],
             ["# restore_test.sh - run: sudo ./restore_test.sh daily", "How to use it."],
             ["SOURCE=\"/main\"", "The real folder."],
             ["TYPE=\"${1:-daily}\"", "The word you typed, or daily if you typed nothing (:- means \"or this if empty\")."],
             ["LOG=\"/var/log/task3_backup.log\"", "Same log as backup.sh."],
             ["TEST=\"/tmp/restore_test\"", "A test folder in /tmp. Your real files are never overwritten."],
             ["log() {", "The log function again."],
             ["  echo \"$(date '+%Y-%m-%d %H:%M:%S') $1\" | tee -a \"$LOG\"", ""],
             ["}", ""],
             ["NEWEST=$(ls -t /backup/$TYPE/*.tar.gz 2>/dev/null | head -1)", "ls -t lists newest first; head -1 keeps the first line. 2>/dev/null hides the error if there are none."],
             ["if [ -z \"$NEWEST\" ]; then", "If nothing was found (-z = empty)…"],
             ["  log \"ERROR No $TYPE backup found\"; exit 1", "…log and stop."],
             ["fi", ""],
             ["log \"TEST Restoring $NEWEST\"", "Log which file is being tested."],
             ["rm -rf \"$TEST\"", "Empty the test folder from last time."],
             ["mkdir -p \"$TEST\"", "Make it again."],
             ["tar -xzpf \"$NEWEST\" -C \"$TEST\"", "x = extract (unpack) into the test folder, keeping permissions."],
             ["if diff -r \"$SOURCE\" \"$TEST/main\"; then", "diff -r compares two folders file by file. No difference means it worked."],
             ["  log \"OK Files match the live folder\"", "Good."],
             ["else", ""],
             ["  log \"WARN Some files are different\"", "Files changed since the backup, or something is missing."],
             ["fi", ""],
             ["if diff <(cd \"$SOURCE\" && ls -lR) <(cd \"$TEST/main\" && ls -lR); then", "Compare the ls -lR listings too, so owners and permissions are checked, not just contents."],
             ["  log \"OK Owners, permissions, sizes and dates match\"", "Good."],
             ["else", ""],
             ["  log \"WARN File details are different\"", "Something differs (shown above)."],
             ["fi", ""],
             ["ls -lR \"$TEST\"", "Show what was restored."],
             ["rm -rf \"$TEST\"", "Tidy up the test folder."],
             ["log \"DONE Restore test finished\"", "Last log line."],
         ]],
         ["code", RUN, [["sudo ./restore_test.sh daily", "You should see two OK lines."]]],
         ["tip", "A WARN usually means a file changed after the backup. Run sudo ./backup.sh daily again, then the test straight away."],
     ]},
    {"id": "cron", "part": "C. Logs and backups (Task 4)", "title": "Run it on a schedule (cron)", "goal": "Make backups run by themselves: daily, weekly and monthly.",
     "body": [
         ["p", "cron is Ubuntu's built-in timer. Each line of a timetable has five time boxes, then (in /etc/cron.d) the user, then the command."],
         ["table", ["Box", "Means", "Example"], [["1", "minute (0-59)", "0 = on the hour"], ["2", "hour (0-23)", "1 = 1 am"], ["3", "day of month", "1 = the 1st; * = every day"], ["4", "month", "* = every month"], ["5", "day of week (0 = Sunday)", "0 = Sunday; 1 = Monday"]]],
         ["code", "File: setup_cron.sh", [
             ["#!/bin/bash", "Shebang."],
             ["cp backup.sh /usr/local/bin/task3_backup.sh", "Copy the script to /usr/local/bin, a place cron can always find."],
             ["cp restore_test.sh /usr/local/bin/task3_restore_test.sh", "The same for the restore test."],
             ["chmod 700 /usr/local/bin/task3_backup.sh /usr/local/bin/task3_restore_test.sh", "Only root can read or run them."],
             ["cat > /etc/cron.d/task3-backup <<'CRON'", "Write everything up to the word CRON into a timetable file. No dot in the name, or cron ignores it."],
             ["0 1 * * * root /usr/local/bin/task3_backup.sh daily > /dev/null 2>&1", "Every day at 1:00 am, as root, a daily backup. > /dev/null 2>&1 hides screen output (the log keeps it)."],
             ["0 2 * * 0 root /usr/local/bin/task3_backup.sh weekly > /dev/null 2>&1", "Every Sunday at 2:00 am, a weekly backup."],
             ["0 3 1 * * root /usr/local/bin/task3_backup.sh monthly > /dev/null 2>&1", "The 1st of every month at 3:00 am, a monthly backup."],
             ["0 4 * * 1 root /usr/local/bin/task3_restore_test.sh daily > /dev/null 2>&1", "Every Monday at 4:00 am, a restore test."],
             ["CRON", "End of the timetable text."],
             ["mkdir -p /backup", "Make the backup folder."],
             ["chmod 700 /backup", "Only root can open it, because it holds everyone's files."],
             ["cat /etc/cron.d/task3-backup", "Show the timetable that was installed."],
         ]],
         ["code", "Prove it works without waiting a day", [
             ["echo '* * * * * root /usr/local/bin/task3_backup.sh daily' | sudo tee /etc/cron.d/task3-test", "A test job that runs every minute (five stars)."],
             ["sleep 70", "Wait 70 seconds."],
             ["sudo tail -n 5 /var/log/task3_backup.log", "New lines in the log = cron ran it."],
             ["sudo rm /etc/cron.d/task3-test", "Remove the test job."],
         ]],
         ["tip", "The simpler way (from the backup guide): sudo crontab -e, then add lines without the user column, for example 0 2 * * * /home/useros/backup.sh. sudo crontab -l shows them."],
     ]},
    {"id": "recover", "part": "C. Logs and backups (Task 4)", "title": "Get a deleted file back", "goal": "Delete a file on purpose, then restore just that file with its owner.",
     "body": [
         ["code", RUN, [
             ["sudo rm /main/team01/userb/test.txt", "Delete a file on purpose."],
             ["sudo ./restore_test.sh daily", "The test now shows a WARN: the backup has a file that /main has lost."],
             ["sudo ls -t /backup/daily", "Find the newest backup's name (top of the list)."],
             ["sudo tar -xzpf /backup/daily/NEWEST.tar.gz -C / main/team01/userb/test.txt", "Unpack only that one file back into place. Replace NEWEST with the real name."],
             ["sudo ls -l /main/team01/userb", "test.txt is back, still owned by userb."],
         ]],
         ["table", ["Screenshot (Task 4)", "Proves"], [["the four scripts (cat -n)", "your code"], ["bash -n backup.sh, no output", "no mistakes"], ["the backup run and ls -l /backup/daily", "a dated archive (a)"], ["sudo cat /var/log/task3_backup.log", "the log (b)"], ["cat /etc/cron.d/task3-backup and the every-minute test", "the schedule (c)"], ["the restore test and the recovered file", "recovery (c)"]]],
         ["warn", "Weak spot for the write-up: the backups are on the same VM as the files. If the VM is lost, so are the backups. Keep one copy somewhere else (NCSC advice)."],
     ]},
    {"id": "cleanup", "part": "C. Logs and backups (Task 4)", "title": "Start again (clean-up)", "goal": "Undo everything, so you can practise the whole thing from scratch.",
     "body": [
         ["warn", "This deletes the users, their home folders and all of /main. Only run it on your practice VM. A snapshot roll-back does the same thing more safely."],
         ["code", "File: cleanup.sh", [
             ["#!/bin/bash", "Shebang."],
             ["for U in usera userb userc userd usere manager; do", "Loop over all six users."],
             ["  userdel -r $U", "Delete the user. -r also deletes their home folder."],
             ["done", "End of the loop."],
             ["groupdel team01", "Delete the groups."],
             ["groupdel team02", ""],
             ["rm -r /main", "Delete the folder tree. rm -r cannot be undone."],
             ["rm -f /etc/cron.d/task3-backup", "Remove the timetable, so cron stops running backups."],
             ["getent group team01 || echo \"team01 is gone\"", "Check: getent prints nothing and fails, so the message shows."],
         ]],
     ]},
    # ------------------------------------------------------------------ part D
    {"id": "cheat", "part": "D. Quick reference", "title": "Cheat sheet", "goal": "Every command from the tutorial on one page.",
     "body": [
         ["table", ["Command", "Does"], [
             ["chmod +x file.sh", "make a script runnable"], ["bash -n file.sh / bash -x file.sh", "check spelling / show each line as it runs"],
             ["groupadd -f NAME", "make a group (no error if it exists)"], ["useradd -m -s /bin/bash NAME", "make a user with home folder and bash"],
             ["usermod -aG GROUP USER", "add a user to a group"], ["chpasswd <<< 'USER:PASS'", "set a password inside a script"],
             ["id USER / getent group GROUP", "check a user / a group"], ["userdel -r USER / groupdel GROUP", "delete a user and home / a group"],
             ["mkdir -p /a/b/c", "make nested folders"], ["chown USER:GROUP PATH", "change owner and group"],
             ["chmod 750 PATH", "set permissions"], ["stat -c '%A %a %U:%G %n' PATH", "show permissions and owner"],
             ["sudo -u USER COMMAND", "run one command as someone else"], ["COMMAND 2>&1 | tee file.txt", "show output and save it"],
             ["echo \"text\" >> file", "add a line to a log"], ["tail -n 20 / grep WORD", "last lines / matching lines of a log"],
             ["tar -czpf out.tar.gz -C / main", "back up /main"], ["tar -xzpf file.tar.gz -C /tmp/x", "unpack a backup"],
             ["sudo crontab -e / -l", "edit / list root's schedule"]]],
     ]},
    {"id": "fixes", "part": "D. Quick reference", "title": "When it goes wrong", "goal": "The usual errors and their fixes.",
     "body": [
         ["table", ["You see", "Why", "Fix"], [
             ["Permission denied running ./script.sh", "no x permission", "chmod +x script.sh"],
             ["command not found (your script)", "missing ./", "./script.sh"],
             ["useradd: cannot lock /etc/passwd", "not run as root", "sudo ./script.sh"],
             ["[: missing ] or unexpected token", "no space inside [ ], or a missing fi / done", "fix the spacing; bash -n shows the line"],
             ["$'\\r': command not found", "file saved on Windows", "sed -i 's/\\r$//' script.sh"],
             ["group 'x' already exists", "script run twice", "groupadd -f, and the id check from step 6"],
             ["chown: invalid user", "folders set before users exist", "make users first"],
             ["user lost their other groups", "usermod -G without -a", "always usermod -aG"],
             ["password does not work", "$$ inside double quotes", "single quotes around the password"],
             ["No such file or directory (/main/...)", "Task 3 not run yet", "run the Task 3 script first"],
             ["cron did nothing", "dot in the cron.d file name, or VM was off", "rename without a dot; use the every-minute test"]]],
         ["tip", "Stuck? Paste the script and the error into VS Code chat in Ask mode with: Explain this Bash script line by line and tell me what is wrong, but don't fix it for me."],
     ]},
    # ------------------------------------------------------------------ part D
    {"id": "scale", "part": "D. Scale it up (Active Directory size)", "title": "From 6 users to a whole organisation",
     "goal": "Build 40-60 people, 30+ groups and a department folder tree from two CSV files with one script.",
     "body": [
         ["p", "Typing useradd six times is fine. Typing it sixty times is how mistakes happen. Real admins keep the people in a spreadsheet and let a loop do the work: the Organisation builder below this tutorial makes the spreadsheet and the script for you."],
         ["code", "The heart of build_org.sh", [
             ["while IFS=, read -r user first last dept team title groups; do", "Read users.csv one line at a time. IFS=, splits each line at the commas into the seven variables."],
             ["  [ \"$user\" = \"username\" ] && continue", "Skip the header line."],
             ["  id \"$user\" &> /dev/null && continue", "Already exists? Skip, so the script can run twice safely."],
             ["  useradd -m -s /bin/bash -c \"$first $last, $title\" -G \"${groups//;/,}\" \"$user\"", "Make the user with their full name and job, and put them in every group at once (; swapped for ,)."],
             ["done < \"$USERS_CSV\"", "The < feeds the CSV file into the loop."],
         ]],
         ["table", ["Group kind", "Example", "Who is in it"], [["department", "g_fin", "everyone in Finance"], ["team", "g_fin_payroll", "just the payroll team"], ["role", "g_managers", "every manager"], ["resource", "r_shared_rw", "whoever may write to /org/shared"]]],
         ["tip", "Always run with --dry-run first. It prints every command instead of running it, so you can check the plan."],
         ["q", "Why does each department folder use chmod 2770 rather than 770?"],
     ]},
]


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    page = root / "deezai" / "web" / "tutorials.html"
    data = json.dumps(STEPS, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    block = f'<!-- BASH-TUTORIAL (made by tools/bash_tutorial.py: edit the steps there) -->\n<script type="application/json" id="btData">{data}</script>\n<!-- /BASH-TUTORIAL -->'
    html = page.read_text(encoding="utf-8")
    new, n = re.subn(r"<!-- BASH-TUTORIAL .*?<!-- /BASH-TUTORIAL -->", lambda m: block, html, flags=re.S)
    if n != 1:
        raise SystemExit("BASH-TUTORIAL markers not found in tutorials.html")
    page.write_text(new, encoding="utf-8")
    print(f"{len(STEPS)} steps written to {page.relative_to(root)}")


if __name__ == "__main__":
    main()
