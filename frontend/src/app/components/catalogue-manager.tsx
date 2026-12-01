"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { BookOpen, Pencil, Plus, Save, Trash2, X } from "lucide-react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const tokenKey = "smartcampus_access_token";

export type ResourceKey = "formations" | "specialites" | "programmes" | "matieres" | "conditions-admission" | "tarifs";
type FieldKind = "text" | "number" | "textarea" | "select" | "checkbox";
type FieldDefinition = {
  name: string;
  label: string;
  kind?: FieldKind;
  required?: boolean;
  options?: { value: string; label: string }[];
};
type ResourceDefinition = {
  label: string;
  endpoint: string;
  base?: "catalog" | "gestion";
  columns: string[];
  fields: FieldDefinition[];
};

type Matiere = {
  id: string;
  code: string;
  nom: string;
  description: string | null;
  credits_ects: number | null;
  volume_horaire: number | null;
};

type ProgrammeMatiere = {
  coefficient: string | number;
  est_obligatoire: boolean;
  ordre: number | null;
  matiere: Matiere;
};

type Programme = {
  id: string;
  specialite_id: string;
  annee_universitaire: string;
  niveau_annee: number;
  semestre: string;
  credits_ects: number | null;
  volume_horaire_total: number | null;
  description: string | null;
  programme_matieres: ProgrammeMatiere[];
};

type Specialite = {
  id: string;
  formation_id: string;
  code: string;
  nom: string;
  description: string | null;
  capacite_accueil: number | null;
  est_active: boolean;
  programmes_etudes: Programme[];
};

type ConditionAdmission = {
  id: string;
  formation_id: string;
  specialite_id: string | null;
  titre: string;
  diplome_requis: string;
  moyenne_minimale: string | number | null;
  type_selection: string;
  pieces_a_fournir: string[] | Record<string, unknown> | null;
  description: string | null;
};

type Tarif = {
  id: string;
  formation_id?: string;
  formation_titre?: string;
  specialite_id: string | null;
  specialite_nom?: string | null;
  annee_universitaire: string;
  categorie_etudiant: string;
  frais_inscription: string | number;
  montant_scolarite: string | number;
  devise: string;
  modalites_paiement: string | null;
};

type Formation = {
  id: string;
  code: string;
  titre: string;
  niveau: string;
  duree_annees: number;
  langue_enseignement: string;
  mode: string;
  description: string | null;
  est_active: boolean;
  specialites: Specialite[];
  tarifs: Tarif[];
  conditions_admission: ConditionAdmission[];
};

type Records = {
  formations: Formation[];
  specialites: Specialite[];
  programmes: Programme[];
  matieres: Matiere[];
  "conditions-admission": ConditionAdmission[];
  tarifs: Tarif[];
};

type RecordFor<K extends ResourceKey> = Records[K][number];
type CatalogueRecord = RecordFor<ResourceKey>;
type Draft = Record<string, string>;

const resourceInfo: Record<ResourceKey, ResourceDefinition> = {
  formations: {
    label: "Formations",
    endpoint: "formations",
    columns: ["Code", "Formation", "Niveau", "Durée", "Langue", "Mode", "Statut"],
    fields: [
      { name: "code", label: "Code", required: true },
      { name: "titre", label: "Intitulé", required: true },
      { name: "niveau", label: "Niveau", required: true },
      { name: "duree_annees", label: "Durée (années)", kind: "number", required: true },
      { name: "langue_enseignement", label: "Langue d’enseignement", required: true },
      { name: "mode", label: "Mode d’enseignement", required: true },
      { name: "description", label: "Description", kind: "textarea" },
      { name: "est_active", label: "Active", kind: "checkbox" },
    ],
  },
  specialites: {
    label: "Spécialités",
    endpoint: "specialites",
    columns: ["Code", "Spécialité", "Formation", "Capacité", "Statut"],
    fields: [
      { name: "formation_id", label: "Formation", kind: "select", required: true },
      { name: "code", label: "Code", required: true },
      { name: "nom", label: "Intitulé", required: true },
      { name: "description", label: "Description", kind: "textarea" },
      { name: "capacite_accueil", label: "Capacité d’accueil", kind: "number" },
      { name: "est_active", label: "Active", kind: "checkbox" },
    ],
  },
  programmes: {
    label: "Programmes pédagogiques",
    endpoint: "programmes",
    columns: ["Spécialité", "Année universitaire", "Année", "Semestre", "Matières"],
    fields: [
      { name: "specialite_id", label: "Spécialité", kind: "select", required: true },
      { name: "annee_universitaire", label: "Année universitaire", required: true },
      { name: "niveau_annee", label: "Année d’étude", kind: "number", required: true },
      { name: "semestre", label: "Semestre", required: true },
      { name: "credits_ects", label: "Crédits ECTS", kind: "number" },
      { name: "volume_horaire_total", label: "Volume horaire total", kind: "number" },
      { name: "description", label: "Description", kind: "textarea" },
    ],
  },
  matieres: {
    label: "Matières",
    endpoint: "matieres",
    columns: ["Code", "Matière", "Crédits ECTS", "Volume horaire"],
    fields: [
      { name: "code", label: "Code", required: true },
      { name: "nom", label: "Intitulé", required: true },
      { name: "description", label: "Description", kind: "textarea" },
      { name: "credits_ects", label: "Crédits ECTS", kind: "number" },
      { name: "volume_horaire", label: "Volume horaire", kind: "number" },
    ],
  },
  "conditions-admission": {
    label: "Conditions d’admission",
    endpoint: "conditions-admission",
    columns: ["Condition", "Formation", "Spécialité", "Diplôme requis", "Sélection"],
    fields: [
      { name: "formation_id", label: "Formation", kind: "select", required: true },
      { name: "specialite_id", label: "Spécialité (facultatif)", kind: "select" },
      { name: "titre", label: "Titre", required: true },
      { name: "diplome_requis", label: "Diplôme requis", required: true },
      { name: "moyenne_minimale", label: "Moyenne minimale", kind: "number" },
      { name: "type_selection", label: "Type de sélection", required: true },
      { name: "pieces_a_fournir", label: "Pièces à fournir (une par ligne)", kind: "textarea" },
      { name: "description", label: "Description", kind: "textarea" },
    ],
  },
  tarifs: {
    label: "Tarifs",
    endpoint: "tarifs",
    base: "gestion",
    columns: ["Formation", "Spécialité", "Année", "Catégorie", "Inscription", "Scolarité", "Devise"],
    fields: [
      { name: "formation_id", label: "Formation", kind: "select", required: true },
      { name: "specialite_id", label: "Spécialité (facultatif)", kind: "select" },
      { name: "annee_universitaire", label: "Année universitaire", required: true },
      { name: "categorie_etudiant", label: "Catégorie", required: true },
      { name: "frais_inscription", label: "Frais d’inscription", kind: "number", required: true },
      { name: "montant_scolarite", label: "Montant de scolarité", kind: "number", required: true },
      { name: "devise", label: "Devise", required: true },
      { name: "modalites_paiement", label: "Modalités de paiement", kind: "textarea" },
    ],
  },
};

const resourceKeys = Object.keys(resourceInfo) as ResourceKey[];

function emptyRecords(): Records {
  return { formations: [], specialites: [], programmes: [], matieres: [], "conditions-admission": [], tarifs: [] };
}

function newDraft(resource: ResourceKey): Draft {
  return Object.fromEntries(
    resourceInfo[resource].fields.map((field) => [
      field.name,
      field.kind === "checkbox" ? "true" : "",
    ]),
  );
}

function displayError(payload: unknown, fallback: string): string {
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

async function request<T>(
  path: string,
  token: string,
  options: RequestInit = {},
  base: "catalog" | "gestion" = "catalog",
): Promise<T> {
  const response = await fetch(`${apiUrl}/responsable/${base}${path}`, {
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
    throw new Error(displayError(payload, `La requête a échoué (${response.status}).`));
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

function recordId(record: CatalogueRecord): string {
  return record.id;
}

function recordLabel(resource: ResourceKey, record: CatalogueRecord): string {
  switch (resource) {
    case "formations": return (record as Formation).titre;
    case "specialites": return (record as Specialite).nom;
    case "programmes": {
      const programme = record as Programme;
      return `${programme.annee_universitaire} · ${programme.semestre}`;
    }
    case "matieres": return (record as Matiere).nom;
    case "conditions-admission": return (record as ConditionAdmission).titre;
    case "tarifs": {
      const tarif = record as Tarif;
      return `${tarif.formation_titre} · ${tarif.categorie_etudiant}`;
    }
  }
}

function getDraft(resource: ResourceKey, record: CatalogueRecord): Draft {
  const source = record as unknown as Record<string, unknown>;
  return Object.fromEntries(resourceInfo[resource].fields.map((field) => {
    const value = source[field.name];
    if (field.kind === "checkbox") return [field.name, String(value ?? true)];
    if (field.name === "pieces_a_fournir") {
      const pieces = value;
      return [
        field.name,
        Array.isArray(pieces) ? pieces.join("\n") : pieces && typeof pieces === "object"
          ? JSON.stringify(pieces, null, 2)
          : "",
      ];
    }
    return [field.name, value === null || value === undefined ? "" : String(value)];
  }));
}

function getPayload(resource: ResourceKey, draft: Draft): Record<string, unknown> {
  const nullable = new Set([
    "description",
    "capacite_accueil",
    "credits_ects",
    "volume_horaire_total",
    "volume_horaire",
    "moyenne_minimale",
    "specialite_id",
    "pieces_a_fournir",
    "modalites_paiement",
  ]);
  return Object.fromEntries(resourceInfo[resource].fields.map((field) => {
    const value = draft[field.name] ?? "";
    if (field.kind === "checkbox") return [field.name, value === "true"];
    if (field.kind === "number") return [field.name, value === "" ? null : Number(value)];
    if (field.name === "pieces_a_fournir") {
      const trimmed = value.trim();
      if (!trimmed) return [field.name, null];
      if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
        try {
          const parsed: unknown = JSON.parse(trimmed);
          if (Array.isArray(parsed) || (typeof parsed === "object" && parsed !== null)) {
            return [field.name, parsed];
          }
        } catch {
          throw new Error("Les pièces à fournir doivent être une liste ligne par ligne ou un JSON valide.");
        }
      }
      return [field.name, trimmed.split(/\r?\n/).map((piece) => piece.trim()).filter(Boolean)];
    }
    return [field.name, value.trim() ? value.trim() : nullable.has(field.name) ? null : ""];
  }));
}

export default function CatalogueManager({
  initialResource = "formations",
  allowedResources = resourceKeys,
}: Readonly<{ initialResource?: ResourceKey; allowedResources?: readonly ResourceKey[] }> = {}) {
  const [token, setToken] = useState("");
  const [tokenLoaded, setTokenLoaded] = useState(false);
  const [resource, setResource] = useState<ResourceKey>(initialResource);
  const [records, setRecords] = useState<Records>(emptyRecords);
  const [query, setQuery] = useState("");
  const [formationFilter, setFormationFilter] = useState("");
  const [specialiteFilter, setSpecialiteFilter] = useState("");
  const [activeFilter, setActiveFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [editorOpen, setEditorOpen] = useState(false);
  const [editingRecord, setEditingRecord] = useState<CatalogueRecord | null>(null);
  const [draft, setDraft] = useState<Draft>({});
  const [refreshKey, setRefreshKey] = useState(0);
  const [linkTarget, setLinkTarget] = useState<Programme | null>(null);
  const [linkSubjectId, setLinkSubjectId] = useState("");
  const [linkCoefficient, setLinkCoefficient] = useState("1");
  const [linkRequired, setLinkRequired] = useState(true);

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
        const [formations, specialites, programmes, matieres, conditions, tarifs] = await Promise.all(
          resourceKeys.map(async (key) => {
            const params = new URLSearchParams({ limit: "200" });
            if (key === resource) {
              if (query.trim()) params.set("q", query.trim());
              if (["specialites", "programmes", "conditions-admission", "tarifs"].includes(key) && formationFilter) {
                params.set("formation_id", formationFilter);
              }
              if (["programmes", "conditions-admission", "tarifs"].includes(key) && specialiteFilter) {
                params.set("specialite_id", specialiteFilter);
              }
              if (["formations", "specialites"].includes(key) && activeFilter) {
                params.set("est_active", activeFilter);
              }
            }
            return request<RecordFor<typeof key>[]>(
              `/${resourceInfo[key].endpoint}?${params.toString()}`,
              token,
              {},
              resourceInfo[key].base ?? "catalog",
            );
          }),
        );
        if (active) {
          setRecords({
            formations: formations as Formation[],
            specialites: specialites as Specialite[],
            programmes: programmes as Programme[],
            matieres: matieres as Matiere[],
            "conditions-admission": conditions as ConditionAdmission[],
            tarifs: tarifs as Tarif[],
          });
        }
      } catch (loadError) {
        if (active) {
          const text = loadError instanceof Error ? loadError.message : "Impossible de charger le catalogue.";
          setError(text);
          if (text.includes("401") || text.includes("jeton invalide")) {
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
  }, [token, tokenLoaded, resource, query, formationFilter, specialiteFilter, activeFilter, refreshKey]);

  useEffect(() => {
    if (!linkTarget) return;
    const updated = records.programmes.find((programme) => programme.id === linkTarget.id);
    if (updated && updated !== linkTarget) setLinkTarget(updated);
  }, [linkTarget, records.programmes]);

  const visibleRecords = records[resource] as CatalogueRecord[];
  const specialiteOptions = useMemo(() => {
    const parentId = draft.formation_id ?? formationFilter;
    return records.specialites.filter((item) => !parentId || item.formation_id === parentId);
  }, [draft.formation_id, formationFilter, records.specialites]);
  const filterSpecialiteOptions = useMemo(
    () => records.specialites.filter((item) => !formationFilter || item.formation_id === formationFilter),
    [formationFilter, records.specialites],
  );

  function startCreate() {
    setEditingRecord(null);
    setDraft(newDraft(resource));
    setEditorOpen(true);
    setMessage("");
    setError("");
  }

  function startEdit(record: CatalogueRecord) {
    setEditingRecord(record);
    setDraft(getDraft(resource, record));
    setEditorOpen(true);
    setMessage("");
    setError("");
  }

  async function saveRecord(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const path = `/${resourceInfo[resource].endpoint}${editingRecord ? `/${recordId(editingRecord)}` : ""}`;
      await request(
        path,
        token,
        {
          method: editingRecord ? "PATCH" : "POST",
          body: JSON.stringify(getPayload(resource, draft)),
        },
        resourceInfo[resource].base ?? "catalog",
      );
      setEditorOpen(false);
      setMessage(editingRecord ? "Modification enregistrée." : "Élément ajouté au catalogue.");
      setRefreshKey((current) => current + 1);
    } catch (saveError) {
      setError(saveError instanceof Error ? saveError.message : "Impossible d’enregistrer cet élément.");
    } finally {
      setSaving(false);
    }
  }

  async function deleteRecord(record: CatalogueRecord) {
    if (!token || !window.confirm(`Supprimer « ${recordLabel(resource, record)} » ?`)) return;
    setError("");
    setMessage("");
    try {
      await request(
        `/${resourceInfo[resource].endpoint}/${recordId(record)}`,
        token,
        { method: "DELETE" },
        resourceInfo[resource].base ?? "catalog",
      );
      setMessage("Élément supprimé.");
      setRefreshKey((current) => current + 1);
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "Impossible de supprimer cet élément.");
    }
  }

  async function saveSubjectLink(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || !linkTarget) return;
    const existing = linkTarget.programme_matieres.find((item) => item.matiere.id === linkSubjectId);
    const path = `/programmes/${linkTarget.id}/matieres/${linkSubjectId}`;
    setSaving(true);
    setError("");
    setMessage("");
    try {
      await request(path, token, {
        method: existing ? "PATCH" : "POST",
        body: JSON.stringify({
          coefficient: Number(linkCoefficient),
          est_obligatoire: linkRequired,
          ordre: existing?.ordre ?? linkTarget.programme_matieres.length + 1,
        }),
      });
      setLinkTarget(null);
      setLinkSubjectId("");
      setMessage(existing ? "Association mise à jour." : "Matière associée au programme.");
      setRefreshKey((current) => current + 1);
    } catch (linkError) {
      setError(linkError instanceof Error ? linkError.message : "Impossible de modifier l’association.");
    } finally {
      setSaving(false);
    }
  }

  async function removeSubjectLink(programme: Programme, matiereId: string) {
    if (!token || !window.confirm("Retirer cette matière du programme ?")) return;
    try {
      await request(`/programmes/${programme.id}/matieres/${matiereId}`, token, { method: "DELETE" });
      setMessage("Matière retirée du programme.");
      setRefreshKey((current) => current + 1);
    } catch (linkError) {
      setError(linkError instanceof Error ? linkError.message : "Impossible de retirer cette matière.");
    }
  }

  function showCells(record: CatalogueRecord): string[] {
    switch (resource) {
      case "formations": {
        const item = record as Formation;
        return [item.code, item.titre, item.niveau, `${item.duree_annees} ans`, item.langue_enseignement, item.mode, item.est_active ? "Active" : "Inactive"];
      }
      case "specialites": {
        const item = record as Specialite;
        return [item.code, item.nom, records.formations.find((formation) => formation.id === item.formation_id)?.titre ?? "—", item.capacite_accueil?.toString() ?? "—", item.est_active ? "Active" : "Inactive"];
      }
      case "programmes": {
        const item = record as Programme;
        const speciality = records.specialites.find((candidate) => candidate.id === item.specialite_id);
        const subjects = item.programme_matieres.map(({ matiere }) => matiere.nom).join(", ");
        return [speciality?.nom ?? "—", item.annee_universitaire, `${item.niveau_annee}e`, item.semestre, subjects || "Aucune"];
      }
      case "matieres": {
        const item = record as Matiere;
        return [item.code, item.nom, item.credits_ects?.toString() ?? "—", item.volume_horaire?.toString() ?? "—"];
      }
      case "conditions-admission": {
        const item = record as ConditionAdmission;
        return [
          item.titre,
          records.formations.find((formation) => formation.id === item.formation_id)?.titre ?? "—",
          records.specialites.find((specialite) => specialite.id === item.specialite_id)?.nom ?? "Toutes",
          item.diplome_requis,
          item.type_selection,
        ];
      }
      case "tarifs": {
        const item = record as Tarif;
        return [
          item.formation_titre ?? "—",
          item.specialite_nom ?? "Toutes",
          item.annee_universitaire,
          item.categorie_etudiant,
          `${item.frais_inscription} ${item.devise}`,
          `${item.montant_scolarite} ${item.devise}`,
          item.devise,
        ];
      }
    }
  }

  function fieldOptions(field: FieldDefinition) {
    if (field.name === "formation_id") {
      return records.formations.map((item) => ({ value: item.id, label: `${item.code} — ${item.titre}` }));
    }
    if (field.name === "specialite_id") {
      return specialiteOptions.map((item) => ({ value: item.id, label: `${item.code} — ${item.nom}` }));
    }
    return field.options ?? [];
  }

  return (
    <section className="catalogue-manager panel" aria-labelledby="catalogue-manager-title">
      <div className="manager-heading">
        <div>
          <h2 id="catalogue-manager-title">Gestion du catalogue</h2>
          <p>Ajoutez, modifiez, recherchez ou supprimez les données académiques.</p>
        </div>
        {token && (
          <button className="primary-button" type="button" onClick={startCreate}>
            <Plus size={16} /> Ajouter {resourceInfo[resource].label.toLocaleLowerCase("fr")}
          </button>
        )}
      </div>

      {!tokenLoaded ? <p role="status">Vérification de la connexion…</p> : !token ? (
        <div className="manager-login">
          <p>Connectez-vous avec un compte <strong>Responsable</strong> pour gérer le catalogue.</p>
          <Link className="primary-button" href="/login">Se connecter</Link>
        </div>
      ) : (
        <>
          <div className="manager-tabs" role="tablist" aria-label="Catégories du catalogue">
            {allowedResources.map((key) => (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={resource === key}
                className={resource === key ? "active" : ""}
                onClick={() => {
                  setResource(key);
                  setQuery("");
                  setFormationFilter("");
                  setSpecialiteFilter("");
                  setActiveFilter("");
                  setEditorOpen(false);
                  setLinkTarget(null);
                  setMessage("");
                  setError("");
                }}
              >
                {resourceInfo[key].label}
              </button>
            ))}
          </div>

          <div className="manager-filters">
            <label className="table-search">
              <span className="sr-only">Rechercher {resourceInfo[resource].label.toLocaleLowerCase("fr")}</span>
              <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Rechercher…" />
            </label>
            {["specialites", "programmes", "conditions-admission"].includes(resource) && (
              <select aria-label="Filtrer par formation" value={formationFilter} onChange={(event) => {
                setFormationFilter(event.target.value);
                setSpecialiteFilter("");
              }}>
                <option value="">Toutes les formations</option>
                {records.formations.map((item) => <option key={item.id} value={item.id}>{item.titre}</option>)}
              </select>
            )}
            {["programmes", "conditions-admission"].includes(resource) && (
              <select aria-label="Filtrer par spécialité" value={specialiteFilter} onChange={(event) => setSpecialiteFilter(event.target.value)}>
                <option value="">Toutes les spécialités</option>
                {filterSpecialiteOptions.map((item) => <option key={item.id} value={item.id}>{item.nom}</option>)}
              </select>
            )}
            {["formations", "specialites"].includes(resource) && (
              <select aria-label="Filtrer par statut" value={activeFilter} onChange={(event) => setActiveFilter(event.target.value)}>
                <option value="">Tous les statuts</option>
                <option value="true">Actif</option>
                <option value="false">Inactif</option>
              </select>
            )}
          </div>

          {error && <p className="error" role="alert">{error}</p>}
          {message && <p className="form-success" role="status">{message}</p>}

          {editorOpen && (
            <form className="manager-editor" onSubmit={saveRecord}>
              <div className="panel-heading">
                <h3>{editingRecord ? "Modifier" : "Ajouter"} : {resourceInfo[resource].label}</h3>
                <button className="icon-button" type="button" aria-label="Fermer le formulaire" onClick={() => setEditorOpen(false)}>
                  <X size={17} />
                </button>
              </div>
              <div className="form-grid">
                {resourceInfo[resource].fields.map((field) => {
                  const kind = field.kind ?? "text";
                  if (kind === "checkbox") {
                    return (
                      <label className="manager-checkbox" key={field.name}>
                        <input
                          type="checkbox"
                          checked={draft[field.name] === "true"}
                          onChange={(event) => setDraft((current) => ({ ...current, [field.name]: String(event.target.checked) }))}
                        />
                        {field.label}
                      </label>
                    );
                  }
                  return (
                    <div className="field" key={field.name}>
                      <label htmlFor={`catalogue-${field.name}`}>{field.label}</label>
                      {kind === "textarea" ? (
                        <textarea
                          id={`catalogue-${field.name}`}
                          value={draft[field.name] ?? ""}
                          required={field.required}
                          rows={3}
                          onChange={(event) => setDraft((current) => ({ ...current, [field.name]: event.target.value }))}
                        />
                      ) : kind === "select" ? (
                        <select
                          id={`catalogue-${field.name}`}
                          value={draft[field.name] ?? ""}
                          required={field.required}
                          onChange={(event) => setDraft((current) => ({
                            ...current,
                            [field.name]: event.target.value,
                            ...(field.name === "formation_id" ? { specialite_id: "" } : {}),
                          }))}
                        >
                          <option value="">Choisir…</option>
                          {fieldOptions(field).map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                        </select>
                      ) : (
                        <input
                          id={`catalogue-${field.name}`}
                          type={kind}
                          min={kind === "number" ? "0" : undefined}
                          step={["moyenne_minimale", "frais_inscription", "montant_scolarite"].includes(field.name) ? "0.01" : undefined}
                          value={draft[field.name] ?? ""}
                          required={field.required}
                          onChange={(event) => setDraft((current) => ({ ...current, [field.name]: event.target.value }))}
                        />
                      )}
                    </div>
                  );
                })}
              </div>
              <div className="manager-actions">
                <button className="primary-button" type="submit" disabled={saving}>
                  <Save size={15} /> {saving ? "Enregistrement…" : "Enregistrer"}
                </button>
                <button className="secondary-button" type="button" onClick={() => setEditorOpen(false)}>Annuler</button>
              </div>
            </form>
          )}

          <div className="table-scroll">
            <table className="data-table manager-table">
              <thead>
                <tr>
                  {resourceInfo[resource].columns.map((column) => <th key={column}>{column}</th>)}
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {visibleRecords.map((record) => (
                  <tr key={recordId(record)}>
                    {showCells(record).map((cell, index) => <td key={`${recordId(record)}-${index}`}>{cell}</td>)}
                    <td className="manager-row-actions">
                      {resource === "programmes" && (
                        <button
                          className="text-action"
                          type="button"
                          onClick={() => {
                            setLinkTarget(record as Programme);
                            setLinkSubjectId("");
                            setLinkCoefficient("1");
                            setLinkRequired(true);
                          }}
                        >
                          <BookOpen size={14} /> Matières
                        </button>
                      )}
                      <button className="text-action" type="button" aria-label="Modifier" onClick={() => startEdit(record)}>
                        <Pencil size={14} /> Modifier
                      </button>
                      <button className="text-action danger-action" type="button" aria-label="Supprimer" onClick={() => void deleteRecord(record)}>
                        <Trash2 size={14} /> Supprimer
                      </button>
                    </td>
                  </tr>
                ))}
                {!loading && visibleRecords.length === 0 && (
                  <tr><td className="empty-row" colSpan={resourceInfo[resource].columns.length + 1}>Aucun résultat trouvé.</td></tr>
                )}
              </tbody>
            </table>
          </div>
          {loading && <p className="manager-loading" role="status">Chargement…</p>}

          {linkTarget && (
            <section className="manager-link-panel" aria-label="Gérer les matières du programme">
              <div className="panel-heading">
                <h3>Matières du programme — {linkTarget.annee_universitaire}, {linkTarget.semestre}</h3>
                <button className="icon-button" type="button" aria-label="Fermer" onClick={() => setLinkTarget(null)}><X size={16} /></button>
              </div>
              <ul className="linked-subjects">
                {linkTarget.programme_matieres.map((association) => (
                  <li key={association.matiere.id}>
                    <span>{association.matiere.code} — {association.matiere.nom} · coeff. {association.coefficient} · {association.est_obligatoire ? "obligatoire" : "optionnelle"}</span>
                    <span className="manager-actions">
                      <button className="text-action" type="button" onClick={() => {
                        setLinkSubjectId(association.matiere.id);
                        setLinkCoefficient(String(association.coefficient));
                        setLinkRequired(association.est_obligatoire);
                      }}>Modifier</button>
                      <button className="text-action danger-action" type="button" onClick={() => void removeSubjectLink(linkTarget, association.matiere.id)}>Retirer</button>
                    </span>
                  </li>
                ))}
                {linkTarget.programme_matieres.length === 0 && <li>Aucune matière n’est associée à ce programme.</li>}
              </ul>
              <form className="link-subject-form" onSubmit={saveSubjectLink}>
                <label>
                  Matière
                  <select value={linkSubjectId} required onChange={(event) => setLinkSubjectId(event.target.value)}>
                    <option value="">Choisir une matière…</option>
                    {records.matieres.map((item) => <option key={item.id} value={item.id}>{item.code} — {item.nom}</option>)}
                  </select>
                </label>
                <label>
                  Coefficient
                  <input type="number" min="0.01" step="0.01" required value={linkCoefficient} onChange={(event) => setLinkCoefficient(event.target.value)} />
                </label>
                <label className="manager-checkbox">
                  <input type="checkbox" checked={linkRequired} onChange={(event) => setLinkRequired(event.target.checked)} />
                  Obligatoire
                </label>
                <button className="primary-button" type="submit" disabled={saving}>
                  <Save size={15} /> {saving ? "Enregistrement…" : "Associer"}
                </button>
              </form>
            </section>
          )}
        </>
      )}
    </section>
  );
}
