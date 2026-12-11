import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api";
import StatusBadge from "../components/StatusBadge";

const LANG = { python: "Python", node: "Node.js", static: "Statique",
  maven: "Java", gradle: "Java", php: "PHP", dockerfile: "Dockerfile" };

export default function Dashboard() {
  const navigate = useNavigate();
  const [apps, setApps] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    const load = () =>
      api.listApps().then((a) => alive && setApps(a)).catch((e) => alive && setError(e.message));
    load();
    const timer = setInterval(load, 5000); // rafraichit les statuts toutes les 5 s
    return () => { alive = false; clearInterval(timer); };
  }, []);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Mes applications</h1>
          <p className="muted small">{apps ? `${apps.length} application(s)` : "Chargement…"}</p>
        </div>
        <Link to="/apps/new" className="btn primary">+ Nouvelle application</Link>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="card" style={{ padding: apps?.length ? "16px 8px 4px" : 20 }}>
        {apps && apps.length === 0 ? (
          <div className="empty">
            <h2>Déployez votre première application</h2>
            <p className="muted">Donnez un lien GitHub, la plateforme s'occupe du reste.</p>
            <Link to="/apps/new" className="btn primary">Nouvelle application</Link>
          </div>
        ) : (
          <table>
            <thead>
              <tr><th>Nom</th><th>Langage</th><th>Statut</th><th>Instances</th><th>Adresse</th></tr>
            </thead>
            <tbody>
              {apps?.map((a) => (
                <tr key={a.id} className="clickable" onClick={() => navigate(`/apps/${a.name}`)}>
                  <td><strong>{a.name}</strong></td>
                  <td className="muted">{LANG[a.language] ?? "—"}</td>
                  <td><StatusBadge status={a.status} /></td>
                  <td>{a.instances}</td>
                  <td>
                    {a.status === "running" ? (
                      <a href={a.url} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()}>
                        {a.url.replace("http://", "")} ↗
                      </a>
                    ) : <span className="muted">—</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
