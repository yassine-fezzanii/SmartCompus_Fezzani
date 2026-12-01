"""Load repeatable fictional data for local SmartCampus demonstrations."""

import asyncio
import os
from datetime import date
from typing import Any, TypeVar

from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base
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

ModelT = TypeVar("ModelT", bound=Base)

DEMO_ACCOUNT_PASSWORD = os.getenv("DEMO_ACCOUNT_PASSWORD", "DemoCampus!2026")

SUBJECTS = (
    ("MAT-ALGO", "Algorithmique et programmation", 6, 60),
    ("MAT-PYTHON", "Programmation Python", 5, 48),
    ("MAT-DB", "Bases de données", 5, 48),
    ("MAT-MATH", "Mathématiques pour l'informatique", 4, 42),
    ("MAT-WEB", "Développement Web", 5, 48),
    ("MAT-RESEAU", "Réseaux informatiques", 5, 48),
    ("MAT-SEC", "Introduction à la cybersécurité", 4, 42),
    ("MAT-STAT", "Statistiques appliquées", 5, 48),
    ("MAT-ML", "Apprentissage automatique", 6, 54),
    ("MAT-CLOUD", "Services Cloud", 4, 36),
)

FORMATIONS = (
    {
        "code": "LIC-INFO",
        "titre": "Licence en Informatique",
        "niveau": "Licence",
        "duree_annees": 3,
        "description": "Formation fictive de démonstration en informatique.",
        "specialites": (
            {
                "code": "SPEC-SI",
                "nom": "Systèmes d'information",
                "description": "Conception et gestion de systèmes d'information.",
                "capacite_accueil": 60,
                "semestres": (
                    ("Semestre 1", ("MAT-ALGO", "MAT-PYTHON", "MAT-MATH")),
                    ("Semestre 2", ("MAT-DB", "MAT-WEB", "MAT-CLOUD")),
                ),
            },
            {
                "code": "SPEC-CYBER",
                "nom": "Réseaux et cybersécurité",
                "description": "Administration des réseaux et sécurité informatique.",
                "capacite_accueil": 45,
                "semestres": (
                    ("Semestre 1", ("MAT-ALGO", "MAT-RESEAU", "MAT-MATH")),
                    ("Semestre 2", ("MAT-SEC", "MAT-DB", "MAT-CLOUD")),
                ),
            },
        ),
        "tarifs": (("National", "80.00", "1800.00"), ("International", "120.00", "3200.00")),
    },
    {
        "code": "LIC-DEV",
        "titre": "Licence en Génie logiciel",
        "niveau": "Licence",
        "duree_annees": 3,
        "description": "Formation fictive de démonstration en conception logicielle.",
        "specialites": (
            {
                "code": "SPEC-DEV",
                "nom": "Développement logiciel",
                "description": "Analyse, conception et réalisation de logiciels.",
                "capacite_accueil": 55,
                "semestres": (
                    ("Semestre 1", ("MAT-ALGO", "MAT-PYTHON", "MAT-MATH")),
                    ("Semestre 2", ("MAT-WEB", "MAT-DB", "MAT-CLOUD")),
                ),
            },
        ),
        "tarifs": (("National", "80.00", "1900.00"), ("International", "120.00", "3400.00")),
    },
    {
        "code": "MAS-IA",
        "titre": "Master en Intelligence Artificielle",
        "niveau": "Master",
        "duree_annees": 2,
        "description": "Formation fictive de démonstration en IA et science des données.",
        "specialites": (
            {
                "code": "SPEC-DATA",
                "nom": "Science des données et IA",
                "description": "Analyse de données et modèles d'apprentissage automatique.",
                "capacite_accueil": 30,
                "semestres": (
                    ("Semestre 1", ("MAT-PYTHON", "MAT-STAT", "MAT-DB")),
                    ("Semestre 2", ("MAT-ML", "MAT-STAT", "MAT-CLOUD")),
                ),
            },
        ),
        "tarifs": (("National", "100.00", "2600.00"), ("International", "150.00", "4200.00")),
    },
)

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


def _academic_year(today: date | None = None) -> str:
    current_date = today or date.today()
    start_year = current_date.year if current_date.month >= 9 else current_date.year - 1
    return f"{start_year}-{start_year + 1}"


async def _upsert(
    session: AsyncSession,
    model: type[ModelT],
    keys: dict[str, Any],
    values: dict[str, Any],
) -> ModelT:
    instance = await session.scalar(select(model).filter_by(**keys))
    if instance is None:
        instance = model(**keys, **values)
        session.add(instance)
    else:
        for field, value in values.items():
            setattr(instance, field, value)
    await session.flush()
    return instance


async def seed_demo_data() -> None:
    if not DEMO_ACCOUNT_PASSWORD.strip():
        raise ValueError("DEMO_ACCOUNT_PASSWORD ne peut pas être vide.")

    password_hash = PasswordHash.recommended().hash(DEMO_ACCOUNT_PASSWORD)
    academic_year = _academic_year()
    subject_by_code = {subject[0]: subject for subject in SUBJECTS}

    async with SessionLocal() as session:
        async with session.begin():
            subjects: dict[str, Matiere] = {}
            for code, name, credits, hours in SUBJECTS:
                subjects[code] = await _upsert(
                    session,
                    Matiere,
                    {"code": code},
                    {
                        "nom": name,
                        "description": f"Matière fictive de démonstration : {name}.",
                        "credits_ects": credits,
                        "volume_horaire": hours,
                    },
                )

            for formation_data in FORMATIONS:
                formation_fields = {
                    key: value
                    for key, value in formation_data.items()
                    if key not in {"code", "specialites", "tarifs"}
                }
                formation = await _upsert(
                    session,
                    Formation,
                    {"code": formation_data["code"]},
                    formation_fields,
                )

                for specialite_data in formation_data["specialites"]:
                    specialite_fields = {
                        key: value
                        for key, value in specialite_data.items()
                        if key not in {"code", "semestres"}
                    }
                    specialite = await _upsert(
                        session,
                        Specialite,
                        {"code": specialite_data["code"]},
                        {"formation_id": formation.id, **specialite_fields},
                    )

                    for semester, subject_codes in specialite_data["semestres"]:
                        programme = await _upsert(
                            session,
                            ProgrammeEtude,
                            {
                                "specialite_id": specialite.id,
                                "annee_universitaire": academic_year,
                                "niveau_annee": 1,
                                "semestre": semester,
                            },
                            {
                                "credits_ects": 30,
                                "volume_horaire_total": sum(
                                    subject_by_code[code][3] for code in subject_codes
                                ),
                                "description": f"Programme fictif de démonstration — {semester}.",
                            },
                        )

                        for order, code in enumerate(subject_codes, start=1):
                            await _upsert(
                                session,
                                ProgrammeMatiere,
                                {
                                    "programme_id": programme.id,
                                    "matiere_id": subjects[code].id,
                                },
                                {
                                    "coefficient": "2.00",
                                    "est_obligatoire": True,
                                    "ordre": order,
                                },
                            )

                for category, registration_fee, tuition_fee in formation_data["tarifs"]:
                    await _upsert(
                        session,
                        Tarif,
                        {
                            "formation_id": formation.id,
                            "specialite_id": None,
                            "annee_universitaire": academic_year,
                            "categorie_etudiant": category,
                        },
                        {
                            "frais_inscription": registration_fee,
                            "montant_scolarite": tuition_fee,
                            "devise": "TND",
                            "modalites_paiement": "Montants fictifs de démonstration.",
                        },
                    )

            for responsable in RESPONSABLES:
                await _upsert(
                    session,
                    Utilisateur,
                    {"email": responsable["email"]},
                    {
                        "nom": responsable["nom"],
                        "prenom": responsable["prenom"],
                        "telephone": responsable["telephone"],
                        "role": "RESPONSABLE",
                        "est_actif": True,
                        "password_hash": password_hash,
                    },
                )

    print(
        "Seed terminé : "
        f"{len(FORMATIONS)} formations, "
        f"{sum(len(formation['specialites']) for formation in FORMATIONS)} spécialités, "
        f"{len(SUBJECTS)} matières, {len(RESPONSABLES)} comptes responsables."
    )
    print(f"Année universitaire : {academic_year}.")


async def main() -> None:
    try:
        await seed_demo_data()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
