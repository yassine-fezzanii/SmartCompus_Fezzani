# SmartCampus AI — Contexte Global du Projet & Feuille de Route

> **Document de transfert de contexte / Memory Handover**  
> Conservez ce fichier et fournissez-le au début d'une nouvelle session d'assistance si la limite de contexte est atteinte.

---

## 1. Qui suis-je et quel est mon projet ?

- **Porteur du projet :** Yassine Fezzani
- **Dépôt Git :** `https://github.com/yassine-fezzanii/SmartCompus_Fezzani.git`
- **Nom du projet :** **SmartCampus AI**
- **Objectif global :** Développer une plateforme universitaire intelligente d'orientation, d'admission et d'assistance aux candidats et étudiants. La plateforme intègre un chatbot d'orientation alimenté par **RAG (Retrieval-Augmented Generation)** et un **LLM local**.
- **Spécificité linguistique clé :** Le système doit comprendre et répondre en :
  1. **Arabe standard (العربية الفصحى)**
  2. **Français**
  3. **Anglais**
  4. **Derja tunisienne en Arabizi** (alphabet latin avec chiffres : 3 = ع, 7 = ح, 9 = ق, 5 = خ)
  5. **Messages vocaux (Audio input)** : transcription automatique en texte puis réponse par le LLM.

---

## 2. Stack Technique et Choix d'Architecture

- **Base de données :** PostgreSQL 16 avec extension vectorielle **`pgvector`** (image Docker : `pgvector/pgvector:pg16`).
- **ORM & Migrations :** Python **SQLAlchemy 2.0 (asyncio + asyncpg)** + **Alembic**.
- **Backend API :** **FastAPI** (`/api/v1/chat`, `/api/v1/health`, etc.).
- **Frontend :** Next.js (App Router, TypeScript, Tailwind CSS).
- **LLM & Inference Locale :** Exécution 100% locale sans API payante (recommandé via **Ollama** avec le modèle **Qwen 2.5 (7B/14B)** pour sa haute performance en arabe/français/anglais/code-switching).
- **Module Vocal :** **OpenAI Whisper** local (via `faster-whisper`) pour la conversion Speech-to-Text des messages vocaux.
- **Embeddings multilingues :** Modèle cross-lingual (ex. `BAAI/bge-m3` ou `nomic-embed-text`) permettant à une question posée en arabe ou en arabizi de matcher un document universitaire stocké en français.
- **Workflow Git :** Modèle Git Feature Branch avec PR :
  - `dev` : branche centrale de développement (toujours stable).
  - Branches de fonctionnalités : `SA-12`, `SA-13`, `SA-14`, etc., mergées vers `dev` via Pull Request sur GitHub.

---

## 3. Découpage du Projet en Tâches (User Story Modèle de Données)

### ✅ Tâche 1 : Offre académique, programmes et tarifs (`SA-12`) — TERMINÉE & MERGÉE
- Tables créées dans PostgreSQL via migration Alembic `20261127_0001` :
  1. `formations`
  2. `specialites`
  3. `programmes_etudes`
  4. `matieres`
  5. `programme_matieres` (liaison N:N avec coefficients, caractère obligatoire, ordre)
  6. `conditions_admission`
  7. `prerequis`
  8. `tarifs`
- Modèles SQLAlchemy créés dans `backend/app/db/models/academic.py`.
- Documentation & diagramme ERD créés dans `docs/database-model.md`.

---

### ⏳ Tâche 2 : Gestion des utilisateurs, conversations, admissions et entretiens (`SA-13`) — EN COURS
**Objectif :** Définir les tables pour visiteurs sans compte, candidats, responsables, conversations, candidatures, équivalences et entretiens.
- **Tables à créer :**
  1. `utilisateurs` : table unifiée (candidats, responsables, admins) avec gestion des rôles (`PyJWT` / `pwdlib[argon2]`).
  2. `visiteurs` : suivi des sessions anonymes (reliables ultérieurement à un compte).
  3. `conversations` : sessions de chat (reliée à `session_id: UUID`).
  4. `messages` : messages de chat (avec support `type_message`: `TEXT`/`AUDIO`, `audio_url`, `langue_detectee`).
  5. `profils_academiques` : parcours antérieur du candidat (1:1 avec utilisateur candidat).
  6. `demandes_preinscription` : dossiers de candidatures avec statuts (`BROUILLON`, `SOUMISE`, `ACCEPTEE`, etc.).
  7. `demandes_equivalences` : demandes de dispense/équivalence de matières (reliées à `matieres`).
  8. `rendez_vous` : planification des entretiens ou RDV d'orientation.
  9. `entretiens` : grilles d'évaluation et décisions des évaluateurs.
- **Branche Git :** `SA-13` (basée sur `dev`).

---

### ⏳ Tâche 3 : Documents RAG, versioning et synchronisation vectorielle (`SA-14`) — À VENIR
**Objectif :** Enregistrer les documents importés par le responsable, leurs versions, et le suivi automatique de la vectorisation.
- **Tables prévues :**
  1. `documents` : documents officiels (brochures, règlements, syllabus, FAQ).
  2. `document_versions` : gestion des versions (v1, v2, v3, hachage SHA-256, statut courant).
  3. `document_chunks` : chunks textuels découpés + colonne `embedding VECTOR(dim)` pour la recherche vectorielle `pgvector`.
  4. `traitements_vectorisation` : suivi des tâches d'arrière-plan (indexation, réindexation, suppression).

---

## 4. Ce qu'il reste à faire immédiatement pour reprendre la session

1. Basculer sur la branche `SA-13` depuis la branche `dev` à jour :
   ```powershell
   git fetch origin
   git checkout dev
   git pull origin dev
   git checkout -b SA-13
   ```
2. Implémenter le fichier `backend/app/db/models/users_admissions.py` contenant les 9 tables de la Tâche 2.
3. Créer et appliquer la migration Alembic `20261128_0002_users_admissions_tables.py` avec `docker compose run --rm backend alembic upgrade head`.
4. Mettre à jour `docs/database-model.md` avec le diagramme ERD complet.
5. Valider dans pgAdmin 4, commit, push sur `SA-13`, et ouvrir la Pull Request vers `dev`.
