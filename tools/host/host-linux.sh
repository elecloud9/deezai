#!/bin/bash
# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
#
# host-linux.sh - put DeezAI (and Node-RED) on a Linux server, VM or Raspberry Pi so several people can use
# them through one HTTPS address, each with their own account.
#
#   DeezAI  -> https://<address>/            (accounts: owner, user, viewer)
#   Node-RED editor    -> https://<address>/nodered/            (admin login)
#   Node-RED dashboard -> https://<address>/nodered/dashboard   (viewer login)
#
# Works on Debian 12/13, Ubuntu 22.04/24.04 and Raspberry Pi OS (64-bit). Run from the DeezAI folder:
#
#   sudo ./tools/host/host-linux.sh --lan                     # home or office network: https://<hostname>.local
#   sudo ./tools/host/host-linux.sh --domain deezai.example.org --email you@example.org
#                                                             # a public name pointing at this server (Let's Encrypt)
# Options:
#   --owner NAME      first DeezAI owner account (asked for if missing; PIN asked, or OWNER_PIN in the environment)
#   --no-nodered      DeezAI only
#   --pi              also install the Raspberry Pi GPIO nodes for Node-RED
#   --no-firewall     leave the firewall alone (your router or cloud firewall already allows only 22, 80, 443)
#   --port N          DeezAI's internal port (default 8765); Node-RED uses 1880; both listen on 127.0.0.1 only
#   --dry-run         show every step, change nothing
#   --update          copy the current DeezAI code into place, update packages, restart
#   --status          show the services and the addresses
#   --uninstall       stop and remove the services and the web server site (data is kept unless --purge)
#
# What it does: installs Python, Caddy (web server with automatic HTTPS) and ufw; copies DeezAI to /opt/deezai and
# runs it as the unprivileged user "deezai" with systemd hardening; installs Node.js if needed (checksum verified) and
# Node-RED 5 with Dashboard 2.0, run by the user "nodered" with an admin login, a dashboard login and encrypted
# credentials (settings in /etc/deezai-host/nodered, owned by root); puts Caddy in front of both;
# opens only SSH, 80 and 443 in the firewall. Generated passwords go to /root/deezai-host-secrets.txt (root only).
set -euo pipefail

APP=/opt/deezai
DATA=/var/lib/deezai
SVC=deezai
NR_USER=nodered
NR_HOME=/home/$NR_USER
PORT=8765
NR_PORT=1880
STATE=/etc/deezai-host
SECRETS=/root/deezai-host-secrets.txt
CADDYFILE=/etc/caddy/Caddyfile
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

MODE="" DOMAIN="" EMAIL="" OWNER="" NODERED=yes PI=no DRY=no ACTION=install PURGE=no FIREWALL=yes

say()  { printf '\n\033[1;36m== %s\033[0m\n' "$*"; }
info() { printf '   %s\n' "$*"; }
die()  { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }
run()  { if [ "$DRY" = yes ]; then printf '   would run: %s\n' "$*"; else "$@"; fi; }
put()  {                                             # put FILE MODE OWNER  (content on stdin)
  local f="$1" mode="$2" own="$3" tmp
  if [ "$DRY" = yes ]; then printf '   would write %s (%s %s):\n' "$f" "$mode" "$own"; sed 's/^/      | /'; return; fi
  tmp="$(mktemp)"; cat > "$tmp"; install -m "$mode" -o "${own%%:*}" -g "${own##*:}" "$tmp" "$f"; rm -f "$tmp"
}
has_systemd() { [ -d /run/systemd/system ]; }
svc() { if has_systemd; then run systemctl "$@"; else info "(no systemd here: skipped systemctl $*)"; fi; }
randpw() { openssl rand -base64 18 | tr -d '/+=' | cut -c1-20; }

while [ $# -gt 0 ]; do
  case "$1" in
    --lan) MODE=lan ;;
    --domain) MODE=public; DOMAIN="${2:-}"; shift ;;
    --email) EMAIL="${2:-}"; shift ;;
    --owner) OWNER="${2:-}"; shift ;;
    --no-nodered) NODERED=no ;;
    --pi) PI=yes ;;
    --no-firewall) FIREWALL=no ;;
    --port) PORT="${2:-}"; shift ;;
    --dry-run) DRY=yes ;;
    --update) ACTION=update ;;
    --status) ACTION=status ;;
    --uninstall) ACTION=uninstall ;;
    --purge) PURGE=yes ;;
    -h|--help) sed -n '2,32p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "unknown option $1 (see --help)" ;;
  esac
  shift
done

[ "$EUID" -eq 0 ] || die "run with sudo"
[[ "$PORT" =~ ^[0-9]{4,5}$ ]] || die "--port must be a number like 8765"
. /etc/os-release
[[ " ${ID:-} ${ID_LIKE:-} " == *" debian "* || "${ID:-}" == "debian" || "${ID:-}" == "ubuntu" ]] || die "this script is for Debian, Ubuntu or Raspberry Pi OS"
[ -f "$SRC/deezai.py" ] || die "run it from inside the DeezAI folder (tools/host/host-linux.sh)"

# ------------------------------------------------------------------ addresses
addresses() {
  if [ "$MODE" = public ]; then
    [[ "$DOMAIN" =~ ^[A-Za-z0-9.-]+\.[A-Za-z]{2,}$ ]] || die "--domain needs a name like deezai.example.org"
    URLS="https://$DOMAIN"; SITES="$DOMAIN"
  else
    HOSTN="$(hostname -s 2>/dev/null || hostname)"
    IPS="$(hostname -I 2>/dev/null | tr ' ' '\n' | grep -E '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$' | head -3 | tr '\n' ' ')"
    URLS="https://$HOSTN.local"; SITES="https://$HOSTN.local"
    for ip in $IPS; do URLS="$URLS,https://$ip"; SITES="$SITES, https://$ip"; done
  fi
}

load_state() { [ -f "$STATE/host.env" ] && . "$STATE/host.env" || true; }

# ------------------------------------------------------------------ status / uninstall / update
if [ "$ACTION" = status ]; then
  load_state
  say "DeezAI host status"
  info "Mode: ${MODE:-unknown}    Address(es): ${URLS:-unknown}"
  for s in deezai nodered caddy; do
    if has_systemd; then info "$(printf '%-8s' "$s") $(systemctl is-active "$s" 2>/dev/null || true)"; fi
  done
  info "DeezAI accounts:"; sudo -u "$SVC" -H "$APP/.venv/bin/python" "$APP/deezai.py" --logdir "$DATA/deezai_data" --list-accounts 2>/dev/null | sed 's/^/   /' || true
  exit 0
fi

if [ "$ACTION" = uninstall ]; then
  load_state
  say "Removing the DeezAI host set-up"
  svc disable --now deezai || true
  run rm -f /etc/systemd/system/deezai.service
  if [ -f "$CADDYFILE.before-deezai" ]; then run mv "$CADDYFILE.before-deezai" "$CADDYFILE"; else run rm -f "$CADDYFILE"; fi
  svc reload caddy || true
  svc disable --now nodered || true
  run rm -f /etc/systemd/system/nodered.service
  info "Node-RED stopped; its flows stay in $NR_HOME/.node-red and the program in /opt/node-red (add --purge to remove them)."
  if [ "$PURGE" = yes ]; then run rm -rf /opt/node-red; fi
  if [ "$PURGE" = yes ]; then run rm -rf "$APP" "$DATA" "$STATE"; info "Removed $APP, $DATA and $STATE."; else info "Kept $APP and the data in $DATA (add --purge to remove)."; fi
  svc daemon-reload || true
  exit 0
fi

# ------------------------------------------------------------------ install or update
install_packages() {
  say "1. Packages: Python, Caddy (HTTPS web server), firewall"
  run apt-get update -q
  local pk="python3 python3-venv python3-pip rsync curl ca-certificates openssl caddy ufw"
  [ "$MODE" = lan ] && pk="$pk avahi-daemon"            # so <hostname>.local works on the network
  run env DEBIAN_FRONTEND=noninteractive apt-get install -y -q $pk
}

install_app() {
  say "2. DeezAI in $APP, running as the user '$SVC'"
  id "$SVC" &> /dev/null || run useradd --system --home-dir "$DATA" --create-home --shell /usr/sbin/nologin "$SVC"
  run mkdir -p "$APP" "$DATA/deezai_data"
  run rsync -a --delete --exclude .git --exclude .venv --exclude deezai_data --exclude deezai_reports --exclude '__pycache__' "$SRC/" "$APP/"
  [ -x "$APP/.venv/bin/python" ] || run python3 -m venv "$APP/.venv"
  run "$APP/.venv/bin/pip" install -q --upgrade pip
  run "$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt" bcrypt
  run chown -R root:root "$APP"                          # the code cannot be changed by the service
  run chown -R "$SVC:$SVC" "$DATA"; run chmod 700 "$DATA" "$DATA/deezai_data"
}

write_service() {
  say "3. DeezAI service (systemd), listening on 127.0.0.1:$PORT for Caddy only"
  put /etc/systemd/system/deezai.service 644 root:root <<EOF
[Unit]
Description=DeezAI (hosted for several people)
After=network-online.target
Wants=network-online.target

[Service]
User=$SVC
Group=$SVC
WorkingDirectory=$DATA
Environment=PYTHONUNBUFFERED=1
ExecStart=$APP/.venv/bin/python $APP/deezai.py --ui --ui-port $PORT --public-url $URLS --logdir $DATA/deezai_data
Restart=on-failure
RestartSec=5
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=$DATA
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
LockPersonality=yes

[Install]
WantedBy=multi-user.target
EOF
  svc daemon-reload
  svc enable --now deezai
}

owner_account() {
  say "4. DeezAI owner account"
  local have
  have="$(sudo -u "$SVC" -H "$APP/.venv/bin/python" "$APP/deezai.py" --logdir "$DATA/deezai_data" --list-accounts 2>/dev/null | grep -c ' owner ' || true)"
  if [ "${have:-0}" -gt 0 ] 2>/dev/null; then info "An owner exists already: skipped."; return; fi
  if [ "$DRY" = yes ]; then info "would ask for an owner name and PIN and run: deezai.py --add-account <name> --role owner"; return; fi
  [ -n "$OWNER" ] || read -r -p "   Owner username (3-40 characters, no spaces): " OWNER
  if [ -n "${OWNER_PIN:-}" ]; then
    export DEEZAI_NEW_PIN="$OWNER_PIN"
    sudo -u "$SVC" -H --preserve-env=DEEZAI_NEW_PIN "$APP/.venv/bin/python" "$APP/deezai.py" --logdir "$DATA/deezai_data" --add-account "$OWNER" --role owner
    unset DEEZAI_NEW_PIN
  else
    sudo -u "$SVC" -H "$APP/.venv/bin/python" "$APP/deezai.py" --logdir "$DATA/deezai_data" --add-account "$OWNER" --role owner
  fi
}

install_node() {                                     # Node.js 22.9+ (Node-RED 5 needs it); 24 LTS when we download
  local v
  if command -v node > /dev/null; then
    v="$(node -p 'process.versions.node' 2> /dev/null || echo 0)"
    if node -e 'const [a,b]=process.versions.node.split(".").map(Number); process.exit(a>22||(a===22&&b>=9)?0:1)' 2> /dev/null; then
      info "Using the Node.js already here: v$v"; return 0
    fi
    info "Node.js v$v is too old for Node-RED 5: installing a newer one in /opt/nodejs"
  fi
  local arch major=24 dir sums tar
  case "$(uname -m)" in x86_64) arch=x64 ;; aarch64|arm64) arch=arm64 ;; armv7l) arch=armv7l; major=22 ;; *) die "no Node.js build for $(uname -m) (a Pi Zero or Pi 1 is too old)" ;; esac
  dir="https://nodejs.org/dist/latest-v$major.x"
  if [ "$DRY" = yes ]; then info "would download Node.js $major ($arch) from $dir, check its SHA-256 against SHASUMS256.txt, unpack to /opt/nodejs"; return 0; fi
  sums="$(curl -fsSL "$dir/SHASUMS256.txt")" || return 1
  tar="$(echo "$sums" | awk -v a="linux-$arch.tar.xz" '$2 ~ a"$" {print $2; exit}')"
  [ -n "$tar" ] || return 1
  curl -fsSL -o "/tmp/$tar" "$dir/$tar" || return 1
  (cd /tmp && echo "$sums" | grep " $tar\$" | sha256sum -c --quiet -) || { rm -f "/tmp/$tar"; die "Node.js download failed its checksum: stopped"; }
  rm -rf /opt/nodejs && mkdir -p /opt/nodejs && tar -xJf "/tmp/$tar" -C /opt/nodejs --strip-components=1 && rm -f "/tmp/$tar"
  for b in node npm npx; do ln -sf "/opt/nodejs/bin/$b" "/usr/local/bin/$b"; done
  info "Installed Node.js $(/usr/local/bin/node -v) (checksum verified)"
}

install_nodered() {
  [ "$NODERED" = yes ] || return 0
  say "5. Node-RED 5 (from npm) as the user '$NR_USER'"
  if ! install_node; then
    info "WARNING: Node.js could not be downloaded (no internet to nodejs.org?). DeezAI carries on without Node-RED;"
    info "         run this script again later to add it."
    NODERED=no; return 0
  fi
  id "$NR_USER" &> /dev/null || run useradd --system --create-home --home-dir "$NR_HOME" --shell /usr/sbin/nologin "$NR_USER"
  if [ "$PI" = yes ] && getent group gpio > /dev/null; then run usermod -aG gpio "$NR_USER"; fi
  run mkdir -p /opt/node-red "$NR_HOME/.node-red"
  run npm install --prefix /opt/node-red --omit=dev --no-audit --no-fund --loglevel=error node-red@5
  run chown -R root:root /opt/node-red
  run chown -R "$NR_USER:$NR_USER" "$NR_HOME"
  local extra="@flowfuse/node-red-dashboard"
  [ "$PI" = yes ] && extra="$extra node-red-node-pi-gpio"
  if [ ! -f "$NR_HOME/.node-red/package.json" ]; then
    echo '{"name": "node-red-project", "description": "Node-RED flows (DeezAI host)", "version": "0.0.1", "private": true}' \
      | put "$NR_HOME/.node-red/package.json" 644 "$NR_USER:$NR_USER"
  fi
  local penv=()                                       # proxies and extra certificates (common on university and company networks)
  for v in HTTPS_PROXY HTTP_PROXY NO_PROXY https_proxy http_proxy no_proxy NODE_EXTRA_CA_CERTS npm_config_cafile; do
    [ -n "${!v:-}" ] && penv+=("$v=${!v}")
  done
  run sudo -u "$NR_USER" env HOME="$NR_HOME" npm_config_cache="$NR_HOME/.npm" "${penv[@]}" bash -c "cd '$NR_HOME/.node-red' && npm install --no-audit --no-fund --loglevel=error $extra"

  say "6. Node-RED settings: logins, encrypted credentials, only reachable through Caddy"
  local conf="$STATE/nodered" admin_pw viewer_pw secret admin_h viewer_h
  run mkdir -p "$conf"; run chown "root:$NR_USER" "$conf"; run chmod 750 "$conf"
  run chmod 755 "$STATE"
  if [ -f "$conf/settings.js" ]; then
    info "Settings made earlier are kept ($conf/settings.js; delete it to make new passwords)."
  else
    admin_pw="$(randpw)"; viewer_pw="$(randpw)"; secret="$(openssl rand -hex 32)"
    if [ "$DRY" = yes ]; then admin_h='$2b$10$...'; viewer_h='$2b$10$...'; secret='<random 64 hex characters>'
    else
      admin_h="$(ADMIN_PW="$admin_pw" "$APP/.venv/bin/python" -c 'import bcrypt,os; print(bcrypt.hashpw(os.environ["ADMIN_PW"].encode(), bcrypt.gensalt(10)).decode())')"
      viewer_h="$(VIEW_PW="$viewer_pw" "$APP/.venv/bin/python" -c 'import bcrypt,os; print(bcrypt.hashpw(os.environ["VIEW_PW"].encode(), bcrypt.gensalt(10)).decode())')"
    fi
    put "$conf/settings.js" 640 "root:$NR_USER" <<NRSET
// deezai-host: written by tools/host/host-linux.sh. Kept outside the Node-RED folder and owned by root,
// so nothing running inside Node-RED can change its own security settings.
module.exports = {
    uiHost: "127.0.0.1",                 // only Caddy on this server can reach Node-RED
    uiPort: $NR_PORT,
    httpAdminRoot: "/nodered/",          // editor at https://<address>/nodered/
    httpNodeRoot: "/nodered/",           // dashboard at https://<address>/nodered/dashboard
    userDir: "$NR_HOME/.node-red",
    flowFile: "flows.json",
    credentialSecret: "$secret",         // encrypts flows_cred.json: keep a copy with your backups
    adminAuth: {
        type: "credentials",
        users: [{ username: "admin", password: "$admin_h", permissions: "*" }]
    },
    httpNodeAuth: { user: "viewer", pass: "$viewer_h" },
    functionExternalModules: false,      // Function nodes cannot pull in npm packages
    editorTheme: { projects: { enabled: false } },
    logging: { console: { level: "info", metrics: false, audit: true } },
    diagnostics: { enabled: false }
};
NRSET
    if [ "$DRY" = no ]; then
      { echo "Node-RED (written $(date '+%F %T'))"
        echo "  editor:    admin / $admin_pw"
        echo "  dashboard: viewer / $viewer_pw"
        echo "  credentialSecret: $secret"; } >> "$SECRETS"
      chmod 600 "$SECRETS"
    fi
  fi
  local nodebin; nodebin="$(command -v node || echo /usr/local/bin/node)"
  put /etc/systemd/system/nodered.service 644 root:root <<NRSVC
[Unit]
Description=Node-RED (hosted with DeezAI)
After=network-online.target
Wants=network-online.target

[Service]
User=$NR_USER
Group=$NR_USER
WorkingDirectory=$NR_HOME
Environment=NODE_OPTIONS=--max-old-space-size=384
ExecStart=$nodebin /opt/node-red/node_modules/node-red/red.js --settings $conf/settings.js
Restart=on-failure
RestartSec=10
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=$NR_HOME
ProtectKernelTunables=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes

[Install]
WantedBy=multi-user.target
NRSVC
  svc daemon-reload
  svc enable nodered.service
  svc restart nodered.service
}

write_caddy() {
  say "7. Caddy: HTTPS in front of DeezAI and Node-RED"
  local glob="" tls=""
  [ "$MODE" = public ] && [ -n "$EMAIL" ] && glob="{
	email $EMAIL
}
"
  [ "$MODE" = lan ] && tls="	tls internal                     # Caddy's own certificate authority (see the guide to trust it)"
  if [ -f "$CADDYFILE" ] && ! grep -q "deezai-host" "$CADDYFILE" && [ ! -f "$CADDYFILE.before-deezai" ]; then run cp "$CADDYFILE" "$CADDYFILE.before-deezai"; fi
  local nr=""
  [ "$NODERED" = yes ] && nr="	handle /nodered* {
		reverse_proxy 127.0.0.1:$NR_PORT
	}"
  put "$CADDYFILE" 644 root:root <<EOF
# deezai-host: written by tools/host/host-linux.sh
${glob}${SITES} {
${tls}
	encode zstd gzip
	header {
		Strict-Transport-Security "max-age=31536000"
		-Server
	}
${nr}
	handle {
		reverse_proxy 127.0.0.1:$PORT
	}
}
EOF
  if [ "$DRY" = no ]; then
    caddy fmt --overwrite "$CADDYFILE" 2> /dev/null || true
    caddy validate --config "$CADDYFILE" --adapter caddyfile > /dev/null 2>&1 || die "Caddy rejected the configuration (caddy validate --config $CADDYFILE)"
  fi
  svc enable caddy
  svc reload caddy || svc restart caddy
}

firewall() {
  say "8. Firewall: SSH, 80 and 443 only"
  # SSH first, on the port(s) sshd really uses, so switching the firewall on can never lock you out
  local ssh_ports
  ssh_ports="$( (sshd -T 2> /dev/null | awk '/^port /{print $2}') | sort -u | tr '\n' ' ')"
  [ -n "$ssh_ports" ] || ssh_ports="22"
  for p in $ssh_ports; do run ufw allow "$p/tcp" comment "SSH" || true; done
  info "SSH allowed on: $ssh_ports"
  if [ "$MODE" = lan ]; then
    for net in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 100.64.0.0/10; do      # private networks and Tailscale
      run ufw allow from "$net" to any port 80,443 proto tcp || true
    done
  else
    run ufw allow 80,443/tcp || true
  fi
  if ! run ufw --force enable; then info "WARNING: ufw could not be switched on here (a container?). Open only 22, 80 and 443 in your own firewall."; fi
}

save_state() {
  run mkdir -p "$STATE"
  put "$STATE/host.env" 600 root:root <<EOF
MODE=$MODE
DOMAIN=$DOMAIN
URLS=$URLS
SITES="$SITES"
NODERED=$NODERED
PORT=$PORT
EOF
}

summary() {
  say "Done"
  local main="${URLS%%,*}"
  info "DeezAI:             $main/"
  [ "$NODERED" = yes ] && info "Node-RED editor:    $main/nodered/      (user admin)" && info "Node-RED dashboard: $main/nodered/dashboard   (user viewer)"
  [ "$NODERED" = yes ] && info "Node-RED passwords: sudo cat $SECRETS"
  [ "$MODE" = lan ] && info "Other addresses:    ${URLS#*,}" && info "First visit shows a certificate warning until you trust Caddy's root certificate: see docs/hosting.md."
  info "Add people:         sign in as the owner > Host & accounts, or on this server:"
  info "                    sudo -u $SVC $APP/.venv/bin/python $APP/deezai.py --logdir $DATA/deezai_data --add-account NAME --role user"
  info "Status / update:    sudo $0 --status    |    git pull && sudo $0 --update"
}

if [ "$ACTION" = update ]; then
  load_state
  [ -n "${URLS:-}" ] || die "no earlier install found in $STATE: run with --lan or --domain first"
  say "Updating DeezAI from $SRC"
  install_app
  write_service
  svc restart deezai
  info "Updated and restarted."
  exit 0
fi

[ -n "$MODE" ] || die "choose --lan (home or office network) or --domain NAME (public address). See --help."
addresses
[ "$DRY" = yes ] && say "DRY RUN: nothing will change"
say "Setting up DeezAI for several people at: ${URLS//,/  }"
install_packages
install_app
save_state
write_service
owner_account
install_nodered
write_caddy
if [ "$FIREWALL" = yes ]; then firewall; else say "8. Firewall: left alone (--no-firewall)"; fi
summary
