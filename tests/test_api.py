"""Pruebas de integración para la API REST."""

from __future__ import annotations

import io

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from dataclean.api import app, store


@pytest.fixture
def client() -> TestClient:
    # Usar un directorio temporal para el store en pruebas
    import tempfile
    from pathlib import Path

    tmp = Path(tempfile.mkdtemp())
    store.root = tmp
    store.root.mkdir(parents=True, exist_ok=True)
    return TestClient(app)


def _csv_bytes(df: pd.DataFrame) -> bytes:
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def test_upload_and_list(client: TestClient) -> None:
    df = pd.DataFrame({"a": [1, 2, None], "b": ["x", "y", "x"], "target": [0, 1, 0]})
    files = {"file": ("sample.csv", _csv_bytes(df), "text/csv")}
    resp = client.post("/datasets?user_id=tester", files=files)
    assert resp.status_code == 200
    data = resp.json()
    assert "dataset_id" in data
    assert data["filename"] == "sample.csv"
    assert data["summary"]["issue_count"] >= 0

    list_resp = client.get("/datasets?user_id=tester")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["dataset_id"] == data["dataset_id"]


def test_get_report_html(client: TestClient) -> None:
    df = pd.DataFrame({"num": [1.0, 2.0, 3.0], "cat": ["a", "b", "a"]})
    files = {"file": ("data.csv", _csv_bytes(df), "text/csv")}
    upload = client.post("/datasets?user_id=htmluser", files=files)
    ds_id = upload.json()["dataset_id"]

    html_resp = client.get(f"/datasets/{ds_id}/report.html?user_id=htmluser")
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers["content-type"]
    assert "Informe de limpieza" in html_resp.text
    assert ds_id in html_resp.text


def test_export_csvs(client: TestClient) -> None:
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, 4.0],
        "cat": ["a", "b", "a", "b"],
        "target": [0, 1, 0, 1],
    })
    files = {"file": ("export.csv", _csv_bytes(df), "text/csv")}
    upload = client.post("/datasets?user_id=exportuser", files=files)
    ds_id = upload.json()["dataset_id"]

    # Profile
    profile_resp = client.get(f"/datasets/{ds_id}/profile.csv?user_id=exportuser")
    assert profile_resp.status_code == 200
    assert "text/csv" in profile_resp.headers["content-type"]
    profile_df = pd.read_csv(io.BytesIO(profile_resp.content))
    assert "name" in profile_df.columns
    assert len(profile_df) == 3

    # Advisor
    advisor_resp = client.get(f"/datasets/{ds_id}/advisor.csv?user_id=exportuser")
    assert advisor_resp.status_code == 200
    assert "text/csv" in advisor_resp.headers["content-type"]
    advisor_df = pd.read_csv(io.BytesIO(advisor_resp.content))
    assert "section" in advisor_df.columns
    assert "recommendations" in advisor_df["section"].values or len(advisor_df) > 0

    # Modeling
    modeling_resp = client.get(f"/datasets/{ds_id}/modeling.csv?user_id=exportuser")
    assert modeling_resp.status_code == 200
    assert "text/csv" in modeling_resp.headers["content-type"]
    modeling_df = pd.read_csv(io.BytesIO(modeling_resp.content))
    assert "section" in modeling_df.columns
    assert "models" in modeling_df["section"].values or "summary" in modeling_df["section"].values


def test_apply_and_download(client: TestClient) -> None:
    df = pd.DataFrame({"x": [1, 1, 2, None], "y": ["p", "p", "q", "q"]})
    files = {"file": ("dup.csv", _csv_bytes(df), "text/csv")}
    upload = client.post("/datasets?user_id=applyuser", files=files)
    ds_id = upload.json()["dataset_id"]

    apply_resp = client.post(f"/datasets/{ds_id}/apply?user_id=applyuser")
    assert apply_resp.status_code == 200
    assert apply_resp.json()["applied"] is True

    csv_resp = client.get(f"/datasets/{ds_id}/cleaned.csv?user_id=applyuser")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    cleaned = pd.read_csv(io.BytesIO(csv_resp.content))
    assert len(cleaned) <= len(df)


def test_apply_with_overrides(client: TestClient) -> None:
    # Dataset con outliers numéricos que generan un paso de clip_outliers
    df = pd.DataFrame({
        "value": [1.0, 2.0, 3.0, 4.0, 5.0, 100.0],  # 100 es outlier fuerte
        "cat": ["a", "b", "a", "b", "a", "b"],
    })
    files = {"file": ("outliers.csv", _csv_bytes(df), "text/csv")}
    upload = client.post("/datasets?user_id=overrideuser", files=files)
    assert upload.status_code == 200
    ds_id = upload.json()["dataset_id"]

    # Obtener el plan para identificar el índice del clip
    record = client.get(f"/datasets/{ds_id}?user_id=overrideuser").json()
    plan = record["report"]["plan"]
    clip_idx = next(
        (i for i, step in enumerate(plan) if step.get("action") == "clip_outliers"),
        None,
    )
    assert clip_idx is not None, "Se esperaba un paso de clipping IQR"

    # Override: forzar bounds más estrictos
    overrides = {
        "overrides": [
            {
                "index": clip_idx,
                "params": {"lower": 0.0, "upper": 10.0},
            }
        ]
    }
    apply_resp = client.post(
        f"/datasets/{ds_id}/apply?user_id=overrideuser",
        json=overrides,
    )
    assert apply_resp.status_code == 200
    assert apply_resp.json()["applied"] is True
    assert apply_resp.json()["overrides_applied"] is True

    # Verificar que el CSV limpio respeta los nuevos bounds
    csv_resp = client.get(f"/datasets/{ds_id}/cleaned.csv?user_id=overrideuser")
    assert csv_resp.status_code == 200
    cleaned = pd.read_csv(io.BytesIO(csv_resp.content))
    assert cleaned["value"].max() <= 10.0
    assert cleaned["value"].min() >= 0.0

    # Verificar que el plan efectivo quedó registrado
    updated = client.get(f"/datasets/{ds_id}?user_id=overrideuser").json()
    applied_plan = updated["report"]["applied"]["plan"]
    clip_step = applied_plan[clip_idx]
    assert clip_step["params"]["lower"] == 0.0
    assert clip_step["params"]["upper"] == 10.0


def test_delete(client: TestClient) -> None:
    df = pd.DataFrame({"col": [1, 2]})
    files = {"file": ("del.csv", _csv_bytes(df), "text/csv")}
    upload = client.post("/datasets?user_id=deluser", files=files)
    ds_id = upload.json()["dataset_id"]

    del_resp = client.delete(f"/datasets/{ds_id}?user_id=deluser")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    get_resp = client.get(f"/datasets/{ds_id}?user_id=deluser")
    assert get_resp.status_code == 404


def test_invalid_file(client: TestClient) -> None:
    files = {"file": ("bad.txt", b"not a table", "text/plain")}
    resp = client.post("/datasets", files=files)
    assert resp.status_code == 400


def test_validation_endpoints(client: TestClient) -> None:
    """Verifica los endpoints de sugerencia y validación de reglas de calidad."""
    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "precio": [10.0, -5.0, 20.0, None],
        "edad": [30, 31, 150, 40],
    })
    files = {"file": ("valid.csv", _csv_bytes(df), "text/csv")}
    upload = client.post("/datasets?user_id=validuser", files=files)
    assert upload.status_code == 200
    ds_id = upload.json()["dataset_id"]

    # Sugerencia de reglas
    rules_resp = client.get(f"/datasets/{ds_id}/rules?user_id=validuser")
    assert rules_resp.status_code == 200
    rules = rules_resp.json()
    assert isinstance(rules, list)
    assert len(rules) > 0
    kinds = {r["kind"] for r in rules}
    assert "min" in kinds or "unique" in kinds or "not_null" in kinds

    # Validación con reglas sugeridas (sin cuerpo)
    val_resp = client.post(f"/datasets/{ds_id}/validate?user_id=validuser")
    assert val_resp.status_code == 200
    assessment = val_resp.json()
    assert "score" in assessment
    assert "readiness" in assessment
    assert "dimensions" in assessment
    assert 0 <= assessment["score"] <= 100
    assert assessment["readiness"] in {"listo", "revision", "no_recomendado"}
    assert len(assessment["dimensions"]) == 6

    # Validación con regla personalizada
    custom = {
        "rules": [
            {"kind": "min", "column": "precio", "min": 0, "critical": True}
        ]
    }
    custom_resp = client.post(
        f"/datasets/{ds_id}/validate?user_id=validuser",
        json=custom,
    )
    assert custom_resp.status_code == 200
    custom_ass = custom_resp.json()
    assert "results" in custom_ass
    assert any(r["rule"]["kind"] == "min" for r in custom_ass["results"])
