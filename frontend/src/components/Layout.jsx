import { Link } from "react-router-dom";
import { useAuth } from "../auth";

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          <span className="logo">▲</span> Mini-PaaS
        </Link>
        <div className="topbar-right">
          <span className="muted small">{user?.email}</span>
          <button className="btn ghost" onClick={logout}>Déconnexion</button>
        </div>
      </header>
      <main className="container">{children}</main>
    </>
  );
}
