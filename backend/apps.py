"""Routes de gestion des applications. Chaque utilisateur ne voit que ses applications."""

from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

import addons
import deployer
from auth import get_current_user
from config import MAX_INSTANCES
from database import SessionLocal, get_db
from models import App, Deployment, User
from schemas import AppCreate, AppOut, AppUpdate, DatabaseIn, DatabaseOut, DeploymentOut, ScaleIn

router = APIRouter(prefix="/apps", tags=["Applications"])


# ---------------------------------------------------------------- helpers

def _get_owned_app(name: str, user: User, db: Session) -> App:
    app = db.scalar(select(App).where(App.name == name, App.owner_id == user.id))
    if app is None:
        raise HTTPException(status_code=404, detail="Application introuvable")
    return app


def _to_out(app: App) -> AppOut:
    """Statut en base, complete par l'etat reel des conteneurs Docker."""
    status = app.status
    if status in ("running", "stopped"):
        live = deployer.status(app.name)["status"]
        status = {"running": "running", "partial": "running"}.get(live, "stopped")
    out = AppOut.model_validate(app)
    out.status = status
    out.url = deployer._url(app.name)
    out.webhook_path = f"/api/webhooks/github/{app.name}"
    if app.db_engine and app.db_password:
        name = addons.db_name_for(app.name)
        host, port = addons.host_port(app.db_engine)
        env = addons.env_for(app.db_engine, app.name, app.db_password)
        out.database = DatabaseOut(engine=app.db_engine, engine_label=addons.LABELS[app.db_engine],
                                   status=app.db_status or "ready", error=app.db_error,
                                   name=name, user=name, host=host, port=port, password=app.db_password,
                                   url=env["DATABASE_URL"], jdbc_url=env["SPRING_DATASOURCE_URL"])
    return out


def app_env(app: App) -> dict[str, str]:
    """Variables des conteneurs : celles de la base (add-on) puis celles de l'utilisateur (prioritaires)."""
    ready = app.db_engine and app.db_password and app.db_status in (None, "ready")
    env = addons.env_for(app.db_engine, app.name, app.db_password) if ready else {}
    return {**env, **(app.env or {})}


def _check_instances(n: int) -> None:
    if n > MAX_INSTANCES:
        raise HTTPException(status_code=400, detail=f"Maximum {MAX_INSTANCES} instances par application")


def _run_deploy(app_id: int, deployment_id: int) -> None:
    """Tache de fond : execute le deploiement et enregistre le resultat."""
    db = SessionLocal()
    try:
        app = db.get(App, app_id)
        dep = db.get(Deployment, deployment_id)
        if app is None or dep is None:  # application supprimee entre-temps
            return
        try:
            result = deployer.deploy(app.name, app.repo_url, app_env(app), app.instances, branch=app.branch)
            dep.status, app.status, app.language = "success", "running", result.language
            dep.logs = "\n".join(result.logs)
        except deployer.DeployError as exc:
            dep.status, app.status, dep.logs = "failed", "failed", str(exc)
        except Exception as exc:  # erreur Docker inattendue
            dep.status, app.status, dep.logs = "failed", "failed", f"Erreur interne : {exc}"
        dep.finished_at = datetime.now(timezone.utc)
        db.commit()
    finally:
        db.close()


def start_deployment(app: App, db: Session, tasks: BackgroundTasks,
                     trigger: str = "manual", commit: str | None = None) -> Deployment:
    """Cree la ligne d'historique et lance le deploiement en arriere-plan (bouton ou webhook)."""
    if app.status == "building":
        raise HTTPException(status_code=409, detail="Un deploiement est deja en cours")
    dep = Deployment(app_id=app.id, trigger=trigger, commit=commit)
    app.status = "building"
    db.add(dep)
    db.commit()
    db.refresh(dep)
    tasks.add_task(_run_deploy, app.id, dep.id)
    return dep


# ---------------------------------------------------------------- CRUD

@router.get("", response_model=list[AppOut])
def list_apps(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    apps = db.scalars(select(App).where(App.owner_id == user.id).order_by(App.created_at.desc()))
    return [_to_out(a) for a in apps]


# Sous-domaines et routeurs Traefik deja utilises par la plateforme elle-meme
RESERVED_NAMES = {"paas", "api", "web", "portal", "db", "adminer", "traefik", "dashboard",
                  "whoami", "grafana", "prometheus", "cadvisor", "postgres"}


@router.post("", response_model=AppOut, status_code=201)
def create_app(data: AppCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _check_instances(data.instances)
    if data.name in RESERVED_NAMES:
        raise HTTPException(status_code=409, detail="Ce nom est reserve par la plateforme")
    if db.scalar(select(App).where(App.name == data.name)):
        raise HTTPException(status_code=409, detail="Ce nom est deja pris")
    app = App(name=data.name, owner_id=user.id, repo_url=data.repo_url, branch=data.branch,
              auto_deploy=data.auto_deploy, env=data.env, instances=data.instances)
    db.add(app)
    db.commit()
    db.refresh(app)
    return _to_out(app)


@router.get("/{name}", response_model=AppOut)
def get_app(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_out(_get_owned_app(name, user, db))


@router.patch("/{name}", response_model=AppOut)
def update_app(name: str, data: AppUpdate, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    """Modifie le depot, la branche, l'auto-deploiement ou les variables (pris en compte au prochain deploiement)."""
    app = _get_owned_app(name, user, db)
    if data.repo_url is not None:
        app.repo_url = data.repo_url
    if data.branch is not None:
        app.branch = data.branch
    if data.auto_deploy is not None:
        app.auto_deploy = data.auto_deploy
    if data.env is not None:
        app.env = data.env
    db.commit()
    return _to_out(app)


@router.delete("/{name}", status_code=204)
def delete_app(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = _get_owned_app(name, user, db)
    if app.status == "building":
        raise HTTPException(status_code=409, detail="Attendre la fin du deploiement en cours")
    deployer.remove(app.name)
    if app.db_engine:
        try:
            addons.drop(app.db_engine, app.name)
        except Exception:  # la suppression de l'app ne doit pas etre bloquee par le serveur de base
            pass
    db.delete(app)
    db.commit()


# ---------------------------------------------------------------- cycle de vie

@router.post("/{name}/deploy", response_model=DeploymentOut, status_code=202)
def deploy_app(name: str, tasks: BackgroundTasks, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    """Lance le deploiement en arriere-plan ; suivre via GET /apps/{name}."""
    return start_deployment(_get_owned_app(name, user, db), db, tasks)


@router.get("/{name}/deployments", response_model=list[DeploymentOut])
def list_deployments(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_owned_app(name, user, db).deployments


@router.post("/{name}/stop", response_model=AppOut)
def stop_app(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = _get_owned_app(name, user, db)
    deployer.stop(app.name)
    app.status = "stopped"
    db.commit()
    return _to_out(app)


@router.post("/{name}/start", response_model=AppOut)
def start_app(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = _get_owned_app(name, user, db)
    deployer.start(app.name)
    app.status = "running"
    db.commit()
    return _to_out(app)


@router.post("/{name}/restart", response_model=AppOut)
def restart_app(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = _get_owned_app(name, user, db)
    deployer.restart(app.name)
    app.status = "running"
    db.commit()
    return _to_out(app)


@router.post("/{name}/scale", response_model=AppOut)
def scale_app(name: str, data: ScaleIn, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    _check_instances(data.instances)
    app = _get_owned_app(name, user, db)
    deployer.scale(app.name, data.instances)
    app.instances = data.instances
    db.commit()
    return _to_out(app)


# ---------------------------------------------------------------- add-on base de donnees

def _create_database(app_id: int) -> None:
    """Tache de fond : cree la base (SQL Server peut mettre ~30 s a demarrer), puis redeploie l'app."""
    db = SessionLocal()
    try:
        app = db.get(App, app_id)
        if app is None:
            return
        try:
            addons.create(app.db_engine, app.name, app.db_password)
            app.db_status, app.db_error = "ready", None
        except Exception as exc:
            app.db_status, app.db_error = "failed", str(exc)[:400]
        db.commit()
        # L'app deja deployee est redeployee pour recevoir les variables de connexion
        if app.db_status == "ready" and app.status in ("running", "stopped", "failed"):
            dep = Deployment(app_id=app.id, trigger="manual", commit="base de donnees ajoutee")
            app.status = "building"
            db.add(dep)
            db.commit()
            _run_deploy(app.id, dep.id)
    finally:
        db.close()


@router.get("/{name}/database/suggest")
def suggest_database(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Devine le moteur de base utilise par le code (pom.xml, requirements.txt, package.json...)."""
    app = _get_owned_app(name, user, db)
    path = deployer.WORKSPACE_DIR / app.name
    if not path.is_dir() and app.status != "building":
        try:  # code jamais recupere : on clone le depot pour l'analyser
            deployer.fetch_source(app.name, app.repo_url, [], app.branch)
        except Exception:
            pass
    engine = addons.detect(path)
    return {"engine": engine, "label": addons.LABELS.get(engine)}


@router.post("/{name}/database", response_model=AppOut, status_code=202)
def add_database(name: str, data: DatabaseIn, tasks: BackgroundTasks,
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Cree une base dediee (PostgreSQL, MySQL ou SQL Server) ; les variables sont injectees et l'app redeployee."""
    app = _get_owned_app(name, user, db)
    if app.db_engine:
        raise HTTPException(status_code=409, detail="Cette application a deja une base de donnees")
    if app.status == "building":
        raise HTTPException(status_code=409, detail="Attendre la fin du deploiement en cours")
    app.db_engine, app.db_password = data.engine, addons.new_password()
    app.db_status, app.db_error = "creating", None
    db.commit()
    tasks.add_task(_create_database, app.id)
    return _to_out(app)


@router.delete("/{name}/database", response_model=AppOut)
def delete_database(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Supprime definitivement la base de l'application (prise en compte au prochain deploiement)."""
    app = _get_owned_app(name, user, db)
    if not app.db_engine:
        raise HTTPException(status_code=404, detail="Cette application n'a pas de base de donnees")
    if app.status == "building" or app.db_status == "creating":
        raise HTTPException(status_code=409, detail="Attendre la fin de l'operation en cours")
    try:
        addons.drop(app.db_engine, app.name)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Suppression impossible : {exc}")
    app.db_engine = app.db_password = app.db_status = app.db_error = None
    db.commit()
    return _to_out(app)

# ---------------------------------------------------------------- supervision

@router.get("/{name}/logs")
def app_logs(name: str, tail: int = 100, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    app = _get_owned_app(name, user, db)
    return {"name": app.name, "logs": deployer.logs(app.name, tail=min(tail, 1000))}


@router.get("/{name}/stats")
def app_stats(name: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app = _get_owned_app(name, user, db)
    return {"name": app.name, "instances": deployer.stats(app.name)}
