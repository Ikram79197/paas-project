# Mini-PaaS : plateforme de déploiement type Heroku

Plateforme PaaS privée qui déploie automatiquement des applications web
à partir d'un dépôt Git, dans des conteneurs Docker, avec un sous-domaine par application.

## Structure

```
paas-project/
├── docker-compose.yml   # Traefik + PostgreSQL (+ whoami de test)
├── backend/             # API FastAPI + moteur de déploiement (deployer.py)
├── frontend/            # Portail React
├── monitoring/          # Prometheus, Grafana, cAdvisor
├── sample-apps/         # Applications de test (Flask, Node, statique)
└── docs/                # Rapport, schémas
```

## Lancer l'infrastructure

```powershell
Copy-Item .env.example .env
docker compose up -d
```

- Test de routage : http://whoami.localhost
- Dashboard Traefik : http://traefik.localhost

## Stack

Docker, Traefik, PostgreSQL, FastAPI, Docker SDK Python, React,
Prometheus, cAdvisor, Grafana, Azure.
