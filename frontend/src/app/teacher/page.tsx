"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { BookOpen, CalendarDays, ClipboardCheck, Users } from "lucide-react";
import PortalShell from "../components/portal-shell";
import type { PortalSummary } from "../portal-types";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export default function TeacherDashboard() {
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
    { label: "Matières au programme", value: summary?.matieres_programmees, icon: BookOpen },
    { label: "Matières cataloguées", value: summary?.matieres, icon: ClipboardCheck },
    { label: "Candidats enregistrés", value: summary?.candidats, icon: Users },
    { label: "Formations", value: summary?.formations, icon: CalendarDays },
  ];

  return (
    <PortalShell role="teacher">
      <div className="portal-content">
        <div className="page-heading">
          <div>
            <span className="eyebrow-inline">Espace enseignant</span>
            <h1>Vue d&apos;ensemble</h1>
            <p>Accédez au catalogue pédagogique, aux inscriptions, aux emplois du temps et aux notes.</p>
          </div>
          <Link className="primary-button" href="/teacher/courses">
            <BookOpen size={16} /><span>Voir les matières</span>
          </Link>
        </div>

        {loading && <p role="status">Chargement du tableau de bord…</p>}
        {error && <p className="error" role="alert">{error}</p>}

        <div className="stats-grid">
          {stats.map(({ label, value, icon: Icon }) => (
            <div className="stat-card" key={label}>
              <div><small>{label}</small><strong>{value?.toLocaleString("fr-FR") ?? "—"}</strong></div>
              <div className="stat-icon"><Icon size={20} /></div>
            </div>
          ))}
        </div>

        <div className="dashboard-grid">
          <div className="panel">
            <div className="panel-heading"><h3>Programme pédagogique</h3><Link href="/teacher/courses">Consulter</Link></div>
            <p>{summary?.matieres_programmees ?? "—"} associations matière-programme sont enregistrées.</p>
            <p className="form-success">Les enseignants peuvent être affectés aux créneaux de l’emploi du temps.</p>
          </div>
          <div className="panel">
            <div className="panel-heading"><h3>Emploi du temps</h3><Link href="/teacher/schedule">Ouvrir</Link></div>
            <p className="empty-row">Consultez et gérez les créneaux depuis la page Emploi du temps.</p>
          </div>
        </div>

        <div className="panel table-panel">
          <div className="panel-heading"><h3>Notes et évaluations</h3><Link href="/teacher/grades">Ouvrir la page</Link></div>
          <p className="empty-row">Consultez et gérez les notes depuis la page Notes et évaluations.</p>
        </div>
      </div>
    </PortalShell>
  );
}
