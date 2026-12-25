"""API FastAPI de DataClean AI con documentación OpenAPI enriquecida y autenticación opcional por API key."""

from __future__ import annotations

import json
from datetime import datetime, timezone
import os
from pathlib import Path
from typing import Any, Literal

import pandas as pd
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.security import APIKeyHeader

from dataclean import __version__
from dataclean.cli import analyze_frame
from dataclean.io import load_dataframe
from dataclean.plan import apply_plan, quality_delta
from dataclean.profile import profile_dataframe
from dataclean.quality import detect_issues
from dataclean.report import render_report_html
from dataclean.store import DatasetStore
from dataclean.validation import assess_quality, suggest_rules

app = FastAPI(
    title="DataClean AI",
    description=(
        "Plataforma para perfilar datasets tabulares, detectar problemas de calidad, "
        "generar y aplicar planes de limpieza, detectar variable objetivo, comparar modelos "
        "baseline e informar importancia de variables. Incluye asesor de estrategias de "
        "modelado con evaluación de clustering (KMeans) y estabilidad bootstrap. "
        "El endpoint de aplicación del plan admite sobrescrituras selectivas de estrategias "
        "de limpieza documentadas de forma completa en OpenAPI."
    ),
    version=__version__,
    openapi_tags=[
        {"name": "Datasets", "description": "Carga, consulta y gestión de datasets y sus informes."},
        {"name": "Informes", "description": "Exportación de informes HTML y descarga de datos."},
        {"name": "Sistema", "description": "Estado del servicio y configuración operativa."},
    ],
)

CORS_ORIGINS = os.getenv("DATACLEAN_CORS_ORIGINS", "*").split(",")
API_KEY = os.getenv("DATACLEAN_API_KEY")
STORE_ROOT = Path(os.getenv("DATACLEAN_STORE_ROOT", "data"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = DatasetStore(STORE_ROOT)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_user_id(user_id: str = Query("anonymous", description="Identificador del usuario para aislamiento de datos.")) -> str:
    return user_id


def require_api_key(api_key: str | None = Security(api_key_header)) -> str | None:
    """Valida la API key si DATACLEAN_API_KEY está configurada."""
    if API_KEY is None:
        return None
    if api_key != API_KEY:
        raise HTTPException(status_code=401, detail="API key inválida o ausente.")
    return api_key


@app.get("/health", tags=["Sistema"], summary="Estado del servicio")
def health() -> dict[str, str]:
    """Devuelve el estado operativo y la versión actual."""
    return {"status": "ok", "version": __version__}
