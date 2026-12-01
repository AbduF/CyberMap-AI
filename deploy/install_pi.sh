#!/usr/bin/env bash
# CyberMap AI - one-shot Raspberry Pi installer.
# Creates .venv, installs requirements, runs the test suite, installs the
# systemd service and prints the dashboard URL.
set -e
cd "$(dirname "$0")/.."

echo "==> Creating virtualenv"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

echo "==> Running test suite"
.venv/bin/python -m pytest tests/ -q

echo "==> Installing systemd service"
sudo cp deploy/cybermap-ai.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now cybermap-ai

IP=$(hostname -I | awk '{print $1}')
echo ""
echo "==> CyberMap AI is running:  http://${IP}:8000"
echo "    logs: journalctl -u cybermap-ai -f"
