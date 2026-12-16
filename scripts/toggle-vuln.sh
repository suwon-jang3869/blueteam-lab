#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-}"
if [[ "$MODE" != "on" && "$MODE" != "off" ]]; then
  echo "사용법: sudo toggle-vuln.sh on|off"
  exit 1
fi

# 앱의 VULN_MODE 환경변수를 바꾸고 재시작
sed -i "s/Environment=VULN_MODE=.*/Environment=VULN_MODE=${MODE}/" /etc/systemd/system/blueteam.service
systemctl daemon-reload
systemctl restart blueteam

# nginx의 디렉터리 목록 노출 여부도 같이 전환
if [[ "$MODE" == "on" ]]; then
  sed -i "s/autoindex .*/autoindex on;/" /etc/nginx/sites-available/blueteam
else
  sed -i "s/autoindex .*/autoindex off;/" /etc/nginx/sites-available/blueteam
fi
nginx -t
systemctl reload nginx

echo "VULN_MODE = ${MODE}"