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


@app.post("/datasets", status_code=201, tags=["Datasets"], summary="Cargar y analizar un dataset", dependencies=[Depends(require_api_key)])
async def upload_dataset(
    file: UploadFile = File(..., description="Archivo tabular (CSV, Excel o Parquet)."),
    target: str | None = Query(None, description="Nombre de la columna objetivo. Si se omite, se infiere."),
    bootstrap_resamples: int = Query(20, ge=1, le=100, description="Número de remuestreos bootstrap para el asesor."),
    user_id: str = Depends(get_user_id),
) -> dict[str, Any]:
    """Carga un dataset, ejecuta el análisis completo (perfil, calidad, plan, modelos, asesor) y lo persiste.

    Retorna el identificador del dataset y un resumen del informe.
    """
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Archivo vacío.")
    try:
        tmp = Path("/tmp") / (file.filename or "upload.csv")
        tmp.write_bytes(content)
        df = load_dataframe(str(tmp))
        tmp.unlink(missing_ok=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"No se pudo cargar el archivo: {exc}") from exc

    report, _ = analyze_frame(
        df,
        source=file.filename or "upload",
        bootstrap_resamples=bootstrap_resamples,
        target=target,
    )
    record = store.create(user_id, file.filename or "upload.csv", df, report, content)
    html = render_report_html(record)
    store.persist_html_report(user_id, record["dataset_id"], html)
    return {
        "dataset_id": record["dataset_id"],
        "summary": record["summary"],
        "advisor": report.get("advisor"),
    }


@app.get("/datasets/{dataset_id}", tags=["Datasets"], summary="Obtener informe de un dataset", dependencies=[Depends(require_api_key)])
def get_dataset(dataset_id: str, user_id: str = Depends(get_user_id)) -> dict[str, Any]:
    """Recupera el registro completo del dataset, incluyendo el informe de análisis."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    return record


@app.post(
    "/datasets/{dataset_id}/apply",
    tags=["Datasets"],
    summary="Aplicar plan de limpieza con sobrescrituras opcionales",
    description=(
        "Aplica explícitamente el plan de limpieza almacenado en el informe del dataset. "
        "Opcionalmente sobrescribe selectivamente estrategias de limpieza reconstruyendo el plan "
        "sobre los datos originales antes de aplicarlo. Los parámetros de sobrescritura pueden combinarse "
        "libremente en una sola llamada (ej.: impute_numeric=median, scale_numeric=true, encode_categorical=onehot, "
        "onehot_drop_first=true, drop_low_variance_threshold=0.01). Parámetros documentados: "
        "imputación numérica/categórica, valor constante, multiplicador IQR, escalado numérico, "
        "codificación categórica (onehot/ordinal), drop_first para one-hot, umbral de baja varianza "
        "y umbral de alta correlación. Genera y persiste cleaned.csv. Actualiza applied=True. "
        "Calcula y almacena métricas de impacto (comparación antes/después) en el informe."
    ),
    dependencies=[Depends(require_api_key)],
)
def apply_cleaning_plan(
    dataset_id: str,
    user_id: str = Depends(get_user_id),
    impute_numeric: Literal["median", "mean", "mode", "constant"] | None = Query(
        None, description="Sobrescribe la estrategia de imputación por defecto para columnas numéricas. Valores: median, mean, mode, constant."
    ),
    impute_categorical: Literal["mode", "median", "mean", "constant"] | None = Query(
        None, description="Sobrescribe la estrategia de imputación por defecto para columnas categóricas. Valores: mode, median, mean, constant."
    ),
    impute_constant_value: str | None = Query(
        None, description="Valor constante a usar cuando la estrategia de imputación es 'constant' (aplica a numérico o categórico según corresponda)."
    ),
    clip_outliers_iqr_multiplier: float | None = Query(
        None, ge=0.0, description="Multiplicador IQR para clipping de outliers. <=0 desactiva el clipping. Si se omite, se usa el valor del plan original (por defecto 1.5)."
    ),
    scale_numeric: bool | None = Query(
        None, description="Sobrescribe si se aplica estandarización numérica (z-score) en el plan reconstruido. True activa, False desactiva."
    ),
    encode_categorical: Literal["onehot", "ordinal"] | None = Query(
        None, description="Sobrescribe la codificación de columnas categóricas: 'onehot' (variables dummy) u 'ordinal' (por frecuencia)."
    ),
    onehot_drop_first: bool | None = Query(
        None, description="Si encode_categorical='onehot', indica si se omite la primera categoría (evita multicolinealidad). Por defecto False."
    ),
    drop_low_variance_threshold: float | None = Query(
        None, ge=0.0, description="Umbral de desviación estándar para excluir columnas numéricas de baja varianza. None o 0 desactiva la exclusión."
    ),
    drop_high_correlation_threshold: float | None = Query(
        None, ge=0.0, le=1.0, description="Umbral de correlación absoluta (Pearson) para excluir una de cada par altamente correlacionado. None desactiva. Rango (0, 1)."
    ),
) -> dict[str, Any]:
    """Aplica explícitamente el plan de limpieza almacenado en el informe del dataset.

    Opcionalmente sobrescribe selectivamente estrategias de limpieza (imputación, multiplicador IQR,
    escalado numérico, codificación categórica, umbrales de baja varianza y alta correlación)
    reconstruyendo el plan sobre los datos originales antes de aplicarlo.
    Genera y persiste el archivo cleaned.csv (y cleaned.parquet si es posible).
    Calcula métricas de impacto comparando perfil e issues antes y después.
    Actualiza el registro marcando applied=True.
    Todos los parámetros de sobrescritura están documentados en OpenAPI con descripciones precisas y restricciones.
    Los parámetros pueden combinarse en una sola solicitud.
    """
    from dataclean.plan import build_cleaning_plan

    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")

    try:
        original_df = store.load_original(user_id, dataset_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Datos originales no encontrados.") from None

    report = record.get("report") or {}
    original_plan = report.get("plan") or []
    if not original_plan and not any([impute_numeric, impute_categorical, clip_outliers_iqr_multiplier is not None]):
        raise HTTPException(status_code=400, detail="No hay plan de limpieza disponible en el informe.")

    overrides = {
        "impute_numeric": impute_numeric,
        "impute_categorical": impute_categorical,
        "impute_constant_value": impute_constant_value,
        "clip_outliers_iqr_multiplier": clip_outliers_iqr_multiplier,
        "scale_numeric": scale_numeric,
        "encode_categorical": encode_categorical,
        "onehot_drop_first": onehot_drop_first,
        "drop_low_variance_threshold": drop_low_variance_threshold,
        "drop_high_correlation_threshold": drop_high_correlation_threshold,
    }
    has_overrides = any(v is not None for v in overrides.values())

    if has_overrides:
        strategies: dict[str, Any] = {}
        if impute_numeric:
            strategies["__numeric__"] = impute_numeric
        if impute_categorical:
            strategies["__categorical__"] = impute_categorical
        if impute_constant_value is not None:
            if impute_numeric == "constant":
                strategies["__numeric__"] = {"strategy": "constant", "value": impute_constant_value}
            if impute_categorical == "constant":
                strategies["__categorical__"] = {"strategy": "constant", "value": impute_constant_value}

        target_col = report.get("target", {}).get("column")
        multiplier = clip_outliers_iqr_multiplier if clip_outliers_iqr_multiplier is not None else 1.5

        plan = build_cleaning_plan(
            original_df,
            imputation_strategies=strategies or None,
            target=target_col,
            clip_outliers_iqr_multiplier=multiplier,
            scale_numeric=scale_numeric if scale_numeric is not None else False,
            encode_categorical=encode_categorical,
            onehot_drop_first=onehot_drop_first if onehot_drop_first is not None else False,
            drop_low_variance_threshold=drop_low_variance_threshold,
            drop_high_correlation_threshold=drop_high_correlation_threshold,
        )
        report["plan"] = plan
        report["plan_overrides"] = {k: v for k, v in overrides.items() if v is not None}
        record["report"] = report
    else:
        plan = original_plan

    if not plan:
        raise HTTPException(status_code=400, detail="No se pudo generar un plan de limpieza con los parámetros proporcionados.")

    cleaned = apply_plan(original_df, plan)

    # Calcular métricas de impacto
    before_profile = profile_dataframe(original_df)
    after_profile = profile_dataframe(cleaned)
    before_issues = detect_issues(original_df)
    after_issues = detect_issues(cleaned)

    before_summary = {
        "rows": before_profile["rows"],
        "columns": before_profile["columns"],
        "duplicate_rows": before_profile["duplicate_rows"],
        "issue_count": len(before_issues),
        "high_or_critical": sum(1 for i in before_issues if i.get("severity") in {"high", "critical"}),
    }
    after_summary = {
        "rows": after_profile["rows"],
        "columns": after_profile["columns"],
        "duplicate_rows": after_profile["duplicate_rows"],
        "issue_count": len(after_issues),
        "high_or_critical": sum(1 for i in after_issues if i.get("severity") in {"high", "critical"}),
    }
    impact = {
        "before": before_summary,
        "after": after_summary,
        "delta": quality_delta(before_summary, after_summary),
    }
    report["impact"] = impact

    # Historial de impactos para comparaciones sucesivas
    history = report.get("impact_history") or []
    history_entry = {
        "applied_at": datetime.now(timezone.utc).isoformat(),
        "overrides": {k: v for k, v in overrides.items() if v is not None},
        "impact": impact,
        "plan_steps": len(plan),
    }
    history.append(history_entry)
    report["impact_history"] = history
    record["report"] = report

    record["applied"] = True
    store.update(user_id, dataset_id, record, cleaned=cleaned)

    return {
        "dataset_id": dataset_id,
        "applied": True,
        "rows_before": len(original_df),
        "rows_after": len(cleaned),
        "columns_after": len(cleaned.columns),
        "plan_steps": len(plan),
        "overrides_applied": has_overrides,
        "impact": report["impact"],
        "message": "Plan de limpieza aplicado y datos limpios persistidos." + (" (con sobrescrituras)" if has_overrides else ""),
    }


@app.post(
    "/datasets/{dataset_id}/reanalyze",
    tags=["Datasets"],
    summary="Reanalizar dataset con parámetros opcionales",
    description=(
        "Reejecuta el análisis completo sobre los datos limpios (si existen y se solicita) o los originales. "
        "Permite especificar columna objetivo y número de remuestreos bootstrap. Actualiza el informe persistido. "
        "Preserva las métricas de impacto de la limpieza previamente calculadas, si existen. "
        "Opcionalmente recalcula dinámicamente las métricas after y delta cuando se reanaliza sobre datos limpios. "
        "Opcionalmente ejecuta validación de esquema con reglas sugeridas automáticamente o personalizadas (custom_rules) y evaluación de calidad multidimensional. "
        "Cuando se ejecuta validación, registra la evaluación en el historial de validaciones de esquema."
    ),
    dependencies=[Depends(require_api_key)],
)
def reanalyze_dataset(
    dataset_id: str,
    user_id: str = Depends(get_user_id),
    target: str | None = Query(None, description="Nombre de la columna objetivo. Si se omite, se infiere."),
    bootstrap_resamples: int = Query(20, ge=1, le=100, description="Número de remuestreos bootstrap para el asesor."),
    use_cleaned: bool = Query(False, description="Si es True y existen datos limpios, reanaliza sobre ellos; de lo contrario, sobre los originales."),
    recalculate_impact: bool = Query(False, description="Si es True, use_cleaned=True y existen métricas previas, recalcula after y delta sobre el DataFrame limpio actual preservando before."),
    validate_schema: bool = Query(False, description="Si es True, ejecuta validación de esquema con reglas sugeridas automáticamente y evalúa la calidad multidimensional del DataFrame analizado."),
    custom_rules: str | None = Query(None, description="JSON array de reglas personalizadas de validación. Si se proporciona, se usan para la evaluación de calidad (junto con validate_schema o de forma independiente). Formato: lista de objetos con kind, column y parámetros según el tipo."),
) -> dict[str, Any]:
    """Reejecuta el análisis completo y actualiza el informe del dataset."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")

    previous_report = record.get("report") or {}
    previous_impact = previous_report.get("impact")

    source = "original"
    try:
        if use_cleaned:
            folder = store.dataset_dir(user_id, dataset_id)
            cleaned_path = folder / "cleaned.csv"
            if cleaned_path.exists():
                df = pd.read_csv(cleaned_path)
                source = "cleaned"
            else:
                df = store.load_original(user_id, dataset_id)
        else:
            df = store.load_original(user_id, dataset_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Datos no encontrados para reanálisis.") from None

    report, _ = analyze_frame(
        df,
        source=record.get("filename") or "reanalysis",
        target=target,
        bootstrap_resamples=bootstrap_resamples,
    )
    if previous_impact is not None:
        if recalculate_impact and source == "cleaned":
            # Recalcular after y delta sobre el DataFrame limpio actual
            after_profile = profile_dataframe(df)
            after_issues = detect_issues(df)
            after_summary = {
                "rows": after_profile["rows"],
                "columns": after_profile["columns"],
                "duplicate_rows": after_profile["duplicate_rows"],
                "issue_count": len(after_issues),
                "high_or_critical": sum(1 for i in after_issues if i.get("severity") in {"high", "critical"}),
            }
            before_summary = previous_impact.get("before", {})
            report["impact"] = {
                "before": before_summary,
                "after": after_summary,
                "delta": quality_delta(before_summary, after_summary),
                "recalculated": True,
            }
        else:
            report["impact"] = previous_impact
    if validate_schema or custom_rules:
        if custom_rules:
            try:
                rules = json.loads(custom_rules)
                if not isinstance(rules, list):
                    raise ValueError("custom_rules debe ser un array JSON")
            except Exception as exc:
                raise HTTPException(status_code=400, detail=f"custom_rules inválido: {exc}") from exc
            validation = assess_quality(df, rules)
            rules_source = "custom"
        else:
            rules = suggest_rules(df)
            validation = assess_quality(df, rules)
            rules_source = "suggested"
        report["validation"] = validation
        # Historial de validaciones
        history = report.get("validation_history") or []
        history_entry = {
            "validated_at": datetime.now(timezone.utc).isoformat(),
            "source": source,
            "rules_source": rules_source,
            "rules_count": len(rules),
            "validation": validation,
        }
        history.append(history_entry)
        report["validation_history"] = history
    record["report"] = report
    record["summary"] = report.get("summary", {})
    store.update(user_id, dataset_id, record)

    html = render_report_html(record)
    store.persist_html_report(user_id, dataset_id, html)

    return {
        "dataset_id": dataset_id,
        "summary": report.get("summary"),
        "advisor": report.get("advisor"),
        "source": source,
        "impact": report.get("impact"),
        "validation": report.get("validation"),
    }


@app.get(
    "/datasets/{dataset_id}/impact",
    tags=["Informes"],
    summary="Obtener métricas de impacto de la limpieza",
    dependencies=[Depends(require_api_key)],
)
def get_impact(dataset_id: str, user_id: str = Depends(get_user_id)) -> dict[str, Any]:
    """Devuelve las métricas de impacto almacenadas en el informe."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    impact = report.get("impact")
    if not impact:
        raise HTTPException(status_code=404, detail="Métricas de impacto no disponibles. Aplique el plan de limpieza primero.")
    return {"dataset_id": dataset_id, "impact": impact}


@app.get(
    "/datasets/{dataset_id}/impact.csv",
    tags=["Informes"],
    summary="Descargar métricas de impacto en CSV",
    dependencies=[Depends(require_api_key)],
)
def get_impact_csv(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Genera y descarga un CSV con las métricas de impacto."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    impact = report.get("impact")
    if not impact:
        raise HTTPException(status_code=404, detail="Métricas de impacto no disponibles. Aplique el plan de limpieza primero.")

    import csv
    from io import StringIO

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["phase", "metric", "value"])
    for phase in ["before", "after", "delta"]:
        data = impact.get(phase) or {}
        for metric, value in data.items():
            writer.writerow([phase, metric, value])

    from fastapi.responses import Response
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={dataset_id}_impact.csv"},
    )


@app.get(
    "/datasets/{dataset_id}/impact/history",
    tags=["Informes"],
    summary="Obtener historial de métricas de impacto",
    description=(
        "Devuelve el historial de métricas de impacto registradas en cada aplicación sucesiva "
        "del plan de limpieza. Cada entrada incluye timestamp, sobrescrituras aplicadas y el impacto correspondiente. "
        "Permite comparar el efecto de diferentes estrategias de limpieza sobre los mismos datos originales."
    ),
    dependencies=[Depends(require_api_key)],
)
def get_impact_history(dataset_id: str, user_id: str = Depends(get_user_id)) -> dict[str, Any]:
    """Recupera el historial de aplicaciones del plan y sus métricas de impacto."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    history = report.get("impact_history") or []
    if not history:
        raise HTTPException(
            status_code=404,
            detail="Historial de impacto no disponible. Aplique el plan de limpieza al menos una vez.",
        )
    return {
        "dataset_id": dataset_id,
        "count": len(history),
        "history": history,
    }


@app.get(
    "/datasets/{dataset_id}/impact/history.csv",
    tags=["Informes"],
    summary="Descargar historial de métricas de impacto en CSV",
    description=(
        "Exporta el historial completo de aplicaciones del plan de limpieza y sus métricas de impacto "
        "en formato CSV tabular. Cada fila representa una aplicación sucesiva, con métricas clave "
        "antes/después/delta aplanadas para facilitar comparaciones externas."
    ),
    dependencies=[Depends(require_api_key)],
)
def get_impact_history_csv(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Genera y descarga un CSV con el historial de métricas de impacto."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    history = report.get("impact_history") or []
    if not history:
        raise HTTPException(
            status_code=404,
            detail="Historial de impacto no disponible. Aplique el plan de limpieza al menos una vez.",
        )

    import csv
    from io import StringIO

    output = StringIO()
    writer = csv.writer(output)
    # Encabezados principales
    headers = [
        "index", "applied_at", "plan_steps", "overrides",
        "before_rows", "before_columns", "before_duplicate_rows", "before_issue_count", "before_high_or_critical",
        "after_rows", "after_columns", "after_duplicate_rows", "after_issue_count", "after_high_or_critical",
        "delta_rows", "delta_columns", "delta_duplicate_rows", "delta_issue_count", "delta_high_or_critical",
    ]
    writer.writerow(headers)

    for idx, entry in enumerate(history, start=1):
        impact = entry.get("impact") or {}
        before = impact.get("before") or {}
        after = impact.get("after") or {}
        delta = impact.get("delta") or {}
        overrides = entry.get("overrides") or {}
        overrides_str = "; ".join(f"{k}={v}" for k, v in overrides.items()) if overrides else ""
        row = [
            idx,
            entry.get("applied_at", ""),
            entry.get("plan_steps", ""),
            overrides_str,
            before.get("rows", ""),
            before.get("columns", ""),
            before.get("duplicate_rows", ""),
            before.get("issue_count", ""),
            before.get("high_or_critical", ""),
            after.get("rows", ""),
            after.get("columns", ""),
            after.get("duplicate_rows", ""),
            after.get("issue_count", ""),
            after.get("high_or_critical", ""),
            delta.get("rows", ""),
            delta.get("columns", ""),
            delta.get("duplicate_rows", ""),
            delta.get("issue_count", ""),
            delta.get("high_or_critical", ""),
        ]
        writer.writerow(row)

    from fastapi.responses import Response
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={dataset_id}_impact_history.csv"},
    )


@app.get(
    "/datasets/{dataset_id}/impact/history.html",
    tags=["Informes"],
    summary="Visualizar comparación de historial de impacto en HTML",
    description=(
        "Genera una página HTML simple con una tabla comparativa del historial de métricas de impacto. "
        "Facilita la revisión visual de cómo distintas aplicaciones sucesivas del plan afectaron "
        "las métricas de calidad (filas, issues, etc.)."
    ),
    dependencies=[Depends(require_api_key)],
    response_class=HTMLResponse,
)
def get_impact_history_html(dataset_id: str, user_id: str = Depends(get_user_id)) -> HTMLResponse:
    """Genera HTML con tabla comparativa del historial de impacto."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    history = report.get("impact_history") or []
    if not history:
        raise HTTPException(
            status_code=404,
            detail="Historial de impacto no disponible. Aplique el plan de limpieza al menos una vez.",
        )

    rows_html = []
    for idx, entry in enumerate(history, start=1):
        impact = entry.get("impact") or {}
        before = impact.get("before") or {}
        after = impact.get("after") or {}
        delta = impact.get("delta") or {}
        overrides = entry.get("overrides") or {}
        overrides_display = ", ".join(f"{k}={v}" for k, v in overrides.items()) if overrides else "ninguna"
        rows_html.append(f"""
        <tr>
            <td>{idx}</td>
            <td>{entry.get("applied_at", "")}</td>
            <td>{entry.get("plan_steps", "")}</td>
            <td>{overrides_display}</td>
            <td>{before.get("rows", "")} → {after.get("rows", "")} ({delta.get("rows", "")})</td>
            <td>{before.get("issue_count", "")} → {after.get("issue_count", "")} ({delta.get("issue_count", "")})</td>
            <td>{before.get("high_or_critical", "")} → {after.get("high_or_critical", "")} ({delta.get("high_or_critical", "")})</td>
        </tr>
        """)

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <title>Historial de impacto — {dataset_id}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f4f4f4; }}
        h1 {{ color: #333; }}
    </style>
</head>
<body>
    <h1>Comparación de historial de impacto</h1>
    <p>Dataset: <code>{dataset_id}</code> — {len(history)} aplicación(es) registrada(s).</p>
    <table>
        <thead>
            <tr>
                <th>#</th>
                <th>Aplicado en</th>
                <th>Pasos del plan</th>
                <th>Sobrescrituras</th>
                <th>Filas (antes → después)</th>
                <th>Issues (antes → después)</th>
                <th>Alta/Crítica (antes → después)</th>
            </tr>
        </thead>
        <tbody>
            {"".join(rows_html)}
        </tbody>
    </table>
</body>
</html>"""

    return HTMLResponse(content=html)


@app.get(
    "/datasets/{dataset_id}/validation/history",
    tags=["Informes"],
    summary="Obtener historial de validaciones de esquema",
    description=(
        "Devuelve el historial de validaciones de esquema ejecutadas en reanálisis sucesivos. "
        "Cada entrada incluye timestamp UTC, origen de los datos (original/cleaned), origen de las reglas "
        "(suggested/custom), número de reglas y el resultado completo de la evaluación de calidad. "
        "Permite consultar la evolución de la calidad del esquema a lo largo del tiempo."
    ),
    dependencies=[Depends(require_api_key)],
)
def get_validation_history(dataset_id: str, user_id: str = Depends(get_user_id)) -> dict[str, Any]:
    """Recupera el historial de validaciones de esquema registradas en reanálisis."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    history = report.get("validation_history") or []
    if not history:
        raise HTTPException(
            status_code=404,
            detail="Historial de validaciones no disponible. Ejecute reanálisis con validate_schema o custom_rules.",
        )
    return {
        "dataset_id": dataset_id,
        "count": len(history),
        "history": history,
    }


@app.get(
    "/datasets/{dataset_id}/validation/history.csv",
    tags=["Informes"],
    summary="Descargar historial de validaciones de esquema en CSV",
    description=(
        "Exporta el historial completo de validaciones de esquema en formato CSV tabular. "
        "Cada fila representa una validación sucesiva, con métricas clave (puntuación, readiness, "
        "número de reglas, origen) aplanadas para facilitar análisis externos y comparaciones temporales."
    ),
    dependencies=[Depends(require_api_key)],
)
def get_validation_history_csv(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Genera y descarga un CSV con el historial de validaciones de esquema."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    history = report.get("validation_history") or []
    if not history:
        raise HTTPException(
            status_code=404,
            detail="Historial de validaciones no disponible. Ejecute reanálisis con validate_schema o custom_rules.",
        )

    import csv
    from io import StringIO

    output = StringIO()
    writer = csv.writer(output)
    headers = [
        "index", "validated_at", "source", "rules_source", "rules_count",
        "score", "readiness", "readiness_label",
        "completitud", "unicidad", "consistencia", "validez", "integridad", "coherencia",
        "blockers_count", "warnings_count",
    ]
    writer.writerow(headers)

    for idx, entry in enumerate(history, start=1):
        validation = entry.get("validation") or {}
        dims = {d["key"]: d.get("score") for d in validation.get("dimensions") or []}
        row = [
            idx,
            entry.get("validated_at", ""),
            entry.get("source", ""),
            entry.get("rules_source", ""),
            entry.get("rules_count", ""),
            validation.get("score", ""),
            validation.get("readiness", ""),
            validation.get("readiness_label", ""),
            dims.get("completitud", ""),
            dims.get("unicidad", ""),
            dims.get("consistencia", ""),
            dims.get("validez", ""),
            dims.get("integridad", ""),
            dims.get("coherencia", ""),
            len(validation.get("blockers") or []),
            len(validation.get("warnings") or []),
        ]
        writer.writerow(row)

    from fastapi.responses import Response
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={dataset_id}_validation_history.csv"},
    )


@app.get(
    "/datasets/{dataset_id}/validation/history.html",
    tags=["Informes"],
    summary="Visualizar historial de validaciones de esquema en HTML",
    description=(
        "Genera una página HTML simple con una tabla comparativa del historial de validaciones de esquema. "
        "Facilita la revisión visual de la evolución de la puntuación de calidad, readiness y dimensiones "
        "entre reanálisis sucesivos."
    ),
    dependencies=[Depends(require_api_key)],
    response_class=HTMLResponse,
)
def get_validation_history_html(dataset_id: str, user_id: str = Depends(get_user_id)) -> HTMLResponse:
    """Genera HTML con tabla comparativa del historial de validaciones de esquema."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    history = report.get("validation_history") or []
    if not history:
        raise HTTPException(
            status_code=404,
            detail="Historial de validaciones no disponible. Ejecute reanálisis con validate_schema o custom_rules.",
        )

    rows_html = []
    for idx, entry in enumerate(history, start=1):
        validation = entry.get("validation") or {}
        dims = {d["key"]: d.get("score") for d in validation.get("dimensions") or []}
        rows_html.append(f"""
        <tr>
            <td>{idx}</td>
            <td>{entry.get("validated_at", "")}</td>
            <td>{entry.get("source", "")}</td>
            <td>{entry.get("rules_source", "")}</td>
            <td>{entry.get("rules_count", "")}</td>
            <td>{validation.get("score", "")}</td>
            <td>{validation.get("readiness", "")}</td>
            <td>{dims.get("completitud", "")}</td>
            <td>{dims.get("unicidad", "")}</td>
            <td>{dims.get("consistencia", "")}</td>
            <td>{dims.get("validez", "")}</td>
            <td>{dims.get("integridad", "")}</td>
            <td>{dims.get("coherencia", "")}</td>
        </tr>
        """)

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <title>Historial de validaciones — {dataset_id}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f4f4f4; }}
        h1 {{ color: #333; }}
    </style>
</head>
<body>
    <h1>Historial de validaciones de esquema</h1>
    <p>Dataset: <code>{dataset_id}</code> — {len(history)} validación(es) registrada(s).</p>
    <table>
        <thead>
            <tr>
                <th>#</th>
                <th>Validado en</th>
                <th>Origen datos</th>
                <th>Origen reglas</th>
                <th>Reglas</th>
                <th>Puntuación</th>
                <th>Readiness</th>
                <th>Completitud</th>
                <th>Unicidad</th>
                <th>Consistencia</th>
                <th>Validez</th>
                <th>Integridad</th>
                <th>Coherencia</th>
            </tr>
        </thead>
        <tbody>
            {"".join(rows_html)}
        </tbody>
    </table>
</body>
</html>"""

    return HTMLResponse(content=html)



@app.get(
    "/datasets/{dataset_id}/issues.csv",
    tags=["Informes"],
    summary="Exportar issues de calidad en CSV",
    dependencies=[Depends(require_api_key)],
)
def get_issues_csv(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Genera y descarga un CSV con los issues de calidad detectados en el dataset."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    issues = report.get("issues") or []
    if not issues:
        raise HTTPException(status_code=404, detail="No se detectaron issues de calidad en el dataset.")

    import csv
    from io import StringIO

    output = StringIO()
    writer = csv.writer(output)
    # Encabezados principales; campos adicionales se serializan como JSON si existen
    headers = ["index", "code", "severity", "column", "message", "recommendation", "extra"]
    writer.writerow(headers)

    for idx, issue in enumerate(issues, start=1):
        extra = {k: v for k, v in issue.items() if k not in {"code", "severity", "column", "message", "recommendation"}}
        extra_str = json.dumps(extra, ensure_ascii=False) if extra else ""
        row = [
            idx,
            issue.get("code", ""),
            issue.get("severity", ""),
            issue.get("column", ""),
            issue.get("message", ""),
            issue.get("recommendation", ""),
            extra_str,
        ]
        writer.writerow(row)

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={dataset_id}_issues.csv"},
    )


@app.get(
    "/datasets/{dataset_id}/issues.html",
    tags=["Informes"],
    summary="Visualización HTML de issues de calidad",
    response_class=HTMLResponse,
    dependencies=[Depends(require_api_key)],
)
def get_issues_html(dataset_id: str, user_id: str = Depends(get_user_id)) -> HTMLResponse:
    """Genera una tabla HTML autocontenida con los issues de calidad detectados."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    issues = report.get("issues") or []
    if not issues:
        raise HTTPException(status_code=404, detail="No se detectaron issues de calidad en el dataset.")

    rows_html = ""
    for idx, issue in enumerate(issues, start=1):
        sev = issue.get("severity", "")
        color = {"critical": "#dc3545", "high": "#fd7e14", "medium": "#ffc107", "low": "#6c757d"}.get(sev, "#212529")
        rows_html += f"""
        <tr>
            <td>{idx}</td>
            <td>{issue.get("code", "")}</td>
            <td style="color:{color};font-weight:bold">{sev}</td>
            <td>{issue.get("column") or "—"}</td>
            <td>{issue.get("message", "")}</td>
            <td>{issue.get("recommendation", "")}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <title>Issues de calidad — {dataset_id}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; vertical-align: top; }}
        th {{ background: #f8f9fa; }}
        h1 {{ color: #212529; }}
    </style>
</head>
<body>
    <h1>Issues de calidad detectados</h1>
    <p>Dataset: <code>{dataset_id}</code> — Total: {len(issues)}</p>
    <table>
        <thead>
            <tr><th>#</th><th>Código</th><th>Severidad</th><th>Columna</th><th>Mensaje</th><th>Recomendación</th></tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
</body>
</html>"""

    return HTMLResponse(content=html)


@app.get(
    "/datasets/{dataset_id}/plan.csv",
    tags=["Informes"],
    summary="Exportar plan de limpieza en CSV",
    dependencies=[Depends(require_api_key)],
)
def get_plan_csv(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Genera y descarga un CSV con los pasos del plan de limpieza."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    plan = report.get("plan") or []
    if not plan:
        raise HTTPException(status_code=404, detail="No hay plan de limpieza disponible en el informe.")

    import csv
    from io import StringIO

    output = StringIO()
    writer = csv.writer(output)
    headers = ["index", "column", "action", "justification", "params"]
    writer.writerow(headers)

    for idx, step in enumerate(plan, start=1):
        params = step.get("params") or {}
        params_str = json.dumps(params, ensure_ascii=False) if params else ""
        row = [
            idx,
            step.get("column") or "",
            step.get("action", ""),
            step.get("justification", ""),
            params_str,
        ]
        writer.writerow(row)

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={dataset_id}_plan.csv"},
    )


@app.get(
    "/datasets/{dataset_id}/plan.html",
    tags=["Informes"],
    summary="Visualización HTML del plan de limpieza",
    response_class=HTMLResponse,
    dependencies=[Depends(require_api_key)],
)
def get_plan_html(dataset_id: str, user_id: str = Depends(get_user_id)) -> HTMLResponse:
    """Genera una tabla HTML autocontenida con los pasos del plan de limpieza."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    plan = report.get("plan") or []
    if not plan:
        raise HTTPException(status_code=404, detail="No hay plan de limpieza disponible en el informe.")

    rows_html = ""
    for idx, step in enumerate(plan, start=1):
        params = step.get("params") or {}
        params_str = json.dumps(params, ensure_ascii=False, indent=2) if params else ""
        rows_html += f"""
        <tr>
            <td>{idx}</td>
            <td>{step.get("column") or "—"}</td>
            <td><code>{step.get("action", "")}</code></td>
            <td>{step.get("justification", "")}</td>
            <td><pre style="margin:0; font-size:0.85em; white-space:pre-wrap;">{params_str}</pre></td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <title>Plan de limpieza — {dataset_id}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; vertical-align: top; }}
        th {{ background: #f8f9fa; }}
        h1 {{ color: #212529; }}
        code {{ background: #f1f3f5; padding: 2px 4px; border-radius: 3px; }}
    </style>
</head>
<body>
    <h1>Plan de limpieza</h1>
    <p>Dataset: <code>{dataset_id}</code> — Pasos: {len(plan)}</p>
    <table>
        <thead>
            <tr><th>#</th><th>Columna</th><th>Acción</th><th>Justificación</th><th>Parámetros</th></tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
</body>
</html>"""

    return HTMLResponse(content=html)


@app.get(
    "/datasets/{dataset_id}/advisor.csv",
    tags=["Informes"],
    summary="Exportar recomendaciones del asesor de modelado en CSV",
    dependencies=[Depends(require_api_key)],
)
def get_advisor_csv(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Genera y descarga un CSV con las recomendaciones y métricas clave del asesor."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    advisor = report.get("advisor") or {}
    if not advisor:
        raise HTTPException(status_code=404, detail="No hay resultados del asesor disponibles en el informe.")

    import csv
    from io import StringIO

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["key", "value"])

    for key in ["strategy", "clustering_viable", "numeric_columns_count", "rows", "target_found", "rationale"]:
        if key in advisor:
            writer.writerow([key, advisor[key]])

    recs = advisor.get("recommendations") or []
    for i, rec in enumerate(recs, 1):
        writer.writerow([f"recommendation_{i}", rec])

    cr = advisor.get("clustering_results") or {}
    if isinstance(cr, dict):
        for k, v in cr.items():
            if k == "labels":
                continue
            writer.writerow([f"clustering_{k}", v])

    csv_content = output.getvalue()
    from fastapi.responses import Response
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={dataset_id}_advisor.csv"},
    )


@app.get(
    "/datasets/{dataset_id}/advisor.html",
    tags=["Informes"],
    summary="Visualización HTML de las recomendaciones del asesor de modelado",
    dependencies=[Depends(require_api_key)],
)
def get_advisor_html(dataset_id: str, user_id: str = Depends(get_user_id)) -> HTMLResponse:
    """Genera una página HTML con las recomendaciones y métricas del asesor."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    advisor = report.get("advisor") or {}
    if not advisor:
        raise HTTPException(status_code=404, detail="No hay resultados del asesor disponibles en el informe.")

    strategy = advisor.get("strategy", "—")
    rationale = advisor.get("rationale", "")
    recs = advisor.get("recommendations") or []
    recs_html = "".join(f"<li>{r}</li>" for r in recs) or "<li>Ninguna</li>"

    cr = advisor.get("clustering_results") or {}
    cr_rows = ""
    if isinstance(cr, dict):
        for k, v in cr.items():
            if k == "labels":
                continue
            cr_rows += f"<tr><td>{k}</td><td>{v}</td></tr>"

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <title>Asesor de modelado — {dataset_id}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 1rem; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background: #f8f9fa; }}
        h1, h2 {{ color: #212529; }}
        ul {{ line-height: 1.6; }}
    </style>
</head>
<body>
    <h1>Asesor de estrategias de modelado</h1>
    <p>Dataset: <code>{dataset_id}</code></p>
    <h2>Estrategia: {strategy}</h2>
    <p>{rationale}</p>
    <h2>Recomendaciones</h2>
    <ul>{recs_html}</ul>
    {"<h2>Resultados de clustering</h2><table><thead><tr><th>Métrica</th><th>Valor</th></tr></thead><tbody>" + cr_rows + "</tbody></table>" if cr_rows else ""}
</body>
</html>"""

    return HTMLResponse(content=html)


@app.get(
    "/datasets/{dataset_id}/profile.csv",
    tags=["Informes"],
    summary="Exportar perfil de columnas en CSV",
    dependencies=[Depends(require_api_key)],
)
def get_profile_csv(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Genera y descarga un CSV con el perfil estadístico de cada columna."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    profile = report.get("profile") or {}
    columns = profile.get("column_profiles") or []
    if not columns:
        raise HTTPException(status_code=404, detail="No hay perfil de columnas disponible en el informe.")

    import csv
    from io import StringIO

    output = StringIO()
    writer = csv.writer(output)
    headers = [
        "name", "dtype", "kind", "missing", "missing_pct", "unique", "unique_pct",
        "min", "max", "mean", "median", "std",
    ]
    writer.writerow(headers)

    for col in columns:
        numeric = col.get("numeric") or {}
        row = [
            col.get("name", ""),
            col.get("dtype", ""),
            col.get("kind", ""),
            col.get("missing", 0),
            col.get("missing_pct", 0.0),
            col.get("unique", 0),
            col.get("unique_pct", 0.0),
            numeric.get("min", ""),
            numeric.get("max", ""),
            numeric.get("mean", ""),
            numeric.get("median", ""),
            numeric.get("std", ""),
        ]
        writer.writerow(row)

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={dataset_id}_profile.csv"},
    )


@app.get(
    "/datasets/{dataset_id}/profile.html",
    tags=["Informes"],
    summary="Visualización HTML del perfil de columnas",
    dependencies=[Depends(require_api_key)],
)
def get_profile_html(dataset_id: str, user_id: str = Depends(get_user_id)) -> HTMLResponse:
    """Genera una página HTML con el perfil estadístico de las columnas."""
    record = store.get(user_id, dataset_id)
    if not record:
        raise HTTPException(status_code=404, detail="Dataset no encontrado.")
    report = record.get("report") or {}
    profile = report.get("profile") or {}
    columns = profile.get("column_profiles") or []
    if not columns:
        raise HTTPException(status_code=404, detail="No hay perfil de columnas disponible en el informe.")

    rows_html = ""
    for col in columns:
        numeric = col.get("numeric") or {}
        rows_html += f"""
        <tr>
            <td>{col.get("name", "")}</td>
            <td>{col.get("dtype", "")}</td>
            <td>{col.get("kind", "")}</td>
            <td>{col.get("missing", 0)}</td>
            <td>{col.get("missing_pct", 0.0)}</td>
            <td>{col.get("unique", 0)}</td>
            <td>{col.get("unique_pct", 0.0)}</td>
            <td>{numeric.get("min", "—")}</td>
            <td>{numeric.get("max", "—")}</td>
            <td>{numeric.get("mean", "—")}</td>
            <td>{numeric.get("median", "—")}</td>
            <td>{numeric.get("std", "—")}</td>
        </tr>"""

    summary = (
        f"Filas: {profile.get('rows', 0)} · Columnas: {profile.get('columns', 0)} · "
        f"Duplicados: {profile.get('duplicate_rows', 0)} · Memoria: {profile.get('memory_bytes', 0)} bytes"
    )

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <title>Perfil de columnas — {dataset_id}</title>
    <style>
        body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; vertical-align: top; }}
        th {{ background: #f8f9fa; }}
        h1 {{ color: #212529; }}
        .summary {{ color: #6c757d; margin-bottom: 1rem; }}
    </style>
</head>
<body>
    <h1>Perfil estadístico de columnas</h1>
    <p>Dataset: <code>{dataset_id}</code></p>
    <p class="summary">{summary}</p>
    <table>
        <thead>
            <tr>
                <th>Nombre</th><th>Tipo</th><th>Clase</th>
                <th>Faltantes</th><th>% Faltantes</th><th>Únicos</th><th>% Únicos</th>
                <th>Mín</th><th>Máx</th><th>Media</th><th>Mediana</th><th>Desv. Est.</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
</body>
</html>"""

    return HTMLResponse(content=html)


@app.get(
    "/datasets/{dataset_id}/report.html",
    tags=["Informes"],
    summary="Obtener informe HTML",
    response_class=HTMLResponse,
    dependencies=[Depends(require_api_key)],
)
def get_report_html(dataset_id: str, user_id: str = Depends(get_user_id)) -> HTMLResponse:
    """Sirve el informe HTML autocontenido persistido."""
    folder = store.dataset_dir(user_id, dataset_id)
    html_path = folder / "report.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="Informe HTML no encontrado.")
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.get(
    "/datasets/{dataset_id}/report.html/download",
    tags=["Informes"],
    summary="Descargar informe HTML",
    dependencies=[Depends(require_api_key)],
)
def download_report_html(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Descarga el informe HTML como archivo."""
    folder = store.dataset_dir(user_id, dataset_id)
    html_path = folder / "report.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="Informe HTML no encontrado.")
    return FileResponse(
        path=html_path,
        filename=f"{dataset_id}_report.html",
        media_type="text/html",
    )


@app.get(
    "/datasets/{dataset_id}/cleaned.csv",
    tags=["Informes"],
    summary="Descargar datos limpios",
    dependencies=[Depends(require_api_key)],
)
def download_cleaned(dataset_id: str, user_id: str = Depends(get_user_id)):
    """Descarga el archivo cleaned.csv si el plan de limpieza fue aplicado."""
    folder = store.dataset_dir(user_id, dataset_id)
    cleaned_path = folder / "cleaned.csv"
    if not cleaned_path.exists():
        raise HTTPException(status_code=404, detail="Datos limpios no disponibles. Aplique el plan primero.")
    return FileResponse(
        path=cleaned_path,
        filename=f"{dataset_id}_cleaned.csv",
        media_type="text/csv",
    )
