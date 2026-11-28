# Modèle de données PostgreSQL — SmartCampus AI

Ce document présente la conception complète du modèle de données relationnel de **SmartCampus AI** (avec extension `pgvector` activée pour le pipeline RAG).

---

## Vue d'ensemble du Schéma (Tâche 1 + Tâche 2)

```mermaid
erDiagram
    %% ==========================================
    %% 1. OFFRE ACADÉMIQUE (SA-12 / Tâche 1)
    %% ==========================================
    FORMATIONS ||--o{ SPECIALITES : "propose"
    FORMATIONS ||--o{ CONDITIONS_ADMISSION : "definit"
    FORMATIONS ||--o{ PREREQUIS : "exige"
    FORMATIONS ||--o{ TARIFS : "tarife"
    FORMATIONS ||--o{ DEMANDES_PREINSCRIPTION : "recoit"

    SPECIALITES ||--o{ PROGRAMMES_ETUDES : "organise"
    SPECIALITES |o--o{ CONDITIONS_ADMISSION : "precise"
    SPECIALITES |o--o{ PREREQUIS : "exige"
    SPECIALITES |o--o{ TARIFS : "adapte"
    SPECIALITES |o--o{ DEMANDES_PREINSCRIPTION : "cible"

    PROGRAMMES_ETUDES ||--o{ PROGRAMME_MATIERES : "contient"
    MATIERES ||--o{ PROGRAMME_MATIERES : "est_enseignee_dans"
    MATIERES |o--o{ PREREQUIS : "requiert"
    MATIERES ||--o{ DEMANDES_EQUIVALENCES : "concerne"

    %% ==========================================
    %% 2. UTILISATEURS & CHAT (SA-13 / Tâche 2)
    %% ==========================================
    UTILISATEURS |o--o| PROFILS_ACADEMIQUES : "possede"
    UTILISATEURS ||--o{ VISITEURS : "rattache"
    UTILISATEURS ||--o{ CONVERSATIONS : "engage"
    UTILISATEURS ||--o{ DEMANDES_PREINSCRIPTION : "soumet"
    UTILISATEURS ||--o{ DEMANDES_EQUIVALENCES : "demande"
    UTILISATEURS ||--o{ RENDEZ_VOUS : "participe"
    UTILISATEURS ||--o{ ENTRETIENS : "evalue"

    VISITEURS ||--o{ CONVERSATIONS : "initie"
    CONVERSATIONS ||--o{ MESSAGES : "contient"

    DEMANDES_PREINSCRIPTION ||--o{ DEMANDES_EQUIVALENCES : "inclut"
    DEMANDES_PREINSCRIPTION ||--o{ RENDEZ_VOUS : "programme"
    RENDEZ_VOUS ||--o| ENTRETIENS : "aboutit_a"

    %% ==========================================
    %% DÉFINITIONS DES TABLES
    %% ==========================================
    UTILISATEURS {
        uuid id PK
        varchar email UK
        varchar password_hash
        varchar nom
        varchar prenom
        varchar telephone
        varchar role "CANDIDAT|RESPONSABLE|ADMIN|ENSEIGNANT"
        boolean est_actif
        timestamptz created_at
        timestamptz updated_at
    }

    VISITEURS {
        uuid id PK
        uuid visitor_token UK
        varchar ip_hash
        varchar user_agent
        uuid utilisateur_id FK
        timestamptz dernier_acces
        timestamptz created_at
        timestamptz updated_at
    }

    CONVERSATIONS {
        uuid id PK
        uuid visiteur_id FK
        uuid utilisateur_id FK
        varchar titre
        timestamptz created_at
        timestamptz updated_at
    }

    MESSAGES {
        uuid id PK
        uuid conversation_id FK
        varchar sender "USER|ASSISTANT|SYSTEM"
        varchar type_message "TEXT|AUDIO"
        text contenu
        varchar audio_url
        varchar langue_detectee "ar|fr|en|ar-TN"
        jsonb sources_json
        timestamptz created_at
        timestamptz updated_at
    }

    PROFILS_ACADEMIQUES {
        uuid id PK
        uuid utilisateur_id UK,FK
        varchar dernier_diplome
        varchar etablissement_origine
        varchar specialite_origine
        smallint annee_obtention
        numeric moyenne_generale
        varchar niveau_langue_francais
        varchar niveau_langue_anglais
        timestamptz created_at
        timestamptz updated_at
    }

    DEMANDES_PREINSCRIPTION {
        uuid id PK
        uuid candidat_id FK
        uuid formation_id FK
        uuid specialite_id FK
        varchar annee_universitaire
        varchar statut "BROUILLON|SOUMISE|EN_ETUDE|ENTRETIEN_PLANIFIE|ACCEPTEE|REFUSEE|LISTE_ATTENTE"
        timestamptz date_soumission
        jsonb pieces_jointes_json
        text commentaire_responsable
        timestamptz created_at
        timestamptz updated_at
    }

    DEMANDES_EQUIVALENCES {
        uuid id PK
        uuid candidat_id FK
        uuid candidature_id FK
        uuid matiere_cible_id FK
        varchar diplome_ou_matiere_origine
        varchar etablissement_origine
        varchar justificatif_url
        varchar statut "EN_ATTENTE|APPROUVEE|REJETEE"
        uuid decision_par_id FK
        text commentaire_decision
        timestamptz created_at
        timestamptz updated_at
    }

    RENDEZ_VOUS {
        uuid id PK
        uuid candidat_id FK
        uuid responsable_id FK
        uuid candidature_id FK
        timestamptz date_heure
        smallint duree_minutes
        varchar type_rdv "ORIENTATION|ENTRETIEN_ADMISSION"
        varchar lieu_ou_lien
        varchar statut "PLANIFIE|CONFIRME|ANNULE|TERMINE"
        text notes_preparation
        timestamptz created_at
        timestamptz updated_at
    }

    ENTRETIENS {
        uuid id PK
        uuid rendez_vous_id UK,FK
        uuid evaluateur_id FK
        numeric note_globale
        jsonb grille_evaluation
        varchar avis "FAVORABLE|RESERVE|DEFAVORABLE"
        text commentaires
        timestamptz date_evaluation
        timestamptz created_at
        timestamptz updated_at
    }

    FORMATIONS {
        uuid id PK
        varchar code UK
        varchar titre
        varchar niveau
        smallint duree_annees
        varchar langue_enseignement
        varchar mode
        text description
        boolean est_active
        timestamptz created_at
        timestamptz updated_at
    }

    SPECIALITES {
        uuid id PK
        uuid formation_id FK
        varchar code UK
        varchar nom
        text description
        int capacite_accueil
        boolean est_active
        timestamptz created_at
        timestamptz updated_at
    }

    PROGRAMMES_ETUDES {
        uuid id PK
        uuid specialite_id FK
        varchar annee_universitaire
        smallint niveau_annee
        varchar semestre
        smallint credits_ects
        int volume_horaire_total
        text description
        timestamptz created_at
        timestamptz updated_at
    }

    MATIERES {
        uuid id PK
        varchar code UK
        varchar nom
        text description
        smallint credits_ects
        int volume_horaire
        timestamptz created_at
        timestamptz updated_at
    }

    PROGRAMME_MATIERES {
        uuid programme_id PK,FK
        uuid matiere_id PK,FK
        numeric coefficient
        boolean est_obligatoire
        smallint ordre
    }

    CONDITIONS_ADMISSION {
        uuid id PK
        uuid formation_id FK
        uuid specialite_id FK
        varchar titre
        varchar diplome_requis
        numeric moyenne_minimale
        varchar type_selection
        jsonb pieces_a_fournir
        text description
        timestamptz created_at
        timestamptz updated_at
    }

    PREREQUIS {
        uuid id PK
        uuid formation_id FK
        uuid specialite_id FK
        uuid matiere_id FK
        varchar categorie
        varchar intitule
        text description
        boolean est_obligatoire
        timestamptz created_at
        timestamptz updated_at
    }

    TARIFS {
        uuid id PK
        uuid formation_id FK
        uuid specialite_id FK
        varchar annee_universitaire
        varchar categorie_etudiant
        numeric frais_inscription
        numeric montant_scolarite
        varchar devise
        text modalites_paiement
        timestamptz created_at
        timestamptz updated_at
    }
```

---

## Synthèse des Relations — Tâche 2 (SA-13)

| Table | Clé Primaire | Clés Étrangères (FK) | Règle Métier & Contrainte |
| :--- | :--- | :--- | :--- |
| `utilisateurs` | `id (UUID)` | Aucune | `CHECK role IN ('CANDIDAT', 'RESPONSABLE', 'ADMIN', 'ENSEIGNANT')`. Unique sur `email`. |
| `visiteurs` | `id (UUID)` | `utilisateur_id` → `utilisateurs(id)` (ON DELETE SET NULL) | Suivi des visiteurs sans compte avec `visitor_token` UUID unique. |
| `conversations` | `id (UUID)` | `visiteur_id` → `visiteurs(id)`<br>`utilisateur_id` → `utilisateurs(id)` | `CHECK (visiteur_id IS NOT NULL OR utilisateur_id IS NOT NULL)`. |
| `messages` | `id (UUID)` | `conversation_id` → `conversations(id)` (ON DELETE CASCADE) | `CHECK type_message IN ('TEXT', 'AUDIO')`. Support vocal (`audio_url`), langue (`langue_detectee`) et sources RAG (`sources_json`). Index composite `(conversation_id, created_at)`. |
| `profils_academiques` | `id (UUID)` | `utilisateur_id` → `utilisateurs(id)` (ON DELETE CASCADE) | Relation 1:1 stricte (`UNIQUE utilisateur_id`). |
| `demandes_preinscription` | `id (UUID)` | `candidat_id` → `utilisateurs(id)`<br>`formation_id` → `formations(id)`<br>`specialite_id` → `specialites(id)` | Workflow de statut : `BROUILLON`, `SOUMISE`, `EN_ETUDE`, `ACCEPTEE`, etc. Pièces jointes en `JSONB`. |
| `demandes_equivalences` | `id (UUID)` | `candidat_id` → `utilisateurs(id)`<br>`candidature_id` → `demandes_preinscription(id)`<br>`matiere_cible_id` → `matieres(id)`<br>`decision_par_id` → `utilisateurs(id)` | Demande de dispense/équivalence pour une matière cible spécifique du programme. |
| `rendez_vous` | `id (UUID)` | `candidat_id` → `utilisateurs(id)`<br>`responsable_id` → `utilisateurs(id)`<br>`candidature_id` → `demandes_preinscription(id)` | `CHECK duree_minutes > 0`. Types `ORIENTATION` ou `ENTRETIEN_ADMISSION`. |
| `entretiens` | `id (UUID)` | `rendez_vous_id` → `rendez_vous(id)` (ON DELETE CASCADE, UNIQUE)<br>`evaluateur_id` → `utilisateurs(id)` | Relation 1:1 avec le RDV d'entretien. Grille d'évaluation en `JSONB`, avis `FAVORABLE`, `RESERVE`, ou `DEFAVORABLE`. |
