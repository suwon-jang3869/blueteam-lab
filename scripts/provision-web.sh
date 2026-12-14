#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y nginx ufw

cat > /var/www/html/index.html <<'EOF'
<h1>web01 - Blue Team Quest Lab</h1>
<p>Week 1 baseline web server</p>
EOF

systemctl enable --now nginx

ufw allow OpenSSH
ufw allow 80/tcp
ufw --force enable