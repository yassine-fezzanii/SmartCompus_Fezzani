IMPORT IIT — CSV ALIGNÉS SUR LE SCHÉMA SQLALCHEMY / POSTGRESQL

Fichiers d'import (ordre recommandé):
1. formations.csv
2. specialites.csv
3. programmes_etudes.csv
4. matieres.csv
5. programme_matieres.csv
6. tarifs.csv

Fichiers complémentaires:
- conditions_admission_template.csv : en-têtes uniquement, aucune condition inventée.
- prerequis_template.csv : en-têtes uniquement, à remplir après validation.
- sources_programmes.csv : provenance des matières et statut de fiabilité; table de traçabilité hors schéma fourni.
- sources_tarifs.csv : provenance des tarifs.
- matieres_non_rattachees.csv : matières/thèmes publiés sans année/semestre; à ne pas insérer dans programme_matieres tant que la maquette n'est pas connue.

Conventions:
- UUID déterministes déjà fournis dans les colonnes id et FK: importez les fichiers sans modifier les identifiants.
- Année universitaire utilisée: 2026-2027 (à adapter à votre année de campagne).
- Semestre "NP" = semestre non précisé dans la source officielle. Pour le cycle préparatoire, l'année MP1/MP2 est connue, mais pas le semestre.
- Les formations sans année officielle publiée n'ont pas de ligne artificielle dans programmes_etudes; leurs thèmes restent dans matieres.csv et matieres_non_rattachees.csv.
- Le catalogue matieres.csv est dédupliqué par nom de matière.
- programme_matieres.coefficient = 1.00 par défaut technique, pas un coefficient pédagogique confirmé par IIT.
- Tarifs: montant_scolarite reprend le montant publié (national TND / international EUR); frais_inscription repris du barème précédent. La période est conservée dans modalites_paiement. À vérifier auprès de l'administration IIT avant publication.
- Les CSV sont des données d'amorçage. Les champs absents des sources restent vides; ne pas considérer les thèmes génériques comme des matières de maquette validées.

Résumé:
Formations: 15
Spécialités: 15
Programmes année/semestre: 40
Matières catalogue: 211
Liaisons programme-matière: 87
Tarifs: 28

Import dans la base locale (depuis la racine du projet):

```powershell
docker compose up -d db
docker compose build backend
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend python -m app.db.import_csv --replace
```

Attention: `--replace` vide les tables applicatives avant l'import, mais conserve
`alembic_version`. Les deux comptes responsables de démonstration sont recréés.
Avant l'import, définissez un mot de passe non vide dans `DEMO_ACCOUNT_PASSWORD`
dans `.env`. Le mot de passe n'est pas stocké dans le dépôt.
