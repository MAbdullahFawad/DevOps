#!/bin/bash
set -euo pipefail
export WEB_PORT=80
docker compose up -d --build
cd ansible
ansible-playbook -i inventory.ini install_monitoring.yml
curl -fsS --retry 6 --retry-all-errors localhost/api/health | grep -Eq '"model_ready": *true'
