const LABELS = {
  running: "En ligne",
  building: "Déploiement…",
  stopped: "Arrêtée",
  failed: "Échec",
  created: "Jamais déployée",
  success: "Réussi",
};

export default function StatusBadge({ status }) {
  return (
    <span className={`badge badge-${status}`}>
      <span className="dot" />
      {LABELS[status] ?? status}
    </span>
  );
}
