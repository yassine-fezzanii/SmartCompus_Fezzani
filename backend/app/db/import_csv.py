"""Replace application data with the validated CSV catalogue in docs/."""

import argparse
import asyncio
import csv
import os
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import UUID

from pwdlib import PasswordHash
from sqlalchemy import text

from app.db import Base
from app.db.models import (
    Formation,
    Matiere,
    ProgrammeEtude,
    ProgrammeMatiere,
    Specialite,
    Tarif,
    Utilisateur,
)
from app.db.session import SessionLocal, engine

DEFAULT_CSV_DIR = Path(__file__).resolve().parents[3] / "docs"
CSV_DIR = Path(os.getenv("SMARTCAMPUS_CSV_DIR", str(DEFAULT_CSV_DIR)))
DEMO_ACCOUNT_PASSWORD = os.getenv("DEMO_ACCOUNT_PASSWORD")

CSV_HEADERS = {
    "formations.csv": (
        "id", "code", "titre", "niveau", "duree_annees",
        "langue_enseignement", "mode", "description", "est_active",
    ),
    "specialites.csv": (
        "id", "formation_id", "code", "nom", "description",
        "capacite_accueil", "est_active",
    ),
    "programmes_etudes.csv": (
        "id", "specialite_id", "annee_universitaire", "niveau_annee",
        "semestre", "credits_ects", "volume_horaire_total", "description",
    ),
    "matieres.csv": (
        "id", "code", "nom", "description", "credits_ects", "volume_horaire",
    ),
    "programme_matieres.csv": (
        "programme_id", "matiere_id", "coefficient", "est_obligatoire", "ordre",
    ),
    "tarifs.csv": (
        "id", "formation_id", "specialite_id", "annee_universitaire",
        "categorie_etudiant", "frais_inscription", "montant_scolarite",
        "devise", "modalites_paiement",
    ),
}

RESPONSABLES = (
    {
        "email": "responsable.info@smartcampus.test",
        "nom": "Ben Salem",
        "prenom": "Hichem",
        "telephone": "+216 70 000 101",
    },
    {
        "email": "responsable.admissions@smartcampus.test",
        "nom": "Mansour",
        "prenom": "Sara",
        "telephone": "+216 70 000 102",
    },
)


def _read_csv(filename: str) -> list[dict[str, str]]:
    path = CSV_DIR / filename
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if tuple(reader.fieldnames or ()) != CSV_HEADERS[filename]:
            raise ValueError(f"En-têtes CSV inattendus dans {path}.")
        rows = list(reader)
    if not rows:
        raise ValueError(f"Le fichier CSV est vide : {path}.")
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"Une ligne contient trop de colonnes dans {path}.")
    return rows


def _required(row: dict[str, str], field: str, filename: str) -> str:
    value = row[field].strip()
    if not value:
        raise ValueError(f"Valeur obligatoire vide : {filename}, colonne {field}.")
    return value


def _optional(row: dict[str, str], field: str) -> str | None:
    return row[field].strip() or None


def _uuid(row: dict[str, str], field: str, filename: str) -> UUID:
    try:
        return UUID(_required(row, field, filename))
    except ValueError as error:
        raise ValueError(f"UUID invalide : {filename}, colonne {field}.") from error


def _integer(row: dict[str, str], field: str, filename: str, optional: bool = False) -> int | None:
    value = _optional(row, field) if optional else _required(row, field, filename)
    if value is None:
        return None
    try:
        numeric_value = Decimal(value)
        if numeric_value != numeric_value.to_integral_value():
            raise InvalidOperation
        return int(numeric_value)
    except (InvalidOperation, ValueError) as error:
        raise ValueError(f"Entier invalide : {filename}, colonne {field}.") from error


def _decimal(row: dict[str, str], field: str, filename: str) -> Decimal:
    value = _required(row, field, filename)
    try:
        return Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"Montant invalide : {filename}, colonne {field}.") from error


def _boolean(row: dict[str, str], field: str, filename: str) -> bool:
    value = _required(row, field, filename).casefold()
    if value not in {"true", "false"}:
        raise ValueError(f"Booléen invalide : {filename}, colonne {field}.")
    return value == "true"


def _ensure_unique(rows: list[dict[str, Any]], field: str, filename: str) -> None:
    values = [row[field] for row in rows]
    if len(values) != len(set(values)):
        raise ValueError(f"Valeur dupliquée dans {filename}, colonne {field}.")


def _load_data() -> dict[str, list[dict[str, Any]]]:
    raw = {name: _read_csv(name) for name in CSV_HEADERS}
    data: dict[str, list[dict[str, Any]]] = {}

    data["formations"] = [
        {
            "id": _uuid(row, "id", "formations.csv"),
            "code": _required(row, "code", "formations.csv"),
            "titre": _required(row, "titre", "formations.csv"),
            "niveau": _required(row, "niveau", "formations.csv"),
            "duree_annees": _integer(row, "duree_annees", "formations.csv"),
            "langue_enseignement": _required(row, "langue_enseignement", "formations.csv"),
            "mode": _required(row, "mode", "formations.csv"),
            "description": _optional(row, "description"),
            "est_active": _boolean(row, "est_active", "formations.csv"),
        }
        for row in raw["formations.csv"]
    ]
    data["specialites"] = [
        {
            "id": _uuid(row, "id", "specialites.csv"),
            "formation_id": _uuid(row, "formation_id", "specialites.csv"),
            "code": _required(row, "code", "specialites.csv"),
            "nom": _required(row, "nom", "specialites.csv"),
            "description": _optional(row, "description"),
            "capacite_accueil": _integer(row, "capacite_accueil", "specialites.csv", optional=True),
            "est_active": _boolean(row, "est_active", "specialites.csv"),
        }
        for row in raw["specialites.csv"]
    ]
    data["programmes_etudes"] = [
        {
            "id": _uuid(row, "id", "programmes_etudes.csv"),
            "specialite_id": _uuid(row, "specialite_id", "programmes_etudes.csv"),
            "annee_universitaire": _required(row, "annee_universitaire", "programmes_etudes.csv"),
            "niveau_annee": _integer(row, "niveau_annee", "programmes_etudes.csv"),
            "semestre": _required(row, "semestre", "programmes_etudes.csv"),
            "credits_ects": _integer(row, "credits_ects", "programmes_etudes.csv", optional=True),
            "volume_horaire_total": _integer(row, "volume_horaire_total", "programmes_etudes.csv", optional=True),
            "description": _optional(row, "description"),
        }
        for row in raw["programmes_etudes.csv"]
    ]
    data["matieres"] = [
        {
            "id": _uuid(row, "id", "matieres.csv"),
            "code": _required(row, "code", "matieres.csv"),
            "nom": _required(row, "nom", "matieres.csv"),
            "description": _optional(row, "description"),
            "credits_ects": _integer(row, "credits_ects", "matieres.csv", optional=True),
            "volume_horaire": _integer(row, "volume_horaire", "matieres.csv", optional=True),
        }
        for row in raw["matieres.csv"]
    ]
    data["programme_matieres"] = [
        {
            "programme_id": _uuid(row, "programme_id", "programme_matieres.csv"),
            "matiere_id": _uuid(row, "matiere_id", "programme_matieres.csv"),
            "coefficient": _decimal(row, "coefficient", "programme_matieres.csv"),
            "est_obligatoire": _boolean(row, "est_obligatoire", "programme_matieres.csv"),
            "ordre": _integer(row, "ordre", "programme_matieres.csv", optional=True),
        }
        for row in raw["programme_matieres.csv"]
    ]
    data["tarifs"] = [
        {
            "id": _uuid(row, "id", "tarifs.csv"),
            "formation_id": _uuid(row, "formation_id", "tarifs.csv"),
            "specialite_id": UUID(value) if (value := _optional(row, "specialite_id")) else None,
            "annee_universitaire": _required(row, "annee_universitaire", "tarifs.csv"),
            "categorie_etudiant": _required(row, "categorie_etudiant", "tarifs.csv"),
            "frais_inscription": _decimal(row, "frais_inscription", "tarifs.csv"),
            "montant_scolarite": _decimal(row, "montant_scolarite", "tarifs.csv"),
            "devise": _required(row, "devise", "tarifs.csv"),
            "modalites_paiement": _optional(row, "modalites_paiement"),
        }
        for row in raw["tarifs.csv"]
    ]

    for collection, filename in (
        ("formations", "formations.csv"),
        ("specialites", "specialites.csv"),
        ("programmes_etudes", "programmes_etudes.csv"),
        ("matieres", "matieres.csv"),
        ("tarifs", "tarifs.csv"),
    ):
        _ensure_unique(data[collection], "id", filename)
    for collection, filename in (
        ("formations", "formations.csv"),
        ("specialites", "specialites.csv"),
        ("matieres", "matieres.csv"),
    ):
        _ensure_unique(data[collection], "code", filename)

    formation_ids = {row["id"] for row in data["formations"]}
    specialite_ids = {row["id"] for row in data["specialites"]}
    programme_ids = {row["id"] for row in data["programmes_etudes"]}
    matiere_ids = {row["id"] for row in data["matieres"]}
    if any(row["formation_id"] not in formation_ids for row in data["specialites"]):
        raise ValueError("specialites.csv référence une formation absente.")
    if any(row["specialite_id"] not in specialite_ids for row in data["programmes_etudes"]):
        raise ValueError("programmes_etudes.csv référence une spécialité absente.")
    if any(
        row["programme_id"] not in programme_ids or row["matiere_id"] not in matiere_ids
        for row in data["programme_matieres"]
    ):
        raise ValueError("programme_matieres.csv référence un programme ou une matière absente.")
    if any(
        row["formation_id"] not in formation_ids
        or (row["specialite_id"] is not None and row["specialite_id"] not in specialite_ids)
        for row in data["tarifs"]
    ):
        raise ValueError("tarifs.csv référence une formation ou une spécialité absente.")

    return data


async def import_csv_data() -> None:
    if not DEMO_ACCOUNT_PASSWORD or not DEMO_ACCOUNT_PASSWORD.strip():
        raise ValueError("Définissez un mot de passe non vide dans DEMO_ACCOUNT_PASSWORD avant l’import.")
    data = _load_data()
    password_hash = PasswordHash.recommended().hash(DEMO_ACCOUNT_PASSWORD)
    table_names = ", ".join(f'"{name}"' for name in Base.metadata.tables)

    async with SessionLocal() as session:
        async with session.begin():
            await session.execute(text(f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE"))
            session.add_all(Formation(**row) for row in data["formations"])
            session.add_all(Specialite(**row) for row in data["specialites"])
            session.add_all(ProgrammeEtude(**row) for row in data["programmes_etudes"])
            session.add_all(Matiere(**row) for row in data["matieres"])
            session.add_all(ProgrammeMatiere(**row) for row in data["programme_matieres"])
            session.add_all(Tarif(**row) for row in data["tarifs"])
            session.add_all(
                Utilisateur(
                    **responsable,
                    role="RESPONSABLE",
                    est_actif=True,
                    password_hash=password_hash,
                )
                for responsable in RESPONSABLES
            )

    for table, rows in data.items():
        print(f"{table}: {len(rows)} lignes")
    print(f"utilisateurs: {len(RESPONSABLES)} comptes responsables de démonstration")
    print("La table alembic_version a été conservée.")


async def main() -> None:
    try:
        await import_csv_data()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--replace",
        action="store_true",
        help="vider toutes les tables applicatives avant l'import CSV",
    )
    arguments = parser.parse_args()
    if not arguments.replace:
        parser.error("L'import vide les tables applicatives; confirmez avec --replace.")
    asyncio.run(main())
