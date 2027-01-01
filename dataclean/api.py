"""API REST para DataClean AI basada en FastAPI.

Expone endpoints para carga de datasets, análisis, aplicación de planes
de limpieza, descarga de resultados y exportaciones CSV de perfil,
asesor y modelado.
"""

from __future__ import annotations

import io
from typing import Any, Literal

import pandas as pd
from fastapi import Body, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

from dataclean.cli import analyze_frame
from dataclean.io import load_dataframe
from dataclean.plan import apply_plan
from dataclean.report import render_report_html
from dataclean.store import DatasetStore
from dataclean.validation import assess_quality, suggest_rules

app = FastAPI(
    title="DataClean AI",
    description="Perfilado, calidad, limpieza, modelos y asesor para datasets tabulares.",
    version="0.81.0",
)

store = DatasetStore()


class PlanOverride(BaseModel):
    """Sobrescritura de parámetros de un paso del plan.

    Se identifica el paso por índice (preferido) o por coincidencia de
    columna y/o acción. Los params se fusionan con los existentes.
    """

    index: int | None = None
    column: str | None = None
    action: str | None = None
    params: dict[str, Any] | None = None




class QualityRule(BaseModel):
    """Regla de validación de calidad de datos."""

    id: str | None = None
    kind: Literal["min", "max", "range", "not_null", "unique", "date_order"]
    column: str
    column2: str | None = None
    min: float | None = None
    max: float | None = None
    critical: bool = True


class ValidateRequest(BaseModel):
    """Cuerpo opcional para la validación. Si se omiten las reglas, se utilizan las sugeridas automáticamente."""

    rules: list[QualityRule] | None = None


class ApplyRequest(BaseModel):
    """Cuerpo opcional para la aplicación del plan."""

    overrides: list[PlanOverride] | None = None


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "DataClean AI", "version": "0.81.0", "docs": "/docs"}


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


def _flatten_profile(columns: list[dict[str, Any]]) -> pd.DataFrame:
    """Convierte perfiles de columnas en un DataFrame plano."""
    rows = []
    for col in columns:
        row = {
            "name": col.get("name"),
            "dtype": col.get("dtype"),
            "kind": col.get("kind"),
            "missing": col.get("missing"),
            "missing_pct": col.get("missing_pct"),
            "unique": col.get("unique"),
            "unique_pct": col.get("unique_pct"),
        }
        numeric = col.get("numeric") or {}
        for k, v in numeric.items():
            row[f"numeric_{k}"] = v
        rows.append(row)
    return pd.DataFrame(rows)


@app.get("/datasets/{dataset_id}/profile.csv")
def download_profile_csv(dataset_id: str, user_id: str = Query("anonymous")) -> Response:
    """Exporta el perfil de columnas como CSV."""
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    profile = (record.get("report") or {}).get("profile") or {}
    columns = profile.get("column_profiles") or []
    if not columns:
        raise HTTPException(status_code=404, detail="Perfil no disponible")
    df = _flatten_profile(columns)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{dataset_id}_profile.csv"'},
    )


@app.get("/datasets/{dataset_id}/advisor.csv")
def download_advisor_csv(dataset_id: str, user_id: str = Query("anonymous")) -> Response:
    """Exporta las recomendaciones del asesor y métricas de clustering como CSV."""
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    advisor = (record.get("report") or {}).get("advisor") or record.get("advisor") or {}
    if not advisor:
        raise HTTPException(status_code=404, detail="Asesor no disponible")
    rows = []
    for key in ("strategy", "clustering_viable", "numeric_columns_count", "rows", "target_found", "rationale"):
        rows.append({"section": "summary", "key": key, "value": advisor.get(key)})
    for i, rec in enumerate(advisor.get("recommendations") or []):
        rows.append({"section": "recommendations", "key": f"rec_{i}", "value": rec})
    cr = advisor.get("clustering_results") or {}
    for k, v in cr.items():
        if k not in {"labels", "silhouette_scores"}:
            rows.append({"section": "clustering", "key": k, "value": v})
    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{dataset_id}_advisor.csv"'},
    )


@app.get("/datasets/{dataset_id}/modeling.csv")
def download_modeling_csv(dataset_id: str, user_id: str = Query("anonymous")) -> Response:
    """Exporta métricas de modelos e importancias agregadas como CSV."""
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    modeling = (record.get("report") or {}).get("modeling") or {}
    if not modeling or modeling.get("status") != "compared":
        raise HTTPException(status_code=404, detail="Modelado no disponible o no comparado")
    rows = []
    rows.append({
        "section": "summary",
        "name": modeling.get("winner"),
        "metric": "lift_vs_baseline",
        "value": modeling.get("lift_vs_baseline"),
    })
    rows.append({
        "section": "summary",
        "name": "",
        "metric": "primary_metric",
        "value": modeling.get("primary_metric"),
    })
    for model in modeling.get("models") or []:
        name = model.get("name")
        for metric, val in (model.get("metrics") or {}).items():
            rows.append({"section": "models", "name": name, "metric": metric, "value": val})
    for item in modeling.get("aggregated_importances") or []:
        feat = item.get("feature")
        rows.append({
            "section": "importances",
            "name": feat,
            "metric": "max_importance",
            "value": item.get("max_importance"),
        })
        rows.append({
            "section": "importances",
            "name": feat,
            "metric": "mean_importance",
            "value": item.get("mean_importance"),
        })
    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{dataset_id}_modeling.csv"'},
    )


def _apply_overrides(plan: list[dict[str, Any]], overrides: list[PlanOverride]) -> list[dict[str, Any]]:
    """Aplica sobrescrituras de parámetros sobre una copia del plan.

    Identifica cada paso por índice (si se proporciona) o por coincidencia
    de columna y acción. Fusiona los params nuevos con los existentes.
    Lanza HTTPException 400 si algún override no encuentra paso coincidente.
    """
    modified = [dict(step) for step in plan]
    for ov in overrides:
        matched = False
        if ov.index is not None:
            if 0 <= ov.index < len(modified):
                step = modified[ov.index]
                if ov.params:
                    existing = step.get("params") or {}
                    step["params"] = {**existing, **ov.params}
                matched = True
        else:
            for step in modified:
                col_ok = ov.column is None or step.get("column") == ov.column
                act_ok = ov.action is None or step.get("action") == ov.action
                if col_ok and act_ok:
                    if ov.params:
                        existing = step.get("params") or {}
                        step["params"] = {**existing, **ov.params}
                    matched = True
                    break
        if not matched:
            raise HTTPException(
                status_code=400,
                detail=f"No se encontró paso del plan para el override (index={ov.index}, column={ov.column}, action={ov.action})",
            )
    return modified


@app.post("/datasets/{dataset_id}/apply")
def apply_cleaning_plan(
    dataset_id: str,
    user_id: str = Query("anonymous"),
    body: ApplyRequest | None = Body(None),
) -> dict[str, Any]:
    """Aplica el plan de limpieza almacenado, con soporte opcional de sobrescrituras de parámetros.

    El cuerpo JSON puede incluir una lista de overrides que modifican los params
    de pasos identificados por índice o por columna/acción. El plan efectivo
    utilizado queda registrado en el informe bajo applied.plan.
    """
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")

    try:
        df = store.load_original(user_id, dataset_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Datos originales no disponibles") from exc

    plan = record.get("report", {}).get("plan") or []
    if body and body.overrides:
        plan = _apply_overrides(plan, body.overrides)
    cleaned = apply_plan(df, plan)

    after_report, _ = analyze_frame(cleaned, source=record["filename"])
    record["applied"] = True
    record["report"]["applied"] = {
        "profile": after_report["profile"],
        "issues": after_report["issues"],
        "summary": after_report["summary"],
        "plan": plan,
    }
    store.update(user_id, dataset_id, record, cleaned=cleaned)

    return {
        "dataset_id": dataset_id,
        "applied": True,
        "rows_after": len(cleaned),
        "columns_after": len(cleaned.columns),
        "overrides_applied": bool(body and body.overrides),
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


def _load_dataframe(user_id: str, dataset_id: str) -> pd.DataFrame:
    """Carga el DataFrame original del dataset o lanza 404."""
    try:
        return store.load_original(user_id, dataset_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Datos originales no disponibles") from exc


@app.get("/datasets/{dataset_id}/rules")
def get_suggested_rules(dataset_id: str, user_id: str = Query("anonymous")) -> list[dict[str, Any]]:
    """Sugiere reglas de calidad basadas en los nombres de columnas y sus tipos inferidos."""
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    df = _load_dataframe(user_id, dataset_id)
    return suggest_rules(df)


@app.post("/datasets/{dataset_id}/validate")
def validate_dataset(
    dataset_id: str,
    user_id: str = Query("anonymous"),
    body: ValidateRequest | None = Body(None),
) -> dict[str, Any]:
    """Evalúa reglas de calidad (sugeridas o personalizadas) y devuelve la evaluación multidimensional.

    Incluye dimensiones de completitud, unicidad, consistencia, validez, integridad y coherencia,
    junto con el score global, el estado de readiness y las listas de blockers y warnings.
    """
    record = store.get(user_id, dataset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset no encontrado")
    df = _load_dataframe(user_id, dataset_id)
    if body and body.rules:
        rules = [rule.model_dump(exclude_none=True) for rule in body.rules]
    else:
        rules = suggest_rules(df)
    return assess_quality(df, rules)
