#!/bin/bash
set -euo pipefail
export WEB_PORT=8080 WEB_BIND=127.0.0.1 UI_ORIGIN=https://signal.13-211-35-29.sslip.io
docker compose up -d --build
cd ansible
ansible-playbook -i inventory.ini install_monitoring.yml
curl -fsS --retry 6 --retry-all-errors localhost:8080/api/health | grep -Eq '"model_ready": *true'
