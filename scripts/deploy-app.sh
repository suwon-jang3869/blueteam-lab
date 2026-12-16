#!/usr/bin/env bash
set -euo pipefail

# 공유 폴더의 앱 코드를 VM 안쪽으로 복사 (실행 계정이 코드를 못 고치게 root 소유)
rm -rf /opt/blueteam/app
mkdir -p /opt/blueteam
cp -r /vagrant/app /opt/blueteam/app
chown -R root:root /opt/blueteam/app

cat > /etc/systemd/system/blueteam.service <<'EOF'
[Unit]
Description=Blue Team Quest target web app
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/opt/blueteam/app
# 실습용 값입니다. 실제 서비스에서는 절대 이렇게 쓰지 않습니다.
Environment=SECRET_KEY=lab-only-not-a-real-secret
Environment=VULN_MODE=on
Environment=DB_PATH=/var/lib/blueteam/app.db
Environment=LOG_PATH=/var/log/blueteam/app.log
ExecStart=/opt/blueteam-venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 2 app:app
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable blueteam
systemctl restart blueteam