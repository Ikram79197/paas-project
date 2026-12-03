import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="card auth-card">
        <div className="brand"><span className="logo">▲</span> Mini-PaaS</div>
        <h1>Connexion</h1>
        <p className="muted small">Déployez vos applications depuis GitHub.</p>
        <form className="form" onSubmit={submit}>
          {error && <div className="error">{error}</div>}
          <label>Email
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="nom@exemple.com" required autoFocus />
          </label>
          <label>Mot de passe
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </label>
          <button className="btn primary" disabled={busy}>{busy ? "Connexion…" : "Se connecter"}</button>
        </form>
        <p className="small muted">Pas de compte ? <Link to="/register">Créer un compte</Link></p>
      </div>
    </div>
  );
}
