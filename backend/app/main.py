from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.responsable_catalog import router as responsable_catalog_router
from app.api.responsable_operations import router as responsable_operations_router
from app.api.routes import router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="API SmartCampus pour le catalogue académique, les admissions et l’assistant du campus.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(router, prefix=settings.api_prefix)
app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(responsable_catalog_router, prefix=settings.api_prefix)
app.include_router(responsable_operations_router, prefix=settings.api_prefix)


@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {"message": "SmartCampus API", "docs": "/docs"}
