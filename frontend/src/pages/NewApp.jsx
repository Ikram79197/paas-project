import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api";

// "CLE=VALEUR" par ligne  <->  { CLE: "VALEUR" }
export function parseEnv(text) {
  const env = {};
  for (const line of text.split("\n")) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const i = trimmed.indexOf("=");
    if (i > 0) env[trimmed.slice(0, i).trim()] = trimmed.slice(i + 1).trim();
  }
  return env;
}

export default function NewApp() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [repo, setRepo] = useState("");
  const [envText, setEnvText] = useState("");
  const [deployNow, setDeployNow] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const app = await api.createApp({ name, repo_url: repo, env: parseEnv(envText) });
      if (deployNow) await api.deploy(app.name);
      navigate(`/apps/${app.name}`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <>
      <p className="small"><Link to="/">← Mes applications</Link></p>
      <div className="page-head"><h1>Nouvelle application</h1></div>

      <div className="card" style={{ maxWidth: 620 }}>
        <form className="form" onSubmit={submit}>
          {error && <div className="error">{error}</div>}
          <label>Nom de l'application
            <input
              value={name}
              onChange={(e) => setName(e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, ""))}
              placeholder="mon-app" maxLength={32} required autoFocus
            />
            <span className="hint">
              Minuscules, chiffres et tirets. Adresse : <strong>{name || "mon-app"}.localhost</strong>
            </span>
          </label>
          <label>Dépôt GitHub (public)
            <input type="url" value={repo} onChange={(e) => setRepo(e.target.value)}
              placeholder="https://github.com/utilisateur/projet.git" required />
            <span className="hint">Python (requirements.txt), Node.js (package.json), site statique (index.html) ou Dockerfile.</span>
          </label>
          <label>Variables d'environnement <span className="hint">(optionnel)</span>
            <textarea value={envText} onChange={(e) => setEnvText(e.target.value)} placeholder={"APP_NAME=Mon application\nMODE=production"} />
            <span className="hint">Une variable par ligne, au format CLE=VALEUR.</span>
          </label>
          <label className="check">
            <input type="checkbox" checked={deployNow} onChange={(e) => setDeployNow(e.target.checked)} />
            Déployer tout de suite
          </label>
          <div className="row">
            <button className="btn primary" disabled={busy}>{busy ? "Création…" : deployNow ? "Créer et déployer" : "Créer"}</button>
            <Link to="/" className="btn ghost">Annuler</Link>
          </div>
        </form>
      </div>
    </>
  );
}
