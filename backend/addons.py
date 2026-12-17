"""
Add-on base de donnees : une base dediee par application, au choix PostgreSQL, MySQL ou SQL Server
(comme les add-ons Heroku).

Pour l'application "mon-app", la plateforme cree sur le serveur choisi :
  - un utilisateur  app_mon_app  (mot de passe aleatoire)
  - une base        app_mon_app  dont il est seul proprietaire
Les autres apps ne peuvent pas y entrer. Aucun serveur n'est expose sur Internet :
les apps les joignent par le reseau Docker interne (paas-net).

- PostgreSQL : le serveur de la plateforme (paas-postgres), toujours demarre.
- MySQL (MariaDB) et SQL Server (Express) : un conteneur partage, demarre seulement
  la premiere fois qu'une application choisit ce moteur (economie de RAM).
"""

import hashlib
import hmac
import os
import re
import secrets
import time
from pathlib import Path

import docker
from docker.errors import NotFound
from sqlalchemy import create_engine, text

from config import DATABASE_URL, JWT_SECRET

NETWORK = os.environ.get("PAAS_NETWORK", "paas-net")
PLATFORM_DB = os.environ.get("POSTGRES_DB", "paas")
ENGINES = ("postgres", "mysql", "sqlserver")
LABELS = {"postgres": "PostgreSQL", "mysql": "MySQL", "sqlserver": "SQL Server"}

_client = docker.from_env()
# CREATE/DROP DATABASE ne peuvent pas s'executer dans une transaction
_pg_admin = create_engine(DATABASE_URL, isolation_level="AUTOCOMMIT", pool_pre_ping=True)


class AddonError(Exception):
    pass


def _admin_password(engine: str) -> str:
    """Mot de passe administrateur derive du secret de la plateforme (jamais stocke ni affiche).
    'Aa1' garantit les regles de complexite de SQL Server."""
    return "Aa1" + hmac.new(JWT_SECRET.encode(), f"addon-{engine}".encode(), hashlib.sha256).hexdigest()[:29]


def db_name_for(app_name: str) -> str:
    """Le nom d'app est deja valide (a-z, 0-9, -) : on remplace seulement les tirets."""
    return "app_" + app_name.replace("-", "_")


def new_password() -> str:
    # Lettres + chiffres uniquement : accepte par les 3 moteurs et sans echappement dans une URL
    return "Aa1" + secrets.token_hex(16)


def _check(name: str, password: str) -> None:
    # Les commandes d'administration n'acceptent pas de parametres : on verifie ce qu'on y insere
    if not re.fullmatch(r"app_[a-z0-9_]{1,40}", name) or not password.isalnum():
        raise AddonError("Nom ou mot de passe de base invalide")


# ---------------------------------------------------------------- serveurs geres (MySQL, SQL Server)

SERVERS = {
    "mysql": {
        "container": "paas-mysql", "image": "mariadb:11", "port": 3306, "volume": "paas-mysql-data:/var/lib/mysql",
        "env": lambda pw: {"MARIADB_ROOT_PASSWORD": pw}, "mem": "512m",
    },
    "sqlserver": {
        "container": "paas-sqlserver", "image": "mcr.microsoft.com/mssql/server:2022-latest", "port": 1433,
        "volume": "paas-sqlserver-data:/var/opt/mssql",
        # Edition Express (gratuite) ; licence acceptee par l'administratrice de la plateforme
        "env": lambda pw: {"ACCEPT_EULA": "Y", "MSSQL_PID": "Express", "MSSQL_SA_PASSWORD": pw,
                           "MSSQL_MEMORY_LIMIT_MB": "1536"},
        "mem": None,
    },
}


def _sql(engine: str, statements: str):
    """Execute des commandes SQL d'administration dans le conteneur du serveur."""
    pw = _admin_password(engine)
    c = _client.containers.get(SERVERS[engine]["container"])
    if engine == "mysql":
        cmd = ["mariadb", "-uroot", f"-p{pw}", "-e", statements]
    else:
        cmd = ["/opt/mssql-tools18/bin/sqlcmd", "-S", "localhost", "-U", "sa", "-P", pw, "-C", "-b", "-Q", statements]
    return c.exec_run(cmd)


def _ensure_server(engine: str, timeout: int = 180) -> None:
    """Demarre le serveur partage s'il n'existe pas encore, puis attend qu'il accepte les connexions."""
    spec = SERVERS[engine]
    try:
        c = _client.containers.get(spec["container"])
        if c.status != "running":
            c.start()
    except NotFound:
        try:
            _client.images.get(spec["image"])
        except NotFound:
            _client.images.pull(spec["image"])
        vol, path = spec["volume"].split(":", 1)
        _client.containers.run(
            spec["image"], name=spec["container"], detach=True, network=NETWORK,
            environment=spec["env"](_admin_password(engine)),
            volumes={vol: {"bind": path, "mode": "rw"}},
            labels={"paas.addon": engine},
            restart_policy={"Name": "unless-stopped"},
            **({"mem_limit": spec["mem"]} if spec["mem"] else {}),
        )
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if _sql(engine, "SELECT 1").exit_code == 0:
                return
        except Exception:
            pass
        time.sleep(3)
    raise AddonError(f"Le serveur {LABELS[engine]} ne repond pas (delai depasse)")


# ---------------------------------------------------------------- API publique

def create(engine: str, app_name: str, password: str) -> str:
    """Cree l'utilisateur et la base de l'application. Retourne le nom de la base."""
    if engine not in ENGINES:
        raise AddonError("Moteur inconnu")
    name = db_name_for(app_name)
    _check(name, password)
    if engine == "postgres":
        with _pg_admin.connect() as conn:
            if conn.execute(text("SELECT 1 FROM pg_roles WHERE rolname = :n"), {"n": name}).first():
                conn.execute(text(f'ALTER ROLE "{name}" WITH LOGIN PASSWORD \'{password}\''))
            else:
                conn.execute(text(f'CREATE ROLE "{name}" WITH LOGIN PASSWORD \'{password}\' CONNECTION LIMIT 10'))
            if not conn.execute(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": name}).first():
                conn.execute(text(f'CREATE DATABASE "{name}" OWNER "{name}"'))
            # Isolation : seule l'app entre dans sa base, et personne dans celle de la plateforme
            conn.execute(text(f'REVOKE ALL ON DATABASE "{name}" FROM PUBLIC'))
            for other in (PLATFORM_DB, "postgres"):
                conn.execute(text(f'REVOKE CONNECT ON DATABASE "{other}" FROM PUBLIC'))
        return name

    _ensure_server(engine)
    if engine == "mysql":
        sql = (f"CREATE DATABASE IF NOT EXISTS `{name}`; "
               f"CREATE USER IF NOT EXISTS '{name}'@'%' IDENTIFIED BY '{password}'; "
               f"ALTER USER '{name}'@'%' IDENTIFIED BY '{password}'; "
               f"GRANT ALL PRIVILEGES ON `{name}`.* TO '{name}'@'%'; FLUSH PRIVILEGES;")
    else:
        sql = (f"IF SUSER_ID('{name}') IS NULL CREATE LOGIN [{name}] WITH PASSWORD='{password}', CHECK_POLICY=OFF "
               f"ELSE ALTER LOGIN [{name}] WITH PASSWORD='{password}'; "
               f"IF DB_ID('{name}') IS NULL CREATE DATABASE [{name}]; "
               f"EXEC('USE [{name}]; IF USER_ID(''{name}'') IS NULL CREATE USER [{name}] FOR LOGIN [{name}]; "
               f"ALTER ROLE db_owner ADD MEMBER [{name}];');")
    res = _sql(engine, sql)
    if res.exit_code != 0:
        raise AddonError(f"Creation de la base {LABELS[engine]} impossible : "
                         + res.output.decode(errors="replace")[-300:].replace(password, "***"))
    return name


def drop(engine: str, app_name: str) -> None:
    """Supprime definitivement la base et l'utilisateur de l'application."""
    name = db_name_for(app_name)
    if engine == "postgres":
        with _pg_admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
            conn.execute(text(f'DROP ROLE IF EXISTS "{name}"'))
        return
    try:
        _client.containers.get(SERVERS[engine]["container"])
    except NotFound:
        return  # serveur jamais cree : rien a supprimer
    _ensure_server(engine)
    if engine == "mysql":
        sql = f"DROP DATABASE IF EXISTS `{name}`; DROP USER IF EXISTS '{name}'@'%';"
    else:
        sql = (f"IF DB_ID('{name}') IS NOT NULL BEGIN "
               f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{name}]; END; "
               f"IF SUSER_ID('{name}') IS NOT NULL DROP LOGIN [{name}];")
    _sql(engine, sql)


def host_port(engine: str) -> tuple[str, int]:
    if engine == "postgres":
        return os.environ.get("PAAS_ADDON_DB_HOST", "paas-postgres"), 5432
    return SERVERS[engine]["container"], SERVERS[engine]["port"]


def env_for(engine: str, app_name: str, password: str) -> dict[str, str]:
    """Variables injectees dans les conteneurs : noms standard de chaque langage."""
    name = db_name_for(app_name)
    host, port = host_port(engine)
    common = {
        # Laravel / PHP et noms generiques
        "DB_HOST": host, "DB_PORT": str(port), "DB_DATABASE": name, "DB_NAME": name,
        "DB_USERNAME": name, "DB_USER": name, "DB_PASSWORD": password,
        "SPRING_DATASOURCE_USERNAME": name, "SPRING_DATASOURCE_PASSWORD": password,
    }
    if engine == "postgres":
        return {**common, "DB_CONNECTION": "pgsql",
                "DATABASE_URL": f"postgresql://{name}:{password}@{host}:{port}/{name}",
                "PGHOST": host, "PGPORT": str(port), "PGDATABASE": name, "PGUSER": name, "PGPASSWORD": password,
                "SPRING_DATASOURCE_URL": f"jdbc:postgresql://{host}:{port}/{name}"}
    if engine == "mysql":
        return {**common, "DB_CONNECTION": "mysql",
                "DATABASE_URL": f"mysql://{name}:{password}@{host}:{port}/{name}",
                "MYSQL_HOST": host, "MYSQL_PORT": str(port), "MYSQL_DATABASE": name,
                "MYSQL_USER": name, "MYSQL_PASSWORD": password,
                "SPRING_DATASOURCE_URL": f"jdbc:mysql://{host}:{port}/{name}"}
    return {**common, "DB_CONNECTION": "sqlsrv",
            "DATABASE_URL": f"mssql://{name}:{password}@{host}:{port}/{name}",
            "MSSQL_HOST": host, "MSSQL_PORT": str(port), "MSSQL_DATABASE": name,
            "MSSQL_USER": name, "MSSQL_PASSWORD": password,
            "SPRING_DATASOURCE_URL": (f"jdbc:sqlserver://{host}:{port};databaseName={name};"
                                      "encrypt=true;trustServerCertificate=true")}


# ---------------------------------------------------------------- detection dans le code

# Indices cherches dans les fichiers de dependances et de configuration
_HINTS = {
    "sqlserver": ("mssql-jdbc", "jdbc:sqlserver", "sqlserverdialect", "pyodbc", "pymssql", "mssql-django",
                  "\"mssql\"", "\"tedious\"", "pdo_sqlsrv", "sqlsrv"),
    "mysql": ("mysql-connector", "jdbc:mysql", "jdbc:mariadb", "mariadb-java-client", "mysqldialect",
              "pymysql", "mysqlclient", "\"mysql\"", "\"mysql2\"", "pdo_mysql", "db_connection=mysql"),
    "postgres": ("org.postgresql", "jdbc:postgresql", "postgresqldialect", "psycopg", "asyncpg",
                 "\"pg\"", "\"postgres\"", "pdo_pgsql", "db_connection=pgsql"),
}
_FILES = {"pom.xml", "build.gradle", "build.gradle.kts", "requirements.txt", "pyproject.toml",
          "package.json", "composer.json", "application.properties", "application.yml",
          "application.yaml", ".env.example", "settings.py"}


def detect(path: Path) -> str | None:
    """Devine le moteur utilise par l'application a partir de son code (None si aucun indice)."""
    if not path.is_dir():
        return None
    found = {e: 0 for e in ENGINES}
    for f in path.rglob("*"):
        if f.name not in _FILES or "node_modules" in f.parts or len(f.relative_to(path).parts) > 6:
            continue
        try:
            content = f.read_text(errors="ignore").lower().replace(" ", "")
        except OSError:
            continue
        for engine, hints in _HINTS.items():
            found[engine] += sum(content.count(h) for h in hints)
    best = max(found, key=found.get)
    return best if found[best] else None
