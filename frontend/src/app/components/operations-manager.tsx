"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Pencil, Plus, Save, Trash2, X } from "lucide-react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const tokenKey = "smartcampus_access_token";

export type PageResource = "users" | "admissions" | "departments" | "people" | "schedule" | "grades";
type DataResource = Exclude<PageResource, "people"> | "candidates" | "students";
type FieldKind = "text" | "email" | "password" | "number" | "date" | "datetime-local" | "time" | "textarea" | "select" | "checkbox";
type FieldDefinition = {
  name: string;
  label: string;
  kind?: FieldKind;
  required?: boolean;
  createOnly?: boolean;
  options?: { value: string; label: string }[];
};
type ResourceDefinition = {
  label: string;
  endpoint: string;
  columns: string[];
  fields: FieldDefinition[];
  filter?: { name: string; label: string; options: { value: string; label: string }[] };
};
type ApiRecord = { id: string; [key: string]: unknown };
type Option = { id: string; label: string; [key: string]: unknown };
type References = {
  formations: Option[];
  specialites: Option[];
  programmes: Option[];
  matieres: Option[];
  candidates: Option[];
  teachers: Option[];
  students: Option[];
};
type Draft = Record<string, string>;

const admissionStatuses = [
  "BROUILLON",
  "SOUMISE",
  "EN_ETUDE",
  "ENTRETIEN_PLANIFIE",
  "ACCEPTEE",
  "REFUSEE",
  "LISTE_ATTENTE",
];
const weekdays = ["LUNDI", "MARDI", "MERCREDI", "JEUDI", "VENDREDI", "SAMEDI", "DIMANCHE"];

const definitions: Record<DataResource, ResourceDefinition> = {
  users: {
    label: "Utilisateurs",
    endpoint: "users",
    columns: ["Nom", "Adresse électronique", "Téléphone", "Rôle", "Statut"],
    fields: [
      { name: "nom", label: "Nom", required: true },
      { name: "prenom", label: "Prénom", required: true },
      { name: "email", label: "Adresse électronique", kind: "email", required: true },
      { name: "password", label: "Mot de passe", kind: "password", required: true },
      { name: "telephone", label: "Téléphone" },
      { name: "role", label: "Rôle", kind: "select", required: true, options: [
        { value: "CANDIDAT", label: "Candidat" },
        { value: "RESPONSABLE", label: "Responsable" },
        { value: "ADMIN", label: "Administrateur" },
        { value: "ENSEIGNANT", label: "Enseignant" },
      ] },
      { name: "est_actif", label: "Compte actif", kind: "checkbox" },
    ],
  },
  candidates: {
    label: "Candidats",
    endpoint: "users",
    columns: ["Nom", "Adresse électronique", "Téléphone", "Statut"],
    fields: [
      { name: "nom", label: "Nom", required: true },
      { name: "prenom", label: "Prénom", required: true },
      { name: "email", label: "Adresse électronique", kind: "email", required: true },
      { name: "password", label: "Mot de passe", kind: "password", required: true },
      { name: "telephone", label: "Téléphone" },
      { name: "est_actif", label: "Compte actif", kind: "checkbox" },
    ],
    filter: { name: "est_actif", label: "Tous les statuts", options: [
      { value: "true", label: "Actifs" },
      { value: "false", label: "Inactifs" },
    ] },
  },
  admissions: {
    label: "Préinscriptions",
    endpoint: "admissions",
    columns: ["Candidat", "Formation", "Spécialité", "Année", "Date", "Statut"],
    filter: { name: "statut", label: "Tous les statuts", options: admissionStatuses.map((value) => ({ value, label: value.replaceAll("_", " ") })) },
    fields: [
      { name: "candidat_id", label: "Candidat", kind: "select", required: true },
      { name: "formation_id", label: "Formation", kind: "select", required: true },
      { name: "specialite_id", label: "Spécialité (facultatif)", kind: "select" },
      { name: "annee_universitaire", label: "Année universitaire", required: true },
      { name: "date_soumission", label: "Date de soumission", kind: "datetime-local" },
      { name: "statut", label: "Statut", kind: "select", required: true, options: admissionStatuses.map((value) => ({ value, label: value.replaceAll("_", " ") })) },
      { name: "commentaire_responsable", label: "Commentaire du responsable", kind: "textarea" },
    ],
  },
  departments: {
    label: "Départements",
    endpoint: "departements",
    columns: ["Code", "Département", "Description", "Statut"],
    fields: [
      { name: "code", label: "Code", required: true },
      { name: "nom", label: "Nom", required: true },
      { name: "description", label: "Description", kind: "textarea" },
      { name: "est_actif", label: "Actif", kind: "checkbox" },
    ],
    filter: { name: "est_actif", label: "Tous les statuts", options: [
      { value: "true", label: "Actifs" },
      { value: "false", label: "Inactifs" },
    ] },
  },
  students: {
    label: "Étudiants inscrits",
    endpoint: "etudiants",
    columns: ["Matricule", "Étudiant", "Adresse électronique", "Formation", "Année", "Statut"],
    fields: [
      { name: "utilisateur_id", label: "Compte candidat", kind: "select", required: true, createOnly: true },
      { name: "programme_id", label: "Programme pédagogique", kind: "select", required: true },
      { name: "matricule", label: "Matricule", required: true },
      { name: "date_inscription", label: "Date d’inscription", kind: "date", required: true },
      { name: "est_active", label: "Inscription active", kind: "checkbox" },
    ],
    filter: { name: "est_actif", label: "Tous les statuts", options: [
      { value: "true", label: "Actifs" },
      { value: "false", label: "Inactifs" },
    ] },
  },
  schedule: {
    label: "Emplois du temps",
    endpoint: "emplois-du-temps",
    columns: ["Jour", "Horaire", "Matière", "Formation / période", "Salle", "Enseignant"],
    filter: { name: "jour_semaine", label: "Tous les jours", options: weekdays.map((value) => ({ value, label: value })) },
    fields: [
      { name: "programme_id", label: "Programme pédagogique", kind: "select", required: true },
      { name: "matiere_id", label: "Matière du programme", kind: "select", required: true },
      { name: "enseignant_id", label: "Enseignant (facultatif)", kind: "select" },
      { name: "jour_semaine", label: "Jour", kind: "select", required: true, options: weekdays.map((value) => ({ value, label: value })) },
      { name: "heure_debut", label: "Heure de début", kind: "time", required: true },
      { name: "heure_fin", label: "Heure de fin", kind: "time", required: true },
      { name: "salle", label: "Salle", required: true },
    ],
  },
  grades: {
    label: "Notes",
    endpoint: "notes",
    columns: ["Étudiant", "Matricule", "Matière", "Évaluation", "Note / 20", "Date"],
    fields: [
      { name: "inscription_id", label: "Étudiant inscrit", kind: "select", required: true, createOnly: true },
      { name: "matiere_id", label: "Matière du programme", kind: "select", required: true, createOnly: true },
      { name: "evaluation", label: "Évaluation", required: true },
      { name: "note", label: "Note sur 20", kind: "number", required: true },
      { name: "date_evaluation", label: "Date de l’évaluation", kind: "date", required: true },
      { name: "commentaire", label: "Commentaire", kind: "textarea" },
    ],
  },
};

const pageResourceMap: Record<PageResource, DataResource> = {
  users: "users",
  admissions: "admissions",
  departments: "departments",
  people: "candidates",
  schedule: "schedule",
  grades: "grades",
};

function emptyReferences(): References {
  return { formations: [], specialites: [], programmes: [], matieres: [], candidates: [], teachers: [], students: [] };
}

function readError(payload: unknown, fallback: string): string {
  if (typeof payload === "object" && payload !== null && "detail" in payload) {
    const detail = payload.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail.map((item) =>
        typeof item === "object" && item !== null && "msg" in item ? String(item.msg) : String(item),
      ).join(" ");
    }
  }
  return fallback;
}

async function apiRequest<T>(path: string, token: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${apiUrl}${path}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
    cache: "no-store",
  });
  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null);
    throw new Error(readError(payload, `La requête a échoué (${response.status}).`));
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

function text(record: ApiRecord, field: string, fallback = "—"): string {
  const value = record[field];
  return value === null || value === undefined || value === "" ? fallback : String(value);
}

function makeDraft(resource: DataResource): Draft {
  return Object.fromEntries(definitions[resource].fields.map((field) => [
    field.name,
    field.kind === "checkbox" ? "true" : field.name === "statut" ? "BROUILLON" : "",
  ]));
}

function recordDraft(resource: DataResource, record: ApiRecord): Draft {
  return Object.fromEntries(definitions[resource].fields.map((field) => {
    if (field.kind === "checkbox") return [field.name, String(record[field.name] ?? true)];
    if (field.name === "date_soumission" && record[field.name]) {
      return [field.name, String(record[field.name]).slice(0, 16)];
    }
    return [field.name, record[field.name] === null || record[field.name] === undefined ? "" : String(record[field.name])];
  }));
}

function makePayload(resource: DataResource, draft: Draft, editing: boolean): Record<string, unknown> {
  const payload: Record<string, unknown> = {};
  const optional = new Set([
    "telephone",
    "description",
    "specialite_id",
    "date_soumission",
    "commentaire_responsable",
    "enseignant_id",
    "commentaire",
  ]);
  for (const field of definitions[resource].fields) {
    if (editing && field.createOnly) continue;
    const value = draft[field.name] ?? "";
    if (field.name === "password" && editing && !value) continue;
    if (field.kind === "checkbox") payload[field.name] = value === "true";
    else if (field.kind === "number") payload[field.name] = value === "" ? null : Number(value);
    else if (value.trim()) payload[field.name] = value.trim();
    else if (optional.has(field.name)) payload[field.name] = null;
  }
  if (resource === "candidates") payload.role = "CANDIDAT";
  return payload;
}

function displayRecord(resource: DataResource, record: ApiRecord): string[] {
  switch (resource) {
    case "users":
      return [`${text(record, "prenom")} ${text(record, "nom")}`, text(record, "email"), text(record, "telephone"), text(record, "role"), record.est_actif ? "Actif" : "Inactif"];
    case "candidates":
      return [`${text(record, "prenom")} ${text(record, "nom")}`, text(record, "email"), text(record, "telephone"), record.est_actif ? "Actif" : "Inactif"];
    case "admissions":
      return [
        `${text(record, "candidat_prenom")} ${text(record, "candidat_nom")}`,
        text(record, "formation_titre"),
        text(record, "specialite_nom", "Toutes"),
        text(record, "annee_universitaire"),
        record.date_soumission ? new Intl.DateTimeFormat("fr-FR").format(new Date(String(record.date_soumission))) : "Non soumise",
        text(record, "statut").replaceAll("_", " "),
      ];
    case "departments":
      return [text(record, "code"), text(record, "nom"), text(record, "description"), record.est_actif ? "Actif" : "Inactif"];
    case "students":
      return [
        text(record, "matricule"),
        `${text(record, "etudiant_prenom")} ${text(record, "etudiant_nom")}`,
        text(record, "etudiant_email"),
        text(record, "programme_titre"),
        `${text(record, "niveau_annee")}e année · ${text(record, "annee_universitaire")}`,
        record.est_active ? "Actif" : "Inactif",
      ];
    case "schedule":
      return [
        text(record, "jour_semaine"),
        `${text(record, "heure_debut")}–${text(record, "heure_fin")}`,
        `${text(record, "matiere_code")} — ${text(record, "matiere_nom")}`,
        `${text(record, "programme_titre")} · ${text(record, "semestre")}`,
        text(record, "salle"),
        text(record, "enseignant_nom", "Non affecté"),
      ];
    case "grades":
      return [
        `${text(record, "etudiant_prenom")} ${text(record, "etudiant_nom")}`,
        text(record, "matricule"),
        `${text(record, "matiere_code")} — ${text(record, "matiere_nom")}`,
        text(record, "evaluation"),
        `${text(record, "note")} / 20`,
        new Intl.DateTimeFormat("fr-FR").format(new Date(String(record.date_evaluation))),
      ];
  }
}

export default function OperationsManager({ page }: Readonly<{ page: PageResource }>) {
  const [token, setToken] = useState("");
  const [tokenLoaded, setTokenLoaded] = useState(false);
  const [personTab, setPersonTab] = useState<"candidates" | "students">("candidates");
  const resource: DataResource = page === "people" ? personTab : pageResourceMap[page];
  const config = definitions[resource];
  const [records, setRecords] = useState<ApiRecord[]>([]);
  const [references, setReferences] = useState<References>(emptyReferences);
  const [query, setQuery] = useState("");
  const [filterValue, setFilterValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [editorOpen, setEditorOpen] = useState(false);
  const [editingRecord, setEditingRecord] = useState<ApiRecord | null>(null);
  const [draft, setDraft] = useState<Draft>({});
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    setToken(window.sessionStorage.getItem(tokenKey) ?? "");
    setTokenLoaded(true);
  }, []);

  useEffect(() => {
    if (!tokenLoaded || !token) return;
    let active = true;
    const timer = window.setTimeout(async () => {
      setLoading(true);
      setError("");
      try {
        const params = new URLSearchParams({ limit: "200" });
        if (query.trim()) params.set("q", query.trim());
        if (resource === "candidates") params.set("role", "CANDIDAT");
        if (filterValue && config.filter) params.set(config.filter.name, filterValue);
        if (resource === "users" && filterValue) params.set("role", filterValue);
        const dataPath = resource === "candidates" ? "users" : config.endpoint;
        const [items, formations, programmes, matieres, candidates, teachers, students] = await Promise.all([
          apiRequest<ApiRecord[]>(`/responsable/gestion/${dataPath}?${params.toString()}`, token),
          apiRequest<ApiRecord[]>("/catalog/formations", token),
          apiRequest<ApiRecord[]>("/responsable/catalog/programmes?limit=200", token),
          apiRequest<ApiRecord[]>("/responsable/catalog/matieres?limit=200", token),
          apiRequest<ApiRecord[]>("/responsable/gestion/users?role=CANDIDAT&limit=200", token),
          apiRequest<ApiRecord[]>("/responsable/gestion/users?role=ENSEIGNANT&limit=200", token),
          apiRequest<ApiRecord[]>("/responsable/gestion/etudiants?limit=200", token),
        ]);
        if (!active) return;
        setRecords(items);
        const formationOptions = formations.map((item) => ({
          ...item,
          label: `${text(item, "code")} — ${text(item, "titre")}`,
        }));
        const specialtyOptions = formations.flatMap((formation) => {
          const specialties = Array.isArray(formation.specialites) ? formation.specialites as ApiRecord[] : [];
          return specialties.map((specialty) => ({
            ...specialty,
            formation_id: formation.id,
            label: `${text(specialty, "code")} — ${text(specialty, "nom")}`,
          }));
        });
        const candidateOptions = candidates.map((item) => ({
          ...item,
          label: `${text(item, "prenom")} ${text(item, "nom")} · ${text(item, "email")}`,
        }));
        const teacherOptions = teachers.map((item) => ({
          ...item,
          label: `${text(item, "prenom")} ${text(item, "nom")}`,
        }));
        const programOptions = programmes.map((item) => ({
          ...item,
          label: `${text(item, "annee_universitaire")} · ${text(item, "niveau_annee")}e année · ${text(item, "semestre")}`,
        }));
        const subjectOptions = matieres.map((item) => ({
          ...item,
          label: `${text(item, "code")} — ${text(item, "nom")}`,
        }));
        const studentOptions = students.map((item) => ({
          ...item,
          label: `${text(item, "matricule")} · ${text(item, "etudiant_prenom")} ${text(item, "etudiant_nom")}`,
        }));
        setReferences({
          formations: formationOptions,
          specialites: specialtyOptions,
          programmes: programOptions,
          matieres: subjectOptions,
          candidates: candidateOptions,
          teachers: teacherOptions,
          students: studentOptions,
        });
      } catch (loadError) {
        if (active) {
          const textError = loadError instanceof Error ? loadError.message : "Impossible de charger les données.";
          setError(textError);
          if (textError.includes("jeton invalide") || textError.includes("401")) {
            window.sessionStorage.removeItem(tokenKey);
            setToken("");
          }
        }
      } finally {
        if (active) setLoading(false);
      }
    }, 250);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [token, tokenLoaded, resource, config.endpoint, config.filter, query, filterValue, refreshKey]);

  const specialtyOptions = useMemo(() => references.specialites.filter((item) =>
    !draft.formation_id || item.formation_id === draft.formation_id,
  ), [draft.formation_id, references.specialites]);
  const programSubjectOptions = useMemo(() => {
    let selectedProgram = draft.programme_id;
    if (resource === "grades" && draft.inscription_id) {
      selectedProgram = String(references.students.find((student) => student.id === draft.inscription_id)?.programme_id ?? "");
    }
    if (!selectedProgram) return [];
    const program = references.programmes.find((item) => item.id === selectedProgram);
    const linked = Array.isArray(program?.programme_matieres) ? program.programme_matieres as ApiRecord[] : [];
    if (!program || linked.length === 0) return [];
    const linkedIds = new Set(linked.map((item) => {
      const subject = item.matiere;
      return typeof subject === "object" && subject !== null && "id" in subject ? String(subject.id) : "";
    }));
    return references.matieres.filter((item) => linkedIds.has(item.id));
  }, [draft.inscription_id, draft.programme_id, references.matieres, references.programmes, references.students, resource]);

  function optionList(field: FieldDefinition): Option[] {
    if (field.options) return field.options.map((option) => ({ id: option.value, label: option.label }));
    if (field.name === "formation_id") return references.formations;
    if (field.name === "specialite_id") return specialtyOptions;
    if (field.name === "programme_id") return references.programmes;
    if (field.name === "utilisateur_id") return references.candidates;
    if (field.name === "inscription_id") return references.students;
    if (field.name === "enseignant_id") return references.teachers;
    if (field.name === "matiere_id") return programSubjectOptions;
    return [];
  }

  function startCreate() {
    setEditingRecord(null);
    setDraft(makeDraft(resource));
    setEditorOpen(true);
    setError("");
    setMessage("");
  }

  function startEdit(record: ApiRecord) {
    setEditingRecord(record);
    setDraft(recordDraft(resource, record));
    setEditorOpen(true);
    setError("");
    setMessage("");
  }

  async function saveRecord(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const endpoint = resource === "candidates" ? "users" : config.endpoint;
      const path = `/responsable/gestion/${endpoint}${editingRecord ? `/${editingRecord.id}` : ""}`;
      await apiRequest(path, token, {
        method: editingRecord ? "PATCH" : "POST",
        body: JSON.stringify(makePayload(resource, draft, Boolean(editingRecord))),
      });
      setEditorOpen(false);
      setMessage(editingRecord ? "Modification enregistrée." : "Enregistrement ajouté.");
      setRefreshKey((current) => current + 1);
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "Impossible d’enregistrer cet élément.");
    } finally {
      setSaving(false);
    }
  }

  async function deleteRecord(record: ApiRecord) {
    const warning = resource === "students"
      ? "Supprimer cette inscription supprimera aussi les notes de l’étudiant. Continuer ?"
      : `Supprimer cet élément de « ${config.label} » ?`;
    if (!token || !window.confirm(warning)) return;
    setError("");
    setMessage("");
    try {
      await apiRequest(`/responsable/gestion/${config.endpoint}/${record.id}`, token, { method: "DELETE" });
      setMessage("Enregistrement supprimé.");
      setRefreshKey((current) => current + 1);
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "Impossible de supprimer cet élément.");
    }
  }

  return (
    <section className="catalogue-manager panel" aria-labelledby="operations-manager-title">
      <div className="manager-heading">
        <div>
          <h2 id="operations-manager-title">{page === "people" ? "Gestion des candidats et étudiants" : `Gestion — ${config.label}`}</h2>
          <p>Les changements sont enregistrés dans la base de données.</p>
        </div>
        {token && (
          <button className="primary-button" type="button" onClick={startCreate}>
            <Plus size={16} /> Ajouter {config.label.toLocaleLowerCase("fr")}
          </button>
        )}
      </div>

      {!tokenLoaded ? <p role="status">Vérification de la connexion…</p> : !token ? (
        <div className="manager-login">
          <p>Connectez-vous avec un compte <strong>Responsable</strong> pour gérer ces données.</p>
          <Link className="primary-button" href="/login">Se connecter</Link>
        </div>
      ) : (
        <>
          {page === "people" && (
            <div className="manager-tabs" role="tablist" aria-label="Gestion des personnes">
              {(["candidates", "students"] as const).map((value) => (
                <button
                  type="button"
                  role="tab"
                  aria-selected={personTab === value}
                  className={personTab === value ? "active" : ""}
                  key={value}
                  onClick={() => {
                    setPersonTab(value);
                    setEditorOpen(false);
                    setQuery("");
                    setFilterValue("");
                    setMessage("");
                    setError("");
                  }}
                >
                  {definitions[value].label}
                </button>
              ))}
            </div>
          )}

          <div className="manager-filters">
            <label className="table-search">
              <span className="sr-only">Rechercher {config.label}</span>
              <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Rechercher…" />
            </label>
            {config.filter && (
              <select aria-label={config.filter.label} value={filterValue} onChange={(event) => setFilterValue(event.target.value)}>
                <option value="">{config.filter.label}</option>
                {config.filter.options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
              </select>
            )}
            {resource === "users" && (
              <select aria-label="Filtrer par rôle" value={filterValue} onChange={(event) => setFilterValue(event.target.value)}>
                <option value="">Tous les rôles</option>
                {definitions.users.fields.find((field) => field.name === "role")?.options?.map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>
            )}
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          {message && <p className="form-success" role="status">{message}</p>}

          {editorOpen && (
            <form className="manager-editor" onSubmit={saveRecord}>
              <div className="panel-heading">
                <h3>{editingRecord ? "Modifier" : "Ajouter"} — {config.label}</h3>
                <button className="icon-button" type="button" aria-label="Fermer" onClick={() => setEditorOpen(false)}><X size={17} /></button>
              </div>
              <div className="form-grid">
                {config.fields.filter((field) => !editingRecord || !field.createOnly).map((field) => {
                  const kind = field.kind ?? "text";
                  if (kind === "checkbox") {
                    return (
                      <label className="manager-checkbox" key={field.name}>
                        <input type="checkbox" checked={draft[field.name] === "true"} onChange={(event) =>
                          setDraft((current) => ({ ...current, [field.name]: String(event.target.checked) }))
                        } />
                        {field.label}
                      </label>
                    );
                  }
                  return (
                    <div className="field" key={field.name}>
                      <label htmlFor={`operations-${field.name}`}>{field.label}</label>
                      {kind === "textarea" ? (
                        <textarea
                          id={`operations-${field.name}`}
                          rows={3}
                          value={draft[field.name] ?? ""}
                          required={field.required && !(editingRecord && field.kind === "password")}
                          onChange={(event) => setDraft((current) => ({ ...current, [field.name]: event.target.value }))}
                        />
                      ) : kind === "select" ? (
                        <select
                          id={`operations-${field.name}`}
                          value={draft[field.name] ?? ""}
                          required={field.required}
                          onChange={(event) => setDraft((current) => ({
                            ...current,
                            [field.name]: event.target.value,
                            ...(field.name === "formation_id" ? { specialite_id: "" } : {}),
                            ...(field.name === "programme_id" || field.name === "inscription_id" ? { matiere_id: "" } : {}),
                          }))}
                        >
                          <option value="">Choisir…</option>
                          {optionList(field).map((option) => <option key={option.id} value={option.id}>{option.label}</option>)}
                        </select>
                      ) : (
                        <input
                          id={`operations-${field.name}`}
                          type={kind}
                          min={kind === "number" ? "0" : undefined}
                          max={field.name === "note" ? "20" : undefined}
                          step={["note"].includes(field.name) ? "0.01" : undefined}
                          value={draft[field.name] ?? ""}
                          required={field.required && !(editingRecord && field.kind === "password")}
                          onChange={(event) => setDraft((current) => ({ ...current, [field.name]: event.target.value }))}
                        />
                      )}
                      {field.name === "password" && editingRecord && <small>Laisser vide pour conserver le mot de passe actuel.</small>}
                    </div>
                  );
                })}
              </div>
              <div className="manager-actions">
                <button className="primary-button" type="submit" disabled={saving}><Save size={15} /> {saving ? "Enregistrement…" : "Enregistrer"}</button>
                <button className="secondary-button" type="button" onClick={() => setEditorOpen(false)}>Annuler</button>
              </div>
            </form>
          )}

          <div className="table-scroll">
            <table className="data-table manager-table">
              <thead><tr>{config.columns.map((column) => <th key={column}>{column}</th>)}<th>Actions</th></tr></thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    {displayRecord(resource, record).map((cell, index) => <td key={`${record.id}-${index}`}>{cell}</td>)}
                    <td className="manager-row-actions">
                      <button className="text-action" type="button" onClick={() => startEdit(record)}><Pencil size={14} /> Modifier</button>
                      <button className="text-action danger-action" type="button" onClick={() => void deleteRecord(record)}><Trash2 size={14} /> Supprimer</button>
                    </td>
                  </tr>
                ))}
                {!loading && records.length === 0 && (
                  <tr><td className="empty-row" colSpan={config.columns.length + 1}>Aucun résultat trouvé.</td></tr>
                )}
              </tbody>
            </table>
          </div>
          {loading && <p className="manager-loading" role="status">Chargement…</p>}
        </>
      )}
    </section>
  );
}
