#!/usr/bin/env bash
# Installation / mise a jour de la plateforme sur la machine virtuelle Azure.
# A lancer en root (portail Azure : Operations > Executer la commande > RunShellScript) :
#   curl -fsSL https://raw.githubusercontent.com/Ikram79197/paas-project/main/deploy/install.sh | bash
set -euo pipefail

REPO=https://github.com/Ikram79197/paas-project.git
DIR=/opt/paas-project
LOG=/var/log/paas-install.log

# 1. Recuperer (ou mettre a jour) le code
if [ -d "$DIR/.git" ]; then
  git -C "$DIR" pull --ff-only
else
  git clone "$REPO" "$DIR"
fi
cd "$DIR"

# 2. Adresse IP publique de la VM -> domaine <ip>.sslip.io
IP=$(curl -s -H Metadata:true \
  "http://169.254.169.254/metadata/instance/network/interface/0/ipv4/ipAddress/0/publicIpAddress?api-version=2021-02-01&format=text" || true)
[ -n "$IP" ] || IP=$(curl -s https://api.ipify.org)
#    (ou un vrai domaine : curl ... | PAAS_DOMAIN=mon-domaine.tech bash)
CUSTOM_DOMAIN="${PAAS_DOMAIN:-}"
DOMAIN="${CUSTOM_DOMAIN:-$IP.sslip.io}"

# 3. Fichier .env : secrets aleatoires generes une seule fois (jamais dans Git)
if [ ! -f .env ]; then
  cat > .env <<EOF
POSTGRES_USER=paas
POSTGRES_PASSWORD=$(openssl rand -hex 16)
POSTGRES_DB=paas
JWT_SECRET=$(openssl rand -hex 32)
GRAFANA_PASSWORD=$(openssl rand -hex 12)
PAAS_DOMAIN=$DOMAIN
PAAS_ENTRYPOINT=websecure
EOF
  chmod 600 .env
else
  # Un vrai domaine deja configure est conserve ; sinon l'IP a pu changer -> on met a jour sslip.io
  CURRENT=$(grep '^PAAS_DOMAIN=' .env | cut -d= -f2)
  if [ -z "$CUSTOM_DOMAIN" ] && [ -n "$CURRENT" ] && [[ "$CURRENT" != *.sslip.io ]]; then
    DOMAIN="$CURRENT"
  fi
  sed -i "s/^PAAS_DOMAIN=.*/PAAS_DOMAIN=$DOMAIN/" .env
fi

# 4. Construire et demarrer toute la plateforme (journal complet dans $LOG)
echo "Construction en cours (quelques minutes)..."
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build > "$LOG" 2>&1 \
  || { tail -n 30 "$LOG"; exit 1; }

docker compose -f docker-compose.yml -f docker-compose.prod.yml ps --format '{{.Name}}  {{.Status}}'
echo
echo "Portail : https://paas.$DOMAIN"
echo "Grafana : https://grafana.$DOMAIN (utilisateur admin, mot de passe : GRAFANA_PASSWORD dans $DIR/.env)"
