"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { BookOpen, ClipboardCheck, UserPlus, Users } from "lucide-react";
import PortalShell from "../components/portal-shell";
import type { PortalSummary } from "../portal-types";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

const admissionStatuses: Record<string, string> = {
  BROUILLON: "Brouillon",
  SOUMISE: "Soumise",
  EN_ETUDE: "En étude",
  ENTRETIEN_PLANIFIE: "Entretien planifié",
  ACCEPTEE: "Acceptée",
  REFUSEE: "Refusée",
  LISTE_ATTENTE: "Liste d'attente",
};

function formatDate(value: string | null): string {
  return value ? new Intl.DateTimeFormat("fr-FR").format(new Date(value)) : "Non renseignée";
}

export default function AdminDashboard() {
  const [summary, setSummary] = useState<PortalSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadSummary() {
      try {
        const response = await fetch(`${apiUrl}/portal/summary`, { cache: "no-store" });
        if (!response.ok) throw new Error("Résumé indisponible");
        const data: PortalSummary = await response.json();
        if (active) setSummary(data);
      } catch {
        if (active) setError("Impossible de charger le tableau de bord. Vérifiez que le backend est démarré.");
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadSummary();
    return () => {
      active = false;
    };
  }, []);

  const stats = [
    { label: "Candidats", value: summary?.candidats, icon: Users, tone: "" },
    { label: "Enseignants", value: summary?.enseignants, icon: UserPlus, tone: "blue" },
    { label: "Formations", value: summary?.formations, icon: BookOpen, tone: "orange" },
    { label: "Préinscriptions", value: summary?.preinscriptions, icon: ClipboardCheck, tone: "violet" },
  ];

  return (
    <PortalShell role="admin">
      <div className="portal-content">
        <div className="page-heading">
          <div>
            <span className="eyebrow-inline">Tableau de bord</span>
            <h1>Vue d&apos;ensemble</h1>
            <p>Indicateurs calculés à partir des données enregistrées dans la base.</p>
          </div>
          <Link className="primary-button" href="/admin/users">
            <UserPlus size={16} /><span>Voir les utilisateurs</span>
          </Link>
        </div>

        {loading && <p role="status">Chargement du tableau de bord…</p>}
        {error && <p className="error" role="alert">{error}</p>}

        <div className="stats-grid">
          {stats.map(({ label, value, icon: Icon, tone }) => (
            <div className="stat-card" key={label}>
              <div><small>{label}</small><strong>{value?.toLocaleString("fr-FR") ?? "—"}</strong></div>
              <div className={`stat-icon ${tone}`}><Icon size={20} /></div>
            </div>
          ))}
        </div>

        <div className="dashboard-grid">
          <div className="panel">
            <div className="panel-heading"><h3>Catalogue académique</h3><Link href="/admin/formations">Voir les formations</Link></div>
            <div className="activity-list">
              <div className="activity-row"><div className="avatar"><BookOpen size={15} /></div><div><strong>{summary?.matieres.toLocaleString("fr-FR") ?? "—"} matières</strong><small>Enregistrées dans le catalogue</small></div></div>
              <div className="activity-row"><div className="avatar"><ClipboardCheck size={15} /></div><div><strong>{summary?.matieres_programmees.toLocaleString("fr-FR") ?? "—"} liens pédagogiques</strong><small>Matières associées aux programmes</small></div></div>
            </div>
          </div>
          <div className="panel">
            <div className="panel-heading"><h3>Préinscriptions récentes</h3><Link href="/admin/admissions">Voir toutes</Link></div>
            {summary?.recent_preinscriptions.length ? (
              <div className="activity-list">
                {summary.recent_preinscriptions.map((admission) => (
                  <div className="activity-row" key={admission.id}>
                    <div className="avatar">{admission.candidat_prenom.slice(0, 1)}{admission.candidat_nom.slice(0, 1)}</div>
                    <div>
                      <strong>{admission.candidat_prenom} {admission.candidat_nom}</strong>
                      <small>{admission.formation_titre} · {formatDate(admission.date_soumission)}</small>
                    </div>
                    <span className="status wait">{admissionStatuses[admission.statut] ?? admission.statut}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="empty-row">{loading ? "Chargement…" : "Aucune préinscription enregistrée."}</p>
            )}
          </div>
        </div>
      </div>
    </PortalShell>
  );
}
