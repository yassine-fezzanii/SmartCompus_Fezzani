"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { ClipboardCheck, Search } from "lucide-react";
import PortalShell from "./portal-shell";
import CatalogueManager from "./catalogue-manager";
import OperationsManager, { type PageResource } from "./operations-manager";
import type { CatalogueCourse, CatalogueFormation, PortalAdmission, PortalUser } from "../portal-types";

type PortalRole = "admin" | "teacher";
type Field = { label: string; type?: string; value?: string };
type DataSource = "users" | "admissions" | "courses";
type SectionConfig = {
  title: string;
  description: string;
  columns?: string[];
  rows?: string[][];
  settings?: Field[];
  dataSource?: DataSource;
  roleFilter?: string;
  emptyMessage?: string;
};

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

const pages: Record<PortalRole, Record<string, SectionConfig>> = {
  admin: {
    users: {
      title: "Utilisateurs et responsables",
      description: "Comptes actuellement enregistrés dans la base de données.",
      columns: ["Nom", "Adresse électronique", "Rôle", "Statut"],
      dataSource: "users",
      emptyMessage: "Aucun utilisateur n'est enregistré.",
    },
    formations: {
      title: "Formations et tarifs",
      description: "Gérez les formations, spécialités, programmes, matières, conditions d’admission et tarifs.",
      columns: ["Code", "Formation", "Niveau", "Spécialité", "Programmes et matières", "Tarifs", "Statut"],
    },
    departments: {
      title: "Départements",
      description: "Gérez les départements de l’établissement.",
      columns: ["Département", "Responsable", "Nombre d'étudiants", "Statut"],
      emptyMessage: "Aucun département n'est enregistré.",
    },
    admissions: {
      title: "Préinscriptions",
      description: "Demandes de préinscription enregistrées dans la base de données.",
      columns: ["Candidat", "Formation", "Spécialité", "Date", "Statut"],
      dataSource: "admissions",
      emptyMessage: "Aucune préinscription n'est enregistrée.",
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
      title: "Matières des programmes",
      description: "Gérez les programmes pédagogiques, les matières et leurs associations.",
      columns: ["Matière", "Code", "Formation", "Spécialité", "Année", "Semestre"],
      dataSource: "courses",
      emptyMessage: "Aucune matière n'est liée aux programmes pédagogiques.",
    },
    students: {
      title: "Candidats et étudiants",
      description: "Gérez les comptes candidats et les inscriptions étudiantes.",
      columns: ["Candidat", "Adresse électronique", "Rôle", "Statut"],
    },
    schedule: {
      title: "Emploi du temps",
      description: "Planifiez les séances associées aux matières des programmes.",
      columns: ["Jour", "Horaire", "Matière", "Classe", "Salle"],
      emptyMessage: "Aucun créneau n'est enregistré.",
    },
    grades: {
      title: "Notes et évaluations",
      description: "Gérez les résultats des étudiants inscrits, sur 20.",
      columns: ["Évaluation", "Matière", "Classe", "Date limite", "Statut"],
      emptyMessage: "Aucune note n'est enregistrée.",
    },
    settings: {
      title: "Paramètres enseignant",
      description: "Mettez à jour vos préférences locales de démonstration.",
      settings: [
        { label: "Nom affiché" },
        { label: "Adresse électronique", type: "email" },
        { label: "Département" },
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
  const [catalogue, setCatalogue] = useState<CatalogueFormation[]>([]);
  const [catalogueLoading, setCatalogueLoading] = useState(false);
  const [catalogueError, setCatalogueError] = useState("");
  const [dataLoading, setDataLoading] = useState(false);
  const [dataError, setDataError] = useState("");
  const [query, setQuery] = useState("");
  const [settingsValues, setSettingsValues] = useState<Record<string, string>>(
    Object.fromEntries((config?.settings ?? []).map((field) => [field.label, field.value ?? ""])),
  );
  const [saved, setSaved] = useState(false);
  const isCataloguePage = role === "admin" && section === "formations";
  const managementPages: Record<PortalRole, Record<string, PageResource>> = {
    admin: { users: "users", admissions: "admissions", departments: "departments" },
    teacher: { students: "people", schedule: "schedule", grades: "grades" },
  };
  const managementPage = managementPages[role][section];
  const isTeacherCoursesPage = role === "teacher" && section === "courses";
  const dataSource = config?.dataSource;
  const roleFilter = config?.roleFilter;

  useEffect(() => {
    if (!isCataloguePage) return;

    let active = true;
    async function loadCatalogue() {
      setCatalogueLoading(true);
      setCatalogueError("");
      try {
        const response = await fetch(`${apiUrl}/catalog/formations`, { cache: "no-store" });
        if (!response.ok) throw new Error("Catalogue indisponible");
        const data: CatalogueFormation[] = await response.json();
        if (active) setCatalogue(data);
      } catch {
        if (active) setCatalogueError("Impossible de charger le catalogue. Vérifiez que le backend est démarré.");
      } finally {
        if (active) setCatalogueLoading(false);
      }
    }

    void loadCatalogue();
    return () => {
      active = false;
    };
  }, [isCataloguePage]);

  useEffect(() => {
    let active = true;
    setRows([]);
    setDataError("");

    if (managementPage || !dataSource) {
      setDataLoading(false);
      return () => {
        active = false;
      };
    }

    async function loadRows() {
      setDataLoading(true);
      try {
        const path = dataSource === "users"
          ? "/portal/users"
          : dataSource === "admissions"
            ? "/portal/admissions"
            : "/catalog/courses";
        const response = await fetch(`${apiUrl}${path}`, { cache: "no-store" });
        if (!response.ok) throw new Error("Données indisponibles");

        let nextRows: string[][];
        if (dataSource === "users") {
          const users: PortalUser[] = await response.json();
          nextRows = users
            .filter((user) => !roleFilter || user.role === roleFilter)
            .map((user) => [
              `${user.prenom} ${user.nom}`,
              user.email,
              user.role === "ADMIN"
                ? "Administrateur"
                : user.role === "RESPONSABLE"
                  ? "Responsable"
                  : user.role === "ENSEIGNANT"
                    ? "Enseignant"
                    : "Candidat",
              user.est_actif ? "Actif" : "Inactif",
            ]);
        } else if (dataSource === "admissions") {
          const admissions: PortalAdmission[] = await response.json();
          nextRows = admissions.map((admission) => [
            `${admission.candidat_prenom} ${admission.candidat_nom}`,
            admission.formation_titre,
            admission.specialite_nom ?? "—",
            admission.date_soumission
              ? new Intl.DateTimeFormat("fr-FR").format(new Date(admission.date_soumission))
              : "Non renseignée",
            admission.statut.replaceAll("_", " "),
          ]);
        } else {
          const courses: CatalogueCourse[] = await response.json();
          nextRows = courses.map((course) => [
            course.matiere_nom,
            course.matiere_code,
            course.formation_titre,
            course.specialite_nom,
            `${course.niveau_annee}e année`,
            course.semestre,
          ]);
        }

        if (active) setRows(nextRows);
      } catch {
        if (active) setDataError("Impossible de charger les données. Vérifiez que le backend est démarré.");
      } finally {
        if (active) setDataLoading(false);
      }
    }

    void loadRows();
    return () => {
      active = false;
    };
  }, [dataSource, managementPage, roleFilter, section]);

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

  const catalogueRows = catalogue.flatMap((formation) => {
    const specialites = formation.specialites.length
      ? formation.specialites
      : [{ id: "", nom: "—", est_active: formation.est_active, programmes_etudes: [] }];
    return specialites.map((specialite) => {
      const specialiteTarifs = formation.tarifs.filter((item) => item.specialite_id === specialite.id);
      const tarifs = (specialiteTarifs.length
        ? specialiteTarifs
        : formation.tarifs.filter((item) => item.specialite_id === null))
        .sort((left, right) => right.annee_universitaire.localeCompare(left.annee_universitaire));
      const programmes = specialite.programmes_etudes.map((programme) => {
        const matieres = programme.programme_matieres.map(({ matiere }) => matiere.nom).join(", ");
        return `${programme.niveau_annee}e année · ${programme.semestre}${matieres ? ` : ${matieres}` : ""}`;
      }).join(" | ");
      const tarifLabel = tarifs.length
        ? tarifs.map((tarif) => {
          const montant = new Intl.NumberFormat("fr-FR").format(Number(tarif.montant_scolarite));
          const inscription = new Intl.NumberFormat("fr-FR").format(Number(tarif.frais_inscription));
          return `${tarif.categorie_etudiant} (${tarif.annee_universitaire}) : ${montant} ${tarif.devise} + ${inscription} ${tarif.devise} inscription`;
        }).join(" · ")
        : "Non renseigné";
      return [
        formation.code,
        formation.titre,
        formation.niveau,
        specialite.nom,
        programmes || "—",
        tarifLabel,
        formation.est_active && specialite.est_active ? "Active" : "Inactive",
      ];
    });
  });
  const tableRows = isCataloguePage ? catalogueRows : rows;
  const filteredRows = tableRows.filter((row) =>
    row.some((value) => value.toLocaleLowerCase("fr").includes(query.toLocaleLowerCase("fr"))),
  );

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
        </div>

        <div className="demo-notice">
          {isCataloguePage || dataSource
            ? "Données chargées depuis la base de données."
            : config.settings
              ? "Ces préférences sont enregistrées uniquement pour cette session."
              : "Aucune donnée fictive n'est affichée."}
        </div>
        {catalogueLoading && <p role="status">Chargement du catalogue…</p>}
        {catalogueError && <p className="error" role="alert">{catalogueError}</p>}
        {dataLoading && <p role="status">Chargement des données…</p>}
        {dataError && <p className="error" role="alert">{dataError}</p>}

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
            {isCataloguePage && <CatalogueManager />}
            {managementPage && <OperationsManager page={managementPage} />}
            {isTeacherCoursesPage && (
              <CatalogueManager
                initialResource="programmes"
                allowedResources={["programmes", "matieres"]}
              />
            )}
            {!managementPage && (
              <>
                <div className="stats-grid section-stats">
                  <div className="stat-card"><div><small>Éléments</small><strong>{tableRows.length}</strong></div><div className="stat-icon"><Search size={19} /></div></div>
                  <div className="stat-card"><div><small>Résultats affichés</small><strong>{filteredRows.length}</strong></div><div className="stat-icon blue"><ClipboardCheck size={19} /></div></div>
                </div>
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
                        {!dataLoading && !catalogueLoading && filteredRows.map((row, rowIndex) => (
                          <tr key={`${row[0]}-${rowIndex}`}>
                            {row.map((cell, cellIndex) => (
                              <td key={`${cellIndex}-${cell}`}>
                                {cell}
                              </td>
                            ))}
                          </tr>
                        ))}
                        {!dataLoading && !catalogueLoading && filteredRows.length === 0 && (
                          <tr>
                            <td className="empty-row" colSpan={config.columns?.length ?? 1}>
                              {dataError || catalogueError
                                ? "Les données n'ont pas pu être chargées."
                                : config.emptyMessage ?? "Aucun résultat trouvé."}
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            )}
          </>
        )}
      </div>
    </PortalShell>
  );
}
