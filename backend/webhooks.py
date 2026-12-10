"""
Webhook GitHub : redeploiement automatique a chaque push.

Configuration dans GitHub (Settings > Webhooks > Add webhook) :
  - Payload URL  : http(s)://<plateforme>/api/webhooks/github/<nom-app>
  - Content type : application/json
  - Secret       : le webhook_secret de l'app (visible dans le portail)
  - Evenement    : Just the push event

GitHub signe chaque message avec le secret (en-tete X-Hub-Signature-256).
On recalcule la signature : si elle ne correspond pas, le message est refuse.
"""

import hashlib
import hmac
import json

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from apps import start_deployment
from database import get_db
from models import App

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


def _valid_signature(secret: str, body: bytes, signature: str | None) -> bool:
    if not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    # compare_digest : comparaison en temps constant (evite de deviner la signature)
    return hmac.compare_digest(expected, signature)


@router.post("/github/{name}", status_code=202)
async def github_webhook(
    name: str,
    request: Request,
    tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    x_github_event: str = Header(default=""),
    x_hub_signature_256: str | None = Header(default=None),
):
    body = await request.body()
    app = db.scalar(select(App).where(App.name == name))
    # Meme reponse si l'app n'existe pas ou si la signature est fausse : on ne divulgue rien
    if app is None or not _valid_signature(app.webhook_secret, body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Signature invalide")

    if x_github_event == "ping":  # envoye par GitHub a la creation du webhook
        return {"message": "pong : webhook bien configure"}
    if x_github_event != "push":
        return {"message": f"Evenement '{x_github_event}' ignore"}

    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(status_code=400, detail="JSON invalide")

    # "refs/heads/main" -> "main"
    pushed_branch = payload.get("ref", "").removeprefix("refs/heads/")
    if pushed_branch != app.branch:
        return {"message": f"Push sur '{pushed_branch}' ignore (branche deployee : '{app.branch}')"}
    if not app.auto_deploy:
        return {"message": "Deploiement automatique desactive pour cette application"}

    head = payload.get("head_commit") or {}
    commit = None
    if head.get("id"):
        first_line = (head.get("message") or "").splitlines()[0] if head.get("message") else ""
        commit = f"{head['id'][:7]} {first_line}"[:200]

    if app.status == "building":
        return {"message": "Un deploiement est deja en cours, push ignore"}
    dep = start_deployment(app, db, tasks, trigger="webhook", commit=commit)
    return {"message": "Deploiement lance", "deployment_id": dep.id, "commit": commit}
