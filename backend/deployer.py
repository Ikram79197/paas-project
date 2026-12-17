"""
Moteur de deploiement du PaaS.

Cycle d'un deploiement :
    1. recuperer le code   (git clone, ou copie d'un dossier local en dev)
    2. detecter le langage (Dockerfile, Java Maven/Gradle, PHP, Python, Node.js, statique)
    3. construire l'image  (docker build avec le template du langage)
    4. lancer le(s) conteneur(s) sur le reseau paas-net avec des labels Traefik
       -> l'application devient accessible sur http(s)://<nom>.<PAAS_DOMAIN>

Utilisable en ligne de commande (voir la fin du fichier) et, en J4, par l'API FastAPI.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import docker
from docker.errors import BuildError, NotFound

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
WORKSPACE_DIR = BASE_DIR / "workspace"

NETWORK = os.environ.get("PAAS_NETWORK", "paas-net")
DOMAIN = os.environ.get("PAAS_DOMAIN", "localhost")
# Point d'entree Traefik : "web" (HTTP, en local) ou "websecure" (HTTPS, en production)
ENTRYPOINT = os.environ.get("PAAS_ENTRYPOINT", "web")
SCHEME = "https" if ENTRYPOINT == "websecure" else "http"
DEFAULT_MEMORY = os.environ.get("PAAS_DEFAULT_MEMORY", "256m")
DEFAULT_CPUS = float(os.environ.get("PAAS_DEFAULT_CPUS", "0.5"))

# Port d'ecoute interne selon le langage (convention des templates)
PORTS = {"python": 8000, "node": 8000, "static": 80, "maven": 8000, "gradle": 8000, "php": 80}

# Nom d'application : minuscules, chiffres et tirets (devient un sous-domaine)
NAME_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,30}[a-z0-9])?$")

client = docker.from_env()


class DeployError(Exception):
    """Erreur lisible renvoyee a l'utilisateur (et plus tard par l'API)."""


@dataclass
class DeployResult:
    name: str
    language: str
    image: str
    url: str
    instances: int
    logs: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- helpers

def _check_name(name: str) -> None:
    if not NAME_RE.match(name):
        raise DeployError(
            "Nom invalide : utiliser des minuscules, chiffres et tirets (ex: mon-app)."
        )


def _image_tag(name: str) -> str:
    return f"paas/{name}:latest"


def _url(name: str) -> str:
    return f"{SCHEME}://{name}.{DOMAIN}"


def _containers(name: str, all_: bool = True):
    """Conteneurs d'une application, tries par numero d'instance."""
    found = client.containers.list(all=all_, filters={"label": f"paas.app={name}"})
    return sorted(found, key=lambda c: int(c.labels.get("paas.instance", "0")))


# ---------------------------------------------------------------- etapes

def fetch_source(name: str, source: str, logs: list[str], branch: str | None = None) -> Path:
    """Etape 1 : recupere le code dans workspace/<name> (branche par defaut du depot si branch est vide)."""
    dest = WORKSPACE_DIR / name
    if dest.exists():
        shutil.rmtree(dest, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    WORKSPACE_DIR.mkdir(exist_ok=True)

    local = Path(source)
    if local.is_dir():
        logs.append(f"Copie du dossier local {local}")
        shutil.copytree(local, dest, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__"))
    else:
        cmd = ["git", "-c", "credential.helper=", "clone", "--depth", "1"]
        if branch:
            cmd += ["--branch", branch]
        logs.append(f"git clone {source}" + (f" (branche {branch})" if branch else ""))
        # Pas de demande de login : un depot prive ou inexistant doit echouer tout de suite
        git_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
        try:
            result = subprocess.run(
                cmd + ["--", source, str(dest)],
                capture_output=True, text=True, env=git_env, timeout=120,
            )
        except subprocess.TimeoutExpired:
            raise DeployError("Le git clone a depasse 2 minutes.")
        if result.returncode != 0:
            err = result.stderr.strip()
            if "Remote branch" in err:
                raise DeployError(f"La branche '{branch}' n'existe pas dans ce depot.")
            if "could not read Username" in err or "not found" in err:
                raise DeployError("Depot introuvable ou prive : verifier l'URL et que le depot est public.")
            raise DeployError(f"Echec du git clone : {err}")
    return dest


# Fichier caracteristique -> langage (dans l'ordre : le premier trouve l'emporte)
MARKERS = [
    ("Dockerfile", "dockerfile"),
    ("pom.xml", "maven"),            # Java (Spring Boot...) avec Maven
    ("build.gradle", "gradle"),      # Java avec Gradle
    ("build.gradle.kts", "gradle"),
    ("composer.json", "php"),
    ("index.php", "php"),
    ("requirements.txt", "python"),
    ("package.json", "node"),
    ("index.html", "static"),
]


def _language_of(path: Path) -> str | None:
    for marker, language in MARKERS:
        if (path / marker).is_file():
            return language
    return None


def detect_language(path: Path, logs: list[str] | None = None) -> tuple[str, Path]:
    """Etape 2 : detecte le type d'application et son dossier.

    On regarde la racine du depot, puis ses sous-dossiers directs : un depot
    qui contient une seule application dans un sous-dossier est aussi accepte.
    """
    language = _language_of(path)
    if language:
        return language, path

    found = [(d, _language_of(d)) for d in sorted(path.iterdir())
             if d.is_dir() and not d.name.startswith(".")]
    found = [(d, lang) for d, lang in found if lang]
    if len(found) == 1:
        sub, language = found[0]
        if logs is not None:
            logs.append(f"Application trouvee dans le sous-dossier {sub.name}/")
        return language, sub
    if len(found) > 1:
        names = ", ".join(d.name for d, _ in found)
        raise DeployError(f"Plusieurs applications dans ce depot ({names}) : en garder une par depot.")
    raise DeployError(
        "Langage non reconnu : il faut un Dockerfile, pom.xml / build.gradle (Java), "
        "composer.json / index.php (PHP), requirements.txt (Python), package.json (Node.js) "
        "ou index.html (site statique)."
    )


def build_image(name: str, path: Path, language: str, logs: list[str]) -> str:
    """Etape 3 : construit l'image Docker de l'application."""
    if language == "dockerfile":
        dockerfile = "Dockerfile"
    else:
        dockerfile = "Dockerfile.paas"
        shutil.copy(TEMPLATES_DIR / f"Dockerfile.{language}", path / dockerfile)

    dockerignore = path / ".dockerignore"
    if not dockerignore.exists():
        dockerignore.write_text(".git\nnode_modules\n__pycache__\ntarget\nDockerfile.paas\n.dockerignore\n")

    tag = _image_tag(name)
    logs.append(f"docker build -t {tag} ({language})")
    try:
        _, build_logs = client.images.build(path=str(path), dockerfile=dockerfile, tag=tag, rm=True)
    except BuildError as exc:
        details = [c.get("stream", "").strip() for c in exc.build_log if c.get("stream")]
        raise DeployError("Echec du build :\n" + "\n".join(details[-15:])) from exc
    for chunk in build_logs:
        line = chunk.get("stream", "").strip()
        if line:
            logs.append(line)
    return tag


def _app_port(image_tag: str, language: str) -> int:
    if language in PORTS:
        return PORTS[language]
    exposed = client.images.get(image_tag).attrs["Config"].get("ExposedPorts") or {}
    return int(next(iter(exposed), "8000/tcp").split("/")[0])


def _run_instance(name: str, image: str, port: int, language: str, index: int,
                  env: dict[str, str], memory: str, cpus: float):
    """Etape 4 : lance une instance avec les labels Traefik."""
    labels = {
        "paas.app": name,
        "paas.instance": str(index),
        "paas.language": language,
        "paas.port": str(port),
        "traefik.enable": "true",
        f"traefik.http.routers.{name}.rule": f"Host(`{name}.{DOMAIN}`)",
        f"traefik.http.routers.{name}.entrypoints": ENTRYPOINT,
        # Meme nom de service sur toutes les instances -> Traefik fait le load balancing
        f"traefik.http.services.{name}.loadbalancer.server.port": str(port),
        # Resilience : si une instance tombe, Traefik renvoie la requete vers une autre
        f"traefik.http.middlewares.{name}-retry.retry.attempts": "3",
        f"traefik.http.middlewares.{name}-retry.retry.initialinterval": "50ms",
        f"traefik.http.routers.{name}.middlewares": f"{name}-retry",
    }
    return client.containers.run(
        image,
        name=f"paas-{name}-{index}",
        detach=True,
        network=NETWORK,
        environment=env,
        labels=labels,
        mem_limit=memory,
        nano_cpus=int(cpus * 1e9),
        restart_policy={"Name": "unless-stopped"},
    )


# ---------------------------------------------------------------- API publique

def deploy(name: str, source: str, env: dict[str, str] | None = None, instances: int = 1,
           memory: str = DEFAULT_MEMORY, cpus: float = DEFAULT_CPUS,
           branch: str | None = None) -> DeployResult:
    """Deploie (ou redeploie) une application de bout en bout."""
    _check_name(name)
    logs: list[str] = []
    path = fetch_source(name, source, logs, branch)
    language, path = detect_language(path, logs)
    logs.append(f"Langage detecte : {language}")
    image = build_image(name, path, language, logs)
    port = _app_port(image, language)

    remove(name, keep_image=True)  # redeploiement : on remplace les anciennes instances
    for i in range(1, instances + 1):
        _run_instance(name, image, port, language, i, env or {}, memory, cpus)
    logs.append(f"{instances} instance(s) demarree(s) -> {_url(name)}")
    return DeployResult(name, language, image, _url(name), instances, logs)


def scale(name: str, instances: int) -> int:
    """Ajuste le nombre d'instances (scaling horizontal)."""
    if instances < 1:
        raise DeployError("Il faut au moins 1 instance (utiliser stop pour arreter).")
    current = _containers(name)
    if not current:
        raise DeployError(f"Application '{name}' introuvable.")
    ref = current[0]
    labels = ref.labels
    host = ref.attrs["HostConfig"]
    env = dict(e.split("=", 1) for e in ref.attrs["Config"]["Env"] or [])

    for c in current[instances:]:  # trop d'instances : on supprime les dernieres
        c.remove(force=True)
    for i in range(len(current) + 1, instances + 1):  # pas assez : on en ajoute
        _run_instance(name, ref.image.tags[0], int(labels["paas.port"]), labels["paas.language"],
                      i, env, host.get("Memory") or DEFAULT_MEMORY,
                      (host.get("NanoCpus") or DEFAULT_CPUS * 1e9) / 1e9)
    return instances


def stop(name: str) -> None:
    for c in _containers(name):
        c.stop(timeout=5)


def start(name: str) -> None:
    for c in _containers(name):
        c.start()


def restart(name: str) -> None:
    for c in _containers(name):
        c.restart(timeout=5)


def remove(name: str, keep_image: bool = False) -> None:
    for c in _containers(name):
        c.remove(force=True)
    if not keep_image:
        try:
            client.images.remove(_image_tag(name), force=True)
        except NotFound:
            pass
        shutil.rmtree(WORKSPACE_DIR / name, ignore_errors=True)


def logs(name: str, tail: int = 100) -> str:
    out = []
    for c in _containers(name):
        out.append(f"--- {c.name} ---")
        out.append(c.logs(tail=tail).decode(errors="replace"))
    return "\n".join(out)


def status(name: str) -> dict:
    cs = _containers(name)
    if not cs:
        return {"name": name, "status": "absent", "instances": 0, "url": _url(name)}
    states = [c.status for c in cs]
    overall = "running" if all(s == "running" for s in states) else (
        "stopped" if all(s != "running" for s in states) else "partial")
    return {
        "name": name,
        "status": overall,
        "instances": len(cs),
        "language": cs[0].labels.get("paas.language"),
        "url": _url(name),
        "containers": [{"name": c.name, "status": c.status} for c in cs],
    }


def stats(name: str) -> list[dict]:
    """CPU (%) et memoire (Mo) de chaque instance en cours d'execution."""
    result = []
    for c in _containers(name, all_=False):
        s = c.stats(stream=False)
        cpu_delta = s["cpu_stats"]["cpu_usage"]["total_usage"] - s["precpu_stats"]["cpu_usage"]["total_usage"]
        sys_delta = s["cpu_stats"].get("system_cpu_usage", 0) - s["precpu_stats"].get("system_cpu_usage", 0)
        ncpu = s["cpu_stats"].get("online_cpus", 1)
        cpu = (cpu_delta / sys_delta) * ncpu * 100 if sys_delta > 0 else 0.0
        mem = s["memory_stats"].get("usage", 0) / 1024 / 1024
        limit = s["memory_stats"].get("limit", 0) / 1024 / 1024
        result.append({"container": c.name, "cpu_percent": round(cpu, 2),
                       "memory_mb": round(mem, 1), "memory_limit_mb": round(limit)})
    return result


def list_apps() -> list[dict]:
    names = {c.labels["paas.app"] for c in client.containers.list(all=True, filters={"label": "paas.app"})}
    return [status(n) for n in sorted(names)]


# ---------------------------------------------------------------- CLI de test

def _cli() -> None:
    p = argparse.ArgumentParser(description="Moteur de deploiement du PaaS")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("deploy", help="deployer une application")
    d.add_argument("name")
    d.add_argument("source", help="URL Git ou dossier local")
    d.add_argument("--env", action="append", default=[], metavar="CLE=VALEUR")
    d.add_argument("--instances", type=int, default=1)

    s = sub.add_parser("scale", help="changer le nombre d'instances")
    s.add_argument("name")
    s.add_argument("instances", type=int)

    for cmd in ("stop", "start", "restart", "remove", "logs", "status", "stats"):
        sub.add_parser(cmd).add_argument("name")
    sub.add_parser("list")

    a = p.parse_args()
    try:
        if a.cmd == "deploy":
            env = dict(e.split("=", 1) for e in a.env)
            r = deploy(a.name, a.source, env, a.instances)
            print("\n".join(r.logs[-5:]))
            print(f"\nOK  {r.name} ({r.language}) -> {r.url}")
        elif a.cmd == "scale":
            print(f"{a.name} : {scale(a.name, a.instances)} instance(s)")
        elif a.cmd in ("stop", "start", "restart", "remove"):
            globals()[a.cmd](a.name)
            print(f"{a.cmd} {a.name} : OK")
        elif a.cmd == "logs":
            print(logs(a.name))
        elif a.cmd == "status":
            print(status(a.name))
        elif a.cmd == "stats":
            for row in stats(a.name):
                print(row)
        elif a.cmd == "list":
            for app in list_apps():
                print(f"{app['name']:<15} {app['status']:<8} x{app['instances']}  {app['url']}")
    except DeployError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    _cli()
