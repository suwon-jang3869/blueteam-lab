#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y nginx ufw python3-venv python3-pip sqlite3

# 앱 실행용 파이썬 가상환경
python3 -m venv /opt/blueteam-venv
/opt/blueteam-venv/bin/pip install --quiet flask gunicorn

# 앱 데이터와 로그 폴더 (앱 실행 계정 www-data만 쓸 수 있게)
mkdir -p /opt/blueteam /var/lib/blueteam /var/log/blueteam
chown www-data:www-data /var/lib/blueteam /var/log/blueteam

# nginx: 80번 포트로 온 요청을 앱(127.0.0.1:5000)으로 전달
cat > /etc/nginx/sites-available/blueteam <<'EOF'
server {
    listen 80 default_server;
    server_name _;
    client_max_body_size 2m;
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
EOF
ln -sf /etc/nginx/sites-available/blueteam /etc/nginx/sites-enabled/blueteam
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl enable nginx
systemctl reload nginx || systemctl restart nginx

# 방화벽: SSH와 HTTP만 허용
ufw allow OpenSSH
ufw allow 80/tcp
ufw --force enable