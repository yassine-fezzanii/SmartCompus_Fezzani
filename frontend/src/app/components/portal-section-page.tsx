"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { ClipboardCheck, Plus, Search } from "lucide-react";
import PortalShell from "./portal-shell";

type PortalRole = "admin" | "teacher";
type Field = { label: string; type?: string; value?: string };
type SectionConfig = {
  title: string;
  description: string;
  columns?: string[];
  rows?: string[][];
  addLabel?: string;
  fields?: Field[];
  settings?: Field[];
};

const pages: Record<PortalRole, Record<string, SectionConfig>> = {
  admin: {
    users: {
      title: "Utilisateurs et responsables",
      description: "Gérez les comptes de démonstration du personnel et des étudiants.",
      columns: ["Nom", "Adresse électronique", "Rôle", "Statut"],
      rows: [
        ["Yassine Admin", "admin@smartcampus.test", "Administrateur", "Actif"],
        ["Hichem Ben Salem", "responsable.info@smartcampus.test", "Responsable", "Actif"],
        ["Sara Mansour", "responsable.admissions@smartcampus.test", "Responsable", "Actif"],
        ["Amine Ben Salah", "amine.etudiant@smartcampus.test", "Étudiant", "Actif"],
      ],
      addLabel: "Ajouter un compte",
      fields: [
        { label: "Nom complet" },
        { label: "Adresse électronique", type: "email" },
        { label: "Rôle" },
      ],
    },
    formations: {
      title: "Formations et tarifs",
      description: "Consultez les formations, spécialités, programmes et tarifs fictifs.",
      columns: ["Code", "Formation", "Niveau", "Spécialité", "Tarif annuel", "Statut"],
      rows: [
        ["LIC-INFO", "Licence en Informatique", "Licence", "Systèmes d'information", "1 800 TND", "Active"],
        ["LIC-INFO", "Licence en Informatique", "Licence", "Réseaux et cybersécurité", "1 800 TND", "Active"],
        ["LIC-DEV", "Licence en Génie logiciel", "Licence", "Développement logiciel", "1 900 TND", "Active"],
        ["MAS-IA", "Master en Intelligence Artificielle", "Master", "Science des données et IA", "2 600 TND", "Active"],
      ],
      addLabel: "Ajouter une formation",
      fields: [
        { label: "Code" },
        { label: "Nom de la formation" },
        { label: "Niveau" },
        { label: "Spécialité" },
        { label: "Tarif annuel (TND)" },
      ],
    },
    departments: {
      title: "Départements",
      description: "Répertoire de démonstration des départements et de leurs responsables.",
      columns: ["Département", "Responsable", "Nombre d'étudiants", "Statut"],
      rows: [
        ["Informatique", "Hichem Ben Salem", "520", "Actif"],
        ["Génie logiciel", "Sara Mansour", "410", "Actif"],
        ["Sciences des données", "Nadia Trabelsi", "180", "Actif"],
      ],
      addLabel: "Ajouter un département",
      fields: [
        { label: "Nom du département" },
        { label: "Responsable" },
        { label: "Nombre d'étudiants", type: "number" },
      ],
    },
    admissions: {
      title: "Préinscriptions",
      description: "Suivez les dossiers candidats et mettez à jour leur statut.",
      columns: ["Candidat", "Formation", "Spécialité", "Date", "Statut"],
      rows: [
        ["Amine Ben Salah", "Licence en Informatique", "Systèmes d'information", "20/11/2026", "En attente"],
        ["Salma Trabelsi", "Master en Intelligence Artificielle", "Science des données et IA", "19/11/2026", "Validé"],
        ["Nour Mansour", "Licence en Génie logiciel", "Développement logiciel", "18/11/2026", "En attente"],
      ],
      addLabel: "Ajouter un dossier",
      fields: [
        { label: "Nom du candidat" },
        { label: "Formation" },
        { label: "Spécialité" },
        { label: "Date" },
      ],
    },
    settings: {
      title: "Paramètres administrateur",
      description: "Préférences locales pour cette démonstration.",
      settings: [
        { label: "Nom de l'établissement", value: "SmartCampus" },
        { label: "Adresse électronique de contact", value: "contact@smartcampus.test", type: "email" },
        { label: "Année universitaire", value: "2026-2027" },
        { label: "Devise", value: "TND" },
      ],
    },
  },
  teacher: {
    courses: {
      title: "Mes cours et matières",
      description: "Consultez les cours qui vous sont attribués cette année.",
      columns: ["Matière", "Code", "Classe", "Étudiants", "Semestre"],
      rows: [
        ["Développement Web", "MAT-WEB", "L3 Informatique", "32", "Semestre 1"],
        ["Bases de données", "MAT-DB", "L2 Génie logiciel", "28", "Semestre 1"],
        ["Intelligence artificielle", "MAT-ML", "M1 IA & Data", "24", "Semestre 1"],
        ["Programmation Python", "MAT-PYTHON", "L1 Informatique", "36", "Semestre 2"],
      ],
    },
    students: {
      title: "Étudiants",
      description: "Liste de démonstration des étudiants de vos groupes.",
      columns: ["Étudiant", "Adresse électronique", "Classe", "Présence", "Moyenne"],
      rows: [
        ["Amine Ben Salah", "amine.etudiant@smartcampus.test", "L3 Informatique", "94 %", "15,2"],
        ["Salma Trabelsi", "salma.etudiant@smartcampus.test", "M1 IA & Data", "91 %", "16,4"],
        ["Nour Mansour", "nour.etudiant@smartcampus.test", "L2 Génie logiciel", "87 %", "13,8"],
        ["Youssef Gharbi", "youssef.etudiant@smartcampus.test", "L3 Informatique", "96 %", "14,6"],
      ],
    },
    schedule: {
      title: "Emploi du temps",
      description: "Planning hebdomadaire fictif — semaine du 16 au 20 novembre 2026.",
      columns: ["Jour", "Horaire", "Matière", "Classe", "Salle"],
      rows: [
        ["Lundi", "08:30–10:00", "Développement Web", "L3 Informatique", "B12"],
        ["Mardi", "10:30–12:00", "Bases de données", "L2 Génie logiciel", "A04"],
        ["Mercredi", "13:30–15:00", "Intelligence artificielle", "M1 IA & Data", "Lab 2"],
        ["Jeudi", "08:30–10:00", "Programmation Python", "L1 Informatique", "B08"],
        ["Vendredi", "10:30–12:00", "Développement Web", "L3 Informatique", "B12"],
      ],
    },
    grades: {
      title: "Notes et évaluations",
      description: "Gérez les évaluations de vos classes (données de démonstration).",
      columns: ["Évaluation", "Matière", "Classe", "Date limite", "Statut"],
      rows: [
        ["Projet React / FastAPI", "Développement Web", "L3 Informatique", "22/11/2026", "À corriger"],
        ["Contrôle SQL", "Bases de données", "L2 Génie logiciel", "18/11/2026", "Publié"],
        ["Mini-projet IA", "Intelligence artificielle", "M1 IA & Data", "15/11/2026", "Publié"],
      ],
      addLabel: "Ajouter une évaluation",
      fields: [
        { label: "Nom de l'évaluation" },
        { label: "Matière" },
        { label: "Classe" },
        { label: "Date limite" },
      ],
    },
    settings: {
      title: "Paramètres enseignant",
      description: "Mettez à jour vos préférences locales de démonstration.",
      settings: [
        { label: "Nom affiché", value: "Dr. H. Ben Ali" },
        { label: "Adresse électronique", value: "hichem.benali@smartcampus.test", type: "email" },
        { label: "Département", value: "Informatique" },
        { label: "Langue", value: "Français" },
      ],
    },
  },
};

export default function PortalSectionPage({
  role,
  section,
}: Readonly<{ role: PortalRole; section: string }>) {
  const config = pages[role][section];
  const [rows, setRows] = useState<string[][]>(config?.rows ?? []);
  const [query, setQuery] = useState("");
  const [isAdding, setIsAdding] = useState(false);
  const [formValues, setFormValues] = useState<string[]>([]);
  const [settingsValues, setSettingsValues] = useState<Record<string, string>>(
    Object.fromEntries((config?.settings ?? []).map((field) => [field.label, field.value ?? ""])),
  );
  const [saved, setSaved] = useState(false);

  if (!config) {
    return (
      <PortalShell role={role}>
        <div className="portal-content">
          <div className="panel">
            <h1>Page introuvable</h1>
            <Link className="panel-link" href={role === "admin" ? "/admin" : "/teacher"}>
              Retour au tableau de bord
            </Link>
          </div>
        </div>
      </PortalShell>
    );
  }

  const filteredRows = rows.filter((row) =>
    row.some((value) => value.toLocaleLowerCase("fr").includes(query.toLocaleLowerCase("fr"))),
  );

  function addRecord(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!config.columns || !config.fields) return;
    const newRow = config.columns.map((column, index) => {
      if (column === "Statut") return section === "users" ? "Actif" : "En attente";
      return formValues[index]?.trim() || "—";
    });
    setRows((current) => [...current, newRow]);
    setFormValues([]);
    setIsAdding(false);
  }

  function updateStatus(rowIndex: number, statusIndex: number, value: string) {
    setRows((current) =>
      current.map((row, index) =>
        index === rowIndex ? row.map((cell, cellIndex) => cellIndex === statusIndex ? value : cell) : row,
      ),
    );
  }

  function saveSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaved(true);
  }

  return (
    <PortalShell role={role}>
      <div className="portal-content">
        <div className="page-heading">
          <div>
            <span className="eyebrow-inline">{role === "admin" ? "Administration" : "Espace enseignant"}</span>
            <h1>{config.title}</h1>
            <p>{config.description}</p>
          </div>
          {config.addLabel && (
            <button className="primary-button" type="button" onClick={() => setIsAdding((open) => !open)}>
              <Plus size={16} /><span>{isAdding ? "Fermer" : config.addLabel}</span>
            </button>
          )}
        </div>

        <div className="demo-notice">Données de démonstration — les modifications ne sont pas enregistrées dans la base.</div>

        {config.settings ? (
          <form className="panel settings-form" onSubmit={saveSettings}>
            {config.settings.map((field) => (
              <div className="field" key={field.label}>
                <label htmlFor={`setting-${field.label}`}>{field.label}</label>
                <input
                  id={`setting-${field.label}`}
                  type={field.type ?? "text"}
                  value={settingsValues[field.label] ?? ""}
                  onChange={(event) => {
                    setSaved(false);
                    setSettingsValues((current) => ({ ...current, [field.label]: event.target.value }));
                  }}
                />
              </div>
            ))}
            <button className="primary-button" type="submit">Enregistrer les préférences</button>
            {saved && <p className="form-success" role="status">Préférences enregistrées pour cette session.</p>}
          </form>
        ) : (
          <>
            <div className="stats-grid section-stats">
              <div className="stat-card"><div><small>Éléments</small><strong>{rows.length}</strong></div><div className="stat-icon"><Search size={19} /></div></div>
              <div className="stat-card"><div><small>Résultats affichés</small><strong>{filteredRows.length}</strong></div><div className="stat-icon blue"><ClipboardCheck size={19} /></div></div>
            </div>
            {isAdding && config.fields && (
              <form className="panel add-record-form" onSubmit={addRecord}>
                <div className="panel-heading"><h3>{config.addLabel}</h3></div>
                <div className="form-grid">
                  {config.fields.map((field, index) => (
                    <div className="field" key={field.label}>
                      <label htmlFor={`new-${index}`}>{field.label}</label>
                      <input
                        id={`new-${index}`}
                        type={field.type ?? "text"}
                        required
                        value={formValues[index] ?? ""}
                        onChange={(event) => {
                          const nextValues = [...formValues];
                          nextValues[index] = event.target.value;
                          setFormValues(nextValues);
                        }}
                      />
                    </div>
                  ))}
                </div>
                <button className="primary-button" type="submit">Ajouter à la liste</button>
              </form>
            )}
            <div className="panel table-panel section-table-panel">
              <div className="section-toolbar">
                <div className="panel-heading"><h3>{config.title}</h3></div>
                <label className="table-search">
                  <Search size={15} />
                  <span className="sr-only">Rechercher dans la liste</span>
                  <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Rechercher…" />
                </label>
              </div>
              <div className="table-scroll">
                <table className="data-table">
                  <thead><tr>{config.columns?.map((column) => <th key={column}>{column}</th>)}</tr></thead>
                  <tbody>
                    {filteredRows.map((row, rowIndex) => (
                      <tr key={`${row[0]}-${rowIndex}`}>
                        {row.map((cell, cellIndex) => (
                          <td key={`${cellIndex}-${cell}`}>
                            {config.columns?.[cellIndex] === "Statut" ? (
                              <select
                                aria-label={`Statut de ${row[0]}`}
                                className={`table-select ${cell === "Validé" || cell === "Actif" || cell === "Active" || cell === "Publié" ? "is-approved" : "is-pending"}`}
                                value={cell}
                                onChange={(event) => updateStatus(rows.indexOf(row), cellIndex, event.target.value)}
                              >
                                {["Actif", "Active", "Inactif", "En attente", "Validé", "Refusé", "À corriger", "Publié"].map((status) => (
                                  <option key={status} value={status}>{status}</option>
                                ))}
                              </select>
                            ) : cell}
                          </td>
                        ))}
                      </tr>
                    ))}
                    {filteredRows.length === 0 && (
                      <tr><td className="empty-row" colSpan={config.columns?.length ?? 1}>Aucun résultat trouvé.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </div>
    </PortalShell>
  );
}
