"""API REST para DataClean AI basada en FastAPI.

Expone endpoints para carga de datasets, análisis, aplicación de planes
de limpieza y descarga de resultados.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response

from dataclean.cli import analyze_frame
from dataclean.io import load_dataframe
from dataclean.plan import apply_plan
from dataclean.report import render_report_html
from dataclean.store import DatasetStore

app = FastAPI(
    title="DataClean AI",
    description="Perfilado, calidad, limpieza, modelos y asesor para datasets tabulares.",
    version="0.78.0",
)

store = DatasetStore()


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "DataClean AI", "version": "0.78.0", "docs": "/docs"}


@app.post("/datasets")
async def upload_dataset(
    file: UploadFile = File(...),
    user_id: str = Query("anonymous"),
    target: str | None = Query(None),
) -> dict[str, Any]:
    """Carga un dataset, lo analiza y lo almacena para el usuario."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Se requiere un nombre de archivo")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="El archivo está vacío")

    try:
        df = load_dataframe(content, filename=file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    report, _ = analyze_frame(df, source=file.filename, target=target)
    record = store.create(
        user_id=user_id,
        filename=file.filename,
        df=df,
        report=report,
        content=content,
    )
    return {
        "dataset_id": record["dataset_id"],
        "filename": record["filename"],
        "summary": record["summary"],
        "created_at": record["created_at"],
    }


@app.get("/datasets")
def list_datasets(user_id: str = Query("anonymous")) -> list[dict[str, Any]]:
    """Lista los datasets del usuario."""
    records = store.list_for_user(user_id)
    return [
        {
            "dataset_id": r["dataset_id"],
            "filename": r["filename"],
            "created_at": r["created_at"],
            "applied": r.get("applied", False),
            "summary": r.get("summary", {}),
        }
        for r in records
    ]


@app.get("/datasets/{dataset_id}")
def get_dataset(dataset_id: str, user_id: str = Query("anonymous")) -> dict[str, Any]:
    """Obtiene el registro completo del dataset (informe incluido)."""
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    return record


@app.get("/datasets/{dataset_id}/report.html", response_class=HTMLResponse)
def get_report_html(dataset_id: str, user_id: str = Query("anonymous")) -> str:
    """Devuelve el informe HTML autocontenido."""
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    return render_report_html(record)


@app.post("/datasets/{dataset_id}/apply")
def apply_cleaning_plan(
    dataset_id: str,
    user_id: str = Query("anonymous"),
) -> dict[str, Any]:
    """Aplica el plan de limpieza almacenado y actualiza el registro."""
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")

    try:
        df = store.load_original(user_id, dataset_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Datos originales no disponibles") from exc

    plan = record.get("report", {}).get("plan") or []
    cleaned = apply_plan(df, plan)

    # Re-analizar sobre limpio para delta
    after_report, _ = analyze_frame(cleaned, source=record["filename"])
    record["applied"] = True
    record["report"]["applied"] = {
        "profile": after_report["profile"],
        "issues": after_report["issues"],
        "summary": after_report["summary"],
    }
    store.update(user_id, dataset_id, record, cleaned=cleaned)

    return {
        "dataset_id": dataset_id,
        "applied": True,
        "rows_after": len(cleaned),
        "columns_after": len(cleaned.columns),
    }


@app.get("/datasets/{dataset_id}/cleaned.csv")
def download_cleaned(dataset_id: str, user_id: str = Query("anonymous")) -> Response:
    """Descarga el CSV limpio si el plan fue aplicado."""
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    if not record.get("applied"):
        raise HTTPException(status_code=400, detail="El plan aún no ha sido aplicado")

    folder = store.dataset_dir(user_id, dataset_id)
    cleaned_path = folder / "cleaned.csv"
    if not cleaned_path.exists():
        raise HTTPException(status_code=404, detail="Archivo limpio no encontrado")

    content = cleaned_path.read_bytes()
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{dataset_id}_cleaned.csv"'},
    )


@app.delete("/datasets/{dataset_id}")
def delete_dataset(dataset_id: str, user_id: str = Query("anonymous")) -> dict[str, bool]:
    """Elimina un dataset y todos sus artefactos."""
    deleted = store.delete(user_id, dataset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    return {"deleted": True}
