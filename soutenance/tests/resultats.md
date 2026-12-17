# Résultats des tests (14/12/2026)

Outil : `soutenance/tests/loadtest.py` (clients HTTP en parallèle, connexions persistantes).
Chaque instance d'application est limitée à 256 Mo de RAM et 0,5 CPU.

## 1. Performance : montée en charge horizontale
App `node-demo` (Node.js), 32 clients simultanés pendant 20 s, plateforme en local (Docker Desktop).

| Instances | Débit (req/s) | Latence médiane | Latence p95 | Erreurs | Gain vs 1 instance |
|---|---|---|---|---|---|
| 1 | 1 662 | 9 ms | 69 ms | 0 | — |
| 2 | 2 419 | 7 ms | 50 ms | 0 | +46 % |
| 3 | 2 866 | 7 ms | 37 ms | 0 | +72 % |

Lecture : le débit augmente avec le nombre d'instances et la latence p95 baisse de 46 %.
Le gain n'est pas linéaire : Traefik et la machine de test deviennent le facteur limitant.

## 2. Résilience : arrêt brutal d'une instance pendant la charge
App `node-demo` avec 2 instances, 16 clients pendant 30 s, `docker kill` de l'instance 1 à T+10 s.

| Version | Requêtes réussies | Erreurs | Interruption | Après la panne |
|---|---|---|---|---|
| Sans relance (avant) | 53 738 | 104 (0,19 %) | ~4 s | service continu sur l'instance 2 (~1 900 req/s) |
| Avec middleware *retry* Traefik (après) | 47 839 | 19 (0,04 %) | ~4 s | service continu sur l'instance 2 |

Lecture : le load balancing évite l'arrêt du service. La relance automatique de Traefik
divise les erreurs par 5. Il reste ~4 s de requêtes en attente : c'est le temps que Traefik
retire l'instance morte (piste d'amélioration : health checks actifs).

## 3. Sécurité (VM Azure 74.148.50.31, testé depuis Internet)

| Test | Attendu | Résultat |
|---|---|---|
| Ports ouverts | 22, 80, 443 seulement | ✅ 22, 80, 443 ouverts · 5432, 8080, 8082, 9090, 3000, 2375 fermés |
| HTTP | Redirection HTTPS | ✅ 301 → https:// |
| Certificat | Let's Encrypt valide | ✅ vérifié par le client (aucune alerte) |
| API sans token | Refus | ✅ 401 |
| API avec faux token JWT | Refus | ✅ 401 |
| Webhook avec mauvaise signature | Refus | ✅ 401 « Signature invalide » |
| Prometheus / dashboard Traefik depuis Internet | Non exposés | ✅ inaccessibles (404) |
| Isolation des apps | Limites par conteneur | ✅ 256 Mo · 0,5 CPU par instance |
