import unittest
from types import SimpleNamespace
from uuid import uuid4

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api.auth import (
    LoginRequest,
    create_access_token,
    get_current_responsable,
    login,
    password_hash,
)


class FakeSession:
    def __init__(self, user: SimpleNamespace) -> None:
        self.user = user

    async def get(self, model: object, user_id: object) -> SimpleNamespace | None:
        return self.user if self.user.id == user_id else None

    async def scalar(self, statement: object) -> SimpleNamespace:
        return self.user


class ResponsableAuthTests(unittest.IsolatedAsyncioTestCase):
    async def test_responsable_can_login_and_use_token(self) -> None:
        user = SimpleNamespace(
            id=uuid4(),
            email="responsable@example.test",
            password_hash=password_hash.hash("correct-password"),
            role="RESPONSABLE",
            est_actif=True,
        )
        token_response = await login(
            LoginRequest(email=user.email, password="correct-password"),
            FakeSession(user),
        )
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials=token_response.access_token,
        )

        authenticated = await get_current_responsable(credentials, FakeSession(user))

        self.assertEqual(authenticated.id, user.id)
        self.assertEqual(token_response.token_type, "bearer")
        self.assertGreater(token_response.expires_in, 0)

    async def test_login_rejects_non_responsable_accounts(self) -> None:
        user = SimpleNamespace(
            id=uuid4(),
            email="candidate@example.test",
            password_hash=password_hash.hash("correct-password"),
            role="CANDIDAT",
            est_actif=True,
        )

        with self.assertRaises(HTTPException) as error:
            await login(
                LoginRequest(email=user.email, password="correct-password"),
                FakeSession(user),
            )

        self.assertEqual(error.exception.status_code, 403)

    async def test_protected_dependency_rejects_missing_or_invalid_tokens(self) -> None:
        user = SimpleNamespace(id=uuid4(), role="RESPONSABLE", est_actif=True)
        session = FakeSession(user)

        for credentials in (
            None,
            HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid"),
        ):
            with self.subTest(credentials=credentials):
                with self.assertRaises(HTTPException) as error:
                    await get_current_responsable(credentials, session)
                self.assertEqual(error.exception.status_code, 401)

    async def test_protected_dependency_rejects_other_roles(self) -> None:
        user = SimpleNamespace(id=uuid4(), role="ADMIN", est_actif=True)
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials=create_access_token(user.id),
        )

        with self.assertRaises(HTTPException) as error:
            await get_current_responsable(credentials, FakeSession(user))

        self.assertEqual(error.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
