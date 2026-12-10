# Mini-PaaS : plateforme de déploiement type Heroku

Plateforme PaaS privée qui déploie automatiquement des applications web
à partir d'un dépôt Git, dans des conteneurs Docker, avec un sous-domaine par application.

## Structure

```
paas-project/
├── docker-compose.yml   # Toute la plateforme : Traefik, PostgreSQL, API, portail
├── backend/             # API FastAPI + moteur de déploiement (deployer.py)
├── frontend/            # Portail React (servi par Nginx)
├── monitoring/          # Prometheus, Grafana, cAdvisor
├── sample-apps/         # Applications de test (Flask, Node, statique)
└── docs/                # Rapport, schémas
```

## Lancer la plateforme

```powershell
Copy-Item .env.example .env
docker compose up -d --build
```

- Portail : http://paas.localhost
- Swagger de l'API : http://paas.localhost/api/docs
- Supervision (Grafana) : http://grafana.localhost
- Prometheus : http://prometheus.localhost
- Base de données (Adminer) : http://db.localhost
- Dashboard Traefik : http://traefik.localhost
- Test de routage : http://whoami.localhost

## Production sur Azure

Machine virtuelle Ubuntu 24.04 créée depuis le portail Azure avec `deploy/cloud-init.yml`
(Docker + arrêt automatique à 23:00). Installation ou mise à jour, en root sur la VM :

```bash
curl -fsSL https://raw.githubusercontent.com/Ikram79197/paas-project/main/deploy/install.sh | bash
```

- Portail : `https://paas.<ip>.sslip.io` (HTTPS Let's Encrypt)
- Grafana : `https://grafana.<ip>.sslip.io`
- Webhook GitHub : `https://paas.<ip>.sslip.io/api/webhooks/github/<app>`

## Mode développement (rechargement à chaud)

```powershell
cd backend; .venv\Scripts\uvicorn main:app --reload --port 8000
cd frontend; npm run dev   # http://localhost:5180
```

## Stack

Docker, Traefik, PostgreSQL, FastAPI, Docker SDK Python, React,
Prometheus, cAdvisor, Grafana, Azure.
