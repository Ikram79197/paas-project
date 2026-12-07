# Image de l'API FastAPI de la plateforme
FROM python:3.12-slim

# git : necessaire pour cloner les depots des utilisateurs
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# --root-path /api : l'API est servie derriere Nginx sous /api (Swagger : /api/docs)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--root-path", "/api"]
