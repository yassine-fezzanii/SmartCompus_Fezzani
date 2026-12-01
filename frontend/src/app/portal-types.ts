export type CatalogueFormation = {
  id: string;
  code: string;
  titre: string;
  niveau: string;
  est_active: boolean;
  specialites: {
    id: string;
    nom: string;
    est_active: boolean;
    programmes_etudes: {
      niveau_annee: number;
      semestre: string;
      programme_matieres: { matiere: { nom: string } }[];
    }[];
  }[];
  tarifs: {
    specialite_id: string | null;
    annee_universitaire: string;
    categorie_etudiant: string;
    frais_inscription: string | number;
    montant_scolarite: string | number;
    devise: string;
  }[];
};

export type CatalogueCourse = {
  formation_titre: string;
  specialite_nom: string;
  matiere_code: string;
  matiere_nom: string;
  niveau_annee: number;
  semestre: string;
};

export type PortalUser = {
  id: string;
  nom: string;
  prenom: string;
  email: string;
  role: string;
  est_actif: boolean;
};

export type PortalAdmission = {
  id: string;
  candidat_nom: string;
  candidat_prenom: string;
  formation_titre: string;
  specialite_nom: string | null;
  date_soumission: string | null;
  statut: string;
};

export type PortalSummary = {
  candidats: number;
  enseignants: number;
  formations: number;
  preinscriptions: number;
  matieres: number;
  matieres_programmees: number;
  recent_preinscriptions: PortalAdmission[];
};
