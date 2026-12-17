import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import StatusBadge from "../components/StatusBadge";
import { parseEnv } from "./NewApp";

const LANG = { python: "Python", node: "Node.js", static: "Site statique",
  maven: "Java (Maven)", gradle: "Java (Gradle)", php: "PHP", dockerfile: "Dockerfile" };
const MAX_INSTANCES = 5;
const DB_ENGINES = { postgres: "PostgreSQL", mysql: "MySQL", sqlserver: "SQL Server" };

const fmtDate = (d) => (d ? new Date(d).toLocaleString("fr-FR") : "—");
const envToText = (env) => Object.entries(env || {}).map(([k, v]) => `${k}=${v}`).join("\n");

export default function AppDetail() {
  const { name } = useParams();
  const navigate = useNavigate();
  const [app, setApp] = useState(null);
  const [deps, setDeps] = useState([]);
  const [stats, setStats] = useState([]);
  const [logs, setLogs] = useState("");
  const [envText, setEnvText] = useState("");
  const [envSaved, setEnvSaved] = useState(false);
  const [branch, setBranch] = useState("");
  const [showSecret, setShowSecret] = useState(false);
  const [showDbPass, setShowDbPass] = useState(false);
  const [dbEngine, setDbEngine] = useState("postgres");
  const [dbSuggest, setDbSuggest] = useState(null);
  const [copied, setCopied] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const prevStatus = useRef(null);

  const loadApp = useCallback(async () => {
    try {
      const a = await api.getApp(name);
      setApp(a);
      if (prevStatus.current === null) {
        setEnvText(envToText(a.env));
        setBranch(a.branch);
      }
      // a la fin d'un deploiement, on recharge l'historique
      if (prevStatus.current !== a.status) setDeps(await api.deployments(name));
      prevStatus.current = a.status;
    } catch (e) {
      if (e.status === 404) navigate("/");
      else setError(e.message);
    }
  }, [name, navigate]);

  const loadLogs = useCallback(() => api.logs(name, 200).then((r) => setLogs(r.logs)).catch(() => {}), [name]);

  // Statut : toutes les 2 s pendant un deploiement, sinon toutes les 8 s
  useEffect(() => {
    loadApp();
    const t = setInterval(loadApp, app?.status === "building" ? 2000 : 8000);
    return () => clearInterval(t);
  }, [loadApp, app?.status]);

  // CPU / memoire toutes les 5 s quand l'application tourne
  useEffect(() => {
    if (app?.status !== "running") return setStats([]);
    const load = () => api.stats(name).then((r) => setStats(r.instances)).catch(() => {});
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [name, app?.status, app?.instances]);

  useEffect(() => { if (app?.status === "running") loadLogs(); }, [app?.status, loadLogs]);

  async function run(label, fn) {
    setError("");
    setBusy(label);
    try {
      await fn();
      await loadApp();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy("");
    }
  }

  const deploy = () => run("deploy", () => api.deploy(name));
  const action = (a) => run(a, () => api.action(name, a));
  const scale = (n) => run("scale", () => api.scale(name, n));
  const saveEnv = () =>
    run("env", async () => {
      await api.updateApp(name, { env: parseEnv(envText) });
      setEnvSaved(true);
    });
  const saveBranch = () => run("branch", () => api.updateApp(name, { branch: branch.trim() }));
  const toggleAuto = () => run("auto", () => api.updateApp(name, { auto_deploy: !app.auto_deploy }));
  const copy = (label, value) =>
    // Le presse-papiers n'existe qu'en HTTPS (ou localhost) : sinon on affiche la valeur a copier
    navigator.clipboard
      ? navigator.clipboard.writeText(value).then(() => {
          setCopied(label);
          setTimeout(() => setCopied(""), 1500);
        })
      : window.prompt("Copier la valeur :", value);
  // Sans base : on devine le moteur utilise par le code (pom.xml, requirements.txt, package.json...)
  const hasDb = !!app?.database;
  useEffect(() => {
    if (hasDb || !app) return;
    api.suggestDatabase(name).then((s) => {
      setDbSuggest(s.engine);
      if (s.engine) setDbEngine(s.engine);
    }).catch(() => {});
  }, [name, hasDb, !!app]); // eslint-disable-line react-hooks/exhaustive-deps

  // Pendant la creation de la base, on rafraichit toutes les 3 s
  useEffect(() => {
    if (app?.database?.status !== "creating") return;
    const t = setInterval(loadApp, 3000);
    return () => clearInterval(t);
  }, [app?.database?.status, loadApp]);

  const addDb = () => run("db", () => api.addDatabase(name, dbEngine));
  const dropDb = () => {
    if (!window.confirm(`Supprimer définitivement la base de « ${name} » ? Toutes ses données seront perdues.`)) return;
    run("db", () => api.deleteDatabase(name));
  };
  const remove = () => {
    if (!window.confirm(`Supprimer « ${name} » ? Les conteneurs et l'image seront supprimés.`)) return;
    run("delete", async () => {
      await api.deleteApp(name);
      navigate("/");
    });
  };

  if (!app) return <div className="center muted">{error || "Chargement…"}</div>;

  const building = app.status === "building";
  const running = app.status === "running";
  const deployed = ["running", "stopped"].includes(app.status);

  return (
    <>
      <p className="small"><Link to="/">← Mes applications</Link></p>

      <div className="page-head">
        <div>
          <div className="row"><h1>{app.name}</h1><StatusBadge status={app.status} /></div>
          {running
            ? <a href={app.url} target="_blank" rel="noreferrer">{app.url} ↗</a>
            : <span className="muted small">{app.url}</span>}
        </div>
        <div className="row">
          <button className="btn primary" onClick={deploy} disabled={building || !!busy}>
            {building ? "Déploiement…" : app.status === "created" ? "Déployer" : "Redéployer"}
          </button>
          {running && <button className="btn" onClick={() => action("restart")} disabled={!!busy}>Redémarrer</button>}
          {running && <button className="btn" onClick={() => action("stop")} disabled={!!busy}>Arrêter</button>}
          {app.status === "stopped" && <button className="btn" onClick={() => action("start")} disabled={!!busy}>Démarrer</button>}
          <button className="btn danger" onClick={remove} disabled={building || !!busy}>Supprimer</button>
        </div>
      </div>

      {error && <div className="error" style={{ marginBottom: 16 }}>{error}</div>}

      <div className="grid-2">
        <div className="card">
          <h2>Informations</h2>
          <dl className="kv">
            <dt>Dépôt</dt><dd><a href={app.repo_url.replace(/\.git$/, "")} target="_blank" rel="noreferrer">{app.repo_url}</a></dd>
            <dt>Branche</dt><dd><code>{app.branch}</code></dd>
            <dt>Langage</dt><dd>{LANG[app.language] ?? "Détecté au déploiement"}</dd>
            <dt>Créée le</dt><dd>{fmtDate(app.created_at)}</dd>
            <dt>Instances</dt>
            <dd>
              <div className="stepper">
                <button onClick={() => scale(app.instances - 1)} disabled={!deployed || app.instances <= 1 || !!busy} aria-label="Retirer une instance">−</button>
                <span>{app.instances}</span>
                <button onClick={() => scale(app.instances + 1)} disabled={!deployed || app.instances >= MAX_INSTANCES || !!busy} aria-label="Ajouter une instance">+</button>
              </div>
              <div className="hint" style={{ marginTop: 6 }}>Max {MAX_INSTANCES}, répartition de charge par Traefik</div>
            </dd>
          </dl>
        </div>

        <div className="card">
          <h2>Ressources</h2>
          {!running && <p className="muted small">Disponible quand l'application est en ligne.</p>}
          {stats.map((s) => (
            <div className="stat" key={s.container}>
              <div className="row" style={{ justifyContent: "space-between" }}>
                <strong>{s.container}</strong>
                <span className="muted">CPU {s.cpu_percent.toFixed(1)} %</span>
              </div>
              <div className="muted" style={{ marginTop: 4 }}>Mémoire {s.memory_mb} / {s.memory_limit_mb} Mo</div>
              <div className="meter"><div style={{ width: `${Math.min(100, (s.memory_mb / s.memory_limit_mb) * 100)}%` }} /></div>
            </div>
          ))}
        </div>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <h2>Variables d'environnement</h2>
        <textarea value={envText} onChange={(e) => { setEnvText(e.target.value); setEnvSaved(false); }} placeholder="CLE=VALEUR" style={{ width: "100%" }} />
        <div className="row" style={{ marginTop: 10 }}>
          <button className="btn" onClick={saveEnv} disabled={!!busy}>Enregistrer</button>
          {envSaved && <span className="small muted">Enregistré. Redéployez pour appliquer les changements.</span>}
        </div>
      </div>

      <div className="card">
        <h2>Base de données{app.database ? ` ${app.database.engine_label}` : ""}</h2>
        {!app.database ? (
          <>
            <p className="small muted">
              La plateforme crée une base dédiée à cette application (utilisateur et mot de passe propres, isolée
              des autres apps) et injecte automatiquement les variables de connexion (<code>DATABASE_URL</code>,
              {" "}<code>DB_*</code>, <code>SPRING_DATASOURCE_*</code>…).
            </p>
            <div className="row">
              <select value={dbEngine} onChange={(e) => setDbEngine(e.target.value)} disabled={!!busy} aria-label="Moteur de base de données">
                {Object.entries(DB_ENGINES).map(([k, v]) => (
                  <option key={k} value={k}>{v}{dbSuggest === k ? " (détecté dans le code)" : ""}</option>
                ))}
              </select>
              <button className="btn primary" onClick={addDb} disabled={building || !!busy}>
                {busy === "db" ? "Création…" : "+ Ajouter la base"}
              </button>
            </div>
            <p className="hint" style={{ marginTop: 8 }}>
              {dbSuggest
                ? <>Votre code utilise <strong>{DB_ENGINES[dbSuggest]}</strong> : ce choix est présélectionné.</>
                : "Aucun pilote de base détecté dans le code : choisissez le moteur utilisé par votre application."}
              {dbEngine === "sqlserver" && " SQL Server démarre en 30 à 60 s la première fois."}
            </p>
          </>
        ) : app.database.status === "creating" ? (
          <p className="muted">Création de la base {app.database.engine_label} en cours… (l'application sera redéployée automatiquement)</p>
        ) : (
          <>
            {app.database.status === "failed" && (
              <div className="error" style={{ marginBottom: 12 }}>Échec de la création : {app.database.error}</div>
            )}
            <dl className="kv">
              <dt>Base</dt><dd><code>{app.database.name}</code></dd>
              <dt>Utilisateur</dt><dd><code>{app.database.user}</code></dd>
              <dt>Hôte (réseau interne)</dt><dd><code>{app.database.host}:{app.database.port}</code></dd>
              <dt>Mot de passe</dt>
              <dd className="row">
                <code>{showDbPass ? app.database.password : "•".repeat(16)}</code>
                <button className="btn small" onClick={() => setShowDbPass(!showDbPass)}>{showDbPass ? "Masquer" : "Afficher"}</button>
              </dd>
              <dt>DATABASE_URL</dt>
              <dd className="row">
                <code>{showDbPass ? app.database.url : app.database.url.replace(app.database.password, "•".repeat(8))}</code>
                <button className="btn small" onClick={() => copy("dburl", app.database.url)}>
                  {copied === "dburl" ? "Copié ✓" : "Copier"}
                </button>
              </dd>
              <dt>JDBC (Java)</dt>
              <dd><code>{app.database.jdbc_url}</code></dd>
            </dl>
            <p className="hint">
              Variables injectées à chaque déploiement : <code>DATABASE_URL</code>, <code>DB_HOST</code>, <code>DB_PORT</code>,
              {" "}<code>DB_DATABASE</code>, <code>DB_USERNAME</code>, <code>DB_PASSWORD</code>, <code>SPRING_DATASOURCE_URL</code>,
              {" "}<code>_USERNAME</code>, <code>_PASSWORD</code>… Une variable du même nom définie plus haut est prioritaire.
            </p>
            <button className="btn danger small" onClick={dropDb} disabled={building || !!busy} style={{ marginTop: 10 }}>
              {app.database.status === "failed" ? "Annuler et choisir un autre moteur" : "Supprimer la base"}
            </button>
          </>
        )}
      </div>

      <div className="card">
        <h2>Déploiement automatique (GitHub)</h2>
        <div className="form">
          <label>Branche déployée
            <div className="row">
              <input value={branch} onChange={(e) => setBranch(e.target.value)} maxLength={100} style={{ flex: 1 }} />
              <button className="btn" onClick={saveBranch} disabled={!!busy || !branch.trim() || branch.trim() === app.branch}>Enregistrer</button>
            </div>
            <span className="hint">Changement pris en compte au prochain déploiement.</span>
          </label>
          <label className="check">
            <input type="checkbox" checked={app.auto_deploy} onChange={toggleAuto} disabled={!!busy} />
            Redéployer à chaque push sur <code>{app.branch}</code>
          </label>
        </div>
        <p className="small muted" style={{ marginTop: 12 }}>
          Dans GitHub : <strong>Settings → Webhooks → Add webhook</strong>, content type <code>application/json</code>,
          événement « Just the push event ».
        </p>
        <dl className="kv">
          <dt>Payload URL</dt>
          <dd className="row">
            <code>{window.location.origin + app.webhook_path}</code>
            <button className="btn small" onClick={() => copy("url", window.location.origin + app.webhook_path)}>
              {copied === "url" ? "Copié ✓" : "Copier"}
            </button>
          </dd>
          <dt>Secret</dt>
          <dd className="row">
            <code>{showSecret ? app.webhook_secret : "•".repeat(16)}</code>
            <button className="btn small" onClick={() => setShowSecret(!showSecret)}>{showSecret ? "Masquer" : "Afficher"}</button>
            <button className="btn small" onClick={() => copy("secret", app.webhook_secret)}>
              {copied === "secret" ? "Copié ✓" : "Copier"}
            </button>
          </dd>
        </dl>
        <p className="hint">GitHub doit pouvoir joindre la plateforme : fonctionne une fois déployée sur Azure (pas avec localhost).</p>
      </div>

      <div className="card">
        <h2>Historique des déploiements</h2>
        {deps.length === 0 && <p className="muted small">Aucun déploiement pour l'instant.</p>}
        {deps.map((d, i) => (
          <details className="deploy-item" key={d.id} open={i === 0 && d.status !== "success"}>
            <summary>
              <StatusBadge status={d.status} />
              <span>#{d.id}</span>
              <span className="tag">{d.trigger === "webhook" ? "push GitHub" : "manuel"}</span>
              {d.commit && <code className="small">{d.commit}</code>}
              <span className="muted small">{fmtDate(d.started_at)}</span>
            </summary>
            <pre className="logs">{d.logs || "En cours…"}</pre>
          </details>
        ))}
      </div>

      <div className="card">
        <div className="row" style={{ justifyContent: "space-between", marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>Logs de l'application</h2>
          <button className="btn small" onClick={loadLogs} disabled={!deployed}>Actualiser</button>
        </div>
        <pre className="logs">{logs || "Aucun log."}</pre>
      </div>
    </>
  );
}
