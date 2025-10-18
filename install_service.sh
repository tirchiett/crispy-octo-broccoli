#!/usr/bin/env bash
# install_service.sh
# Uso: sudo ./install_service.sh /absolute/path/to/project user [use-docker-compose-plugin]
# Esegue: sostituisce WorkingDirectory e User nella unit file, copia in /etc/systemd/system,
# ricarica systemd, abilita e avvia il servizio.

set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: sudo $0 /absolute/path/to/project user [use-docker-compose-plugin]"
  exit 1
fi

PROJECT_DIR="$1"
RUN_USER="$2"
USE_PLUGIN="${3:-no}"

SERVICE_SRC="$PROJECT_DIR/deploy/systemd/vinted-bot.service"
SERVICE_TMP="/tmp/vinted-bot.service"
SERVICE_DST="/etc/systemd/system/vinted-bot.service"

if [ ! -f "$SERVICE_SRC" ]; then
  echo "Service file not found at $SERVICE_SRC"
  exit 1
fi

# Ensure PROJECT_DIR is absolute
case "$PROJECT_DIR" in
  /*) ;;
  *) echo "Please provide an absolute path for PROJECT_DIR"; exit 1;;
esac

# Copy and replace WorkingDirectory and User
sed "s|WorkingDirectory=.*|WorkingDirectory=${PROJECT_DIR}|; s|User=.*|User=${RUN_USER}|" "$SERVICE_SRC" > "$SERVICE_TMP"

# Optionally switch ExecStart/ExecStop for 'docker compose' plugin if requested
if [ "$USE_PLUGIN" = "yes" ] || [ "$USE_PLUGIN" = "true" ]; then
  sed -i "s|ExecStart=.*|ExecStart=/usr/bin/docker compose -f ${PROJECT_DIR}/docker-compose.yml up -d --build|" "$SERVICE_TMP" || true
  sed -i "s|ExecStop=.*|ExecStop=/usr/bin/docker compose -f ${PROJECT_DIR}/docker-compose.yml down|" "$SERVICE_TMP" || true
fi

# Copy to systemd folder (requires sudo)
cp "$SERVICE_TMP" "$SERVICE_DST"
chmod 644 "$SERVICE_DST"

# Reload systemd and enable/start service
systemctl daemon-reload
systemctl enable vinted-bot.service
systemctl start vinted-bot.service

echo "Service installed and started. Check status with: sudo systemctl status vinted-bot.service"
echo "Logs: sudo journalctl -u vinted-bot.service -f"
