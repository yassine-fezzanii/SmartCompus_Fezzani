import unittest

from app.main import app


class ResponsableCatalogRouteTests(unittest.TestCase):
    def test_all_management_routes_require_responsable_authentication(self) -> None:
        paths = {
            path: operations
            for path, operations in app.openapi()["paths"].items()
            if path.startswith(("/api/v1/responsable/catalog", "/api/v1/responsable/gestion"))
        }

        self.assertTrue(paths)
        for path, operations in paths.items():
            for method, operation in operations.items():
                if method in {"get", "post", "patch", "delete"}:
                    with self.subTest(path=path, method=method):
                        self.assertTrue(operation.get("security"))


if __name__ == "__main__":
    unittest.main()
