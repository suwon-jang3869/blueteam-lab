#!/usr/bin/env bash
set -euo pipefail

# 공유 폴더의 앱 코드를 VM 안쪽으로 복사 (실행 계정이 코드를 못 고치게 root 소유)
rm -rf /opt/blueteam/app
mkdir -p /opt/blueteam
cp -r /vagrant/app /opt/blueteam/app
chown -R root:root /opt/blueteam/app

# 업로드 폴더와 데모용 플래그 파일 준비
mkdir -p /var/lib/blueteam/uploads
if [ ! -f /var/lib/blueteam/uploads/flag.txt ]; then
  echo "FLAG{directory_listing_exposed}" > /var/lib/blueteam/uploads/flag.txt
fi
chown -R www-data:www-data /var/lib/blueteam/uploads

# VULN_MODE 전환 스크립트 설치
cp /vagrant/scripts/toggle-vuln.sh /usr/local/bin/toggle-vuln.sh
chmod +x /usr/local/bin/toggle-vuln.sh

cat > /etc/systemd/system/blueteam.service <<'EOF'
[Unit]
Description=Blue Team Quest target web app
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/opt/blueteam/app
Environment=SECRET_KEY=lab-only-not-a-real-secret
Environment=VULN_MODE=on
Environment=DB_PATH=/var/lib/blueteam/app.db
Environment=LOG_PATH=/var/log/blueteam/app.log
Environment=UPLOAD_DIR=/var/lib/blueteam/uploads
ExecStart=/opt/blueteam-venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 2 app:app
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

cat > /etc/nginx/sites-available/blueteam <<'EOF'
server {
    listen 80 default_server;
    server_name _;
    client_max_body_size 5m;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # [VULN: DIR_EXPOSURE] autoindex on 이면 /uploads/ 안의 모든 파일 목록이 그대로 보인다.
    location /uploads/ {
        alias /var/lib/blueteam/uploads/;
        autoindex on;
    }
}
EOF
ln -sf /etc/nginx/sites-available/blueteam /etc/nginx/sites-enabled/blueteam
rm -f /etc/nginx/sites-enabled/default
nginx -t

systemctl daemon-reload
systemctl enable blueteam
systemctl restart blueteam
systemctl reload nginx || systemctl restart nginx