"""Pruebas básicas para el endpoint de aplicación del plan de limpieza."""

from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from dataclean.api import app
from dataclean.store import DatasetStore


@pytest.fixture
def client(tmp_path: Path):
    """Cliente de prueba con store temporal."""
    import dataclean.api as api_mod
    original_store = api_mod.store
    api_mod.store = DatasetStore(tmp_path)
    with TestClient(app) as c:
        yield c
    api_mod.store = original_store


def test_apply_with_scale_and_encode_overrides(client: TestClient):
    """Verifica que se aplican sobrescrituras de escalado y codificación."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, None],
        "cat": ["a", "b", "a", "b"],
        "target": [0, 1, 0, 1],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("sample.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    apply_resp = client.post(
        f"/datasets/{dataset_id}/apply",
        params={
            "user_id": "test",
            "scale_numeric": True,
            "encode_categorical": "onehot",
            "onehot_drop_first": True,
        },
    )
    assert apply_resp.status_code == 200
    data = apply_resp.json()
    assert data["applied"] is True
    assert data["overrides_applied"] is True
    assert "impact" in data
    assert "before" in data["impact"]
    assert "after" in data["impact"]

    # Verificar que el plan regenerado incluye las acciones esperadas
    get_resp = client.get(f"/datasets/{dataset_id}", params={"user_id": "test"})
    report = get_resp.json()["report"]
    plan_actions = [step["action"] for step in report.get("plan", [])]
    assert "scale_standard" in plan_actions or any("scale" in a for a in plan_actions)
    assert any("encode" in a for a in plan_actions)
    assert "impact" in report


def test_apply_with_combined_overrides(client: TestClient):
    """Verifica aplicación simultánea de múltiples sobrescrituras (imputación, escalado, codificación y umbrales)."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 100.0, None, 3.0],
        "num2": [10.0, 20.0, 30.0, 40.0, 50.0],
        "cat": ["a", "b", "a", "b", "c"],
        "target": [0, 1, 0, 1, 0],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("combined.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    apply_resp = client.post(
        f"/datasets/{dataset_id}/apply",
        params={
            "user_id": "test",
            "impute_numeric": "median",
            "impute_categorical": "mode",
            "clip_outliers_iqr_multiplier": 1.5,
            "scale_numeric": True,
            "encode_categorical": "onehot",
            "onehot_drop_first": True,
            "drop_low_variance_threshold": 0.01,
            "drop_high_correlation_threshold": 0.95,
        },
    )
    assert apply_resp.status_code == 200
    data = apply_resp.json()
    assert data["applied"] is True
    assert data["overrides_applied"] is True
    assert data["rows_after"] > 0
    assert "impact" in data

    get_resp = client.get(f"/datasets/{dataset_id}", params={"user_id": "test"})
    report = get_resp.json()["report"]
    overrides = report.get("plan_overrides", {})
    assert overrides.get("impute_numeric") == "median"
    assert overrides.get("scale_numeric") is True
    assert overrides.get("encode_categorical") == "onehot"
    assert "plan" in report
    assert len(report["plan"]) > 0
    assert "impact" in report

    # Verificar HTML contiene la sección
    html_resp = client.get(f"/datasets/{dataset_id}/report.html", params={"user_id": "test"})
    assert html_resp.status_code == 200
    assert "Impacto de la limpieza" in html_resp.text


def test_impact_endpoint(client: TestClient):
    """Verifica la exportación estructurada de métricas de impacto tras aplicar el plan."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, None],
        "cat": ["a", "b", "a", "b"],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("impact.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    # Antes de aplicar: 404
    impact_resp = client.get(f"/datasets/{dataset_id}/impact", params={"user_id": "test"})
    assert impact_resp.status_code == 404

    # Aplicar plan
    apply_resp = client.post(f"/datasets/{dataset_id}/apply", params={"user_id": "test"})
    assert apply_resp.status_code == 200

    # Después: métricas presentes
    impact_resp = client.get(f"/datasets/{dataset_id}/impact", params={"user_id": "test"})
    assert impact_resp.status_code == 200
    data = impact_resp.json()
    assert data["dataset_id"] == dataset_id
    impact = data["impact"]
    assert "before" in impact
    assert "after" in impact
    assert "delta" in impact
    assert impact["before"]["rows"] > 0
    assert impact["after"]["rows"] > 0


def test_impact_csv_endpoint(client: TestClient):
    """Verifica la descarga de métricas de impacto en formato CSV."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, None],
        "cat": ["a", "b", "a", "b"],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("impact_csv.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    # Antes de aplicar: 404
    csv_resp = client.get(f"/datasets/{dataset_id}/impact.csv", params={"user_id": "test"})
    assert csv_resp.status_code == 404

    # Aplicar plan
    apply_resp = client.post(f"/datasets/{dataset_id}/apply", params={"user_id": "test"})
    assert apply_resp.status_code == 200

    # Después: CSV disponible
    csv_resp = client.get(f"/datasets/{dataset_id}/impact.csv", params={"user_id": "test"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers.get("content-type", "")
    content = csv_resp.text
    assert "phase" in content
    assert "metric" in content
    assert "before" in content
    assert "after" in content
    assert "delta" in content
    assert "rows" in content


def test_openapi_schema_includes_override_parameters():
    """Verifica que el esquema OpenAPI documenta todos los parámetros de sobrescritura del endpoint apply."""
    client = TestClient(app)
    schema = client.get("/openapi.json").json()
    paths = schema.get("paths", {})
    apply_path = paths.get("/datasets/{dataset_id}/apply", {})
    post_op = apply_path.get("post", {})
    parameters = post_op.get("parameters", [])
    param_names = {p.get("name") for p in parameters if p.get("in") == "query"}
    expected = {
        "impute_numeric",
        "impute_categorical",
        "impute_constant_value",
        "clip_outliers_iqr_multiplier",
        "scale_numeric",
        "encode_categorical",
        "onehot_drop_first",
        "drop_low_variance_threshold",
        "drop_high_correlation_threshold",
    }
    assert expected.issubset(param_names), f"Faltan parámetros en OpenAPI: {expected - param_names}"


def test_reanalyze_preserves_impact(client: TestClient):
    """Verifica que el reanálisis preserva las métricas de impacto previamente calculadas."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, None],
        "cat": ["a", "b", "a", "b"],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("impact_re.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    apply_resp = client.post(f"/datasets/{dataset_id}/apply", params={"user_id": "test"})
    assert apply_resp.status_code == 200
    assert "impact" in apply_resp.json()

    re_resp = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "use_cleaned": False},
    )
    assert re_resp.status_code == 200
    body = re_resp.json()
    assert "impact" in body
    assert body["impact"] is not None
    assert "before" in body["impact"]

    rec = client.get(f"/datasets/{dataset_id}", params={"user_id": "test"}).json()
    assert "impact" in rec["report"]
    assert rec["report"]["impact"]["before"]["rows"] > 0


def test_reanalyze_endpoint(client: TestClient):
    """Verifica que el endpoint de reanálisis actualiza el informe con nuevos parámetros."""
    # Upload
    csv = b"a,b,target\n1,2,0\n3,4,1\n5,6,0\n7,8,1\n"
    r = client.post("/datasets", files={"file": ("t.csv", csv, "text/csv")})
    assert r.status_code == 201
    did = r.json()["dataset_id"]

    # Reanalyze with explicit target and higher bootstrap
    r2 = client.post(
        f"/datasets/{did}/reanalyze",
        params={"target": "target", "bootstrap_resamples": 5, "use_cleaned": False},
    )
    assert r2.status_code == 200
    body = r2.json()
    assert body["dataset_id"] == did
    assert "summary" in body
    assert "advisor" in body
    assert body["source"] == "original"

    # Verify persistence
    rec = client.get(f"/datasets/{did}").json()
    assert rec["report"]["target"]["column"] == "target"


def test_reanalyze_recalculates_impact_on_cleaned(client: TestClient):
    """Verifica el recálculo dinámico de métricas de impacto al reanalizar sobre datos limpios."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, None, 100.0],
        "cat": ["a", "b", "a", "b", "a"],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("recalc.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    apply_resp = client.post(f"/datasets/{dataset_id}/apply", params={"user_id": "test"})
    assert apply_resp.status_code == 200
    original_impact = apply_resp.json()["impact"]
    assert original_impact is not None

    re_resp = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "use_cleaned": True, "recalculate_impact": True},
    )
    assert re_resp.status_code == 200
    body = re_resp.json()
    assert body["source"] == "cleaned"
    assert "impact" in body
    impact = body["impact"]
    assert impact["before"] == original_impact["before"]
    assert impact.get("recalculated") is True
    # After should be recomputed (may differ if cleaning changed data)
    assert "after" in impact
    assert "delta" in impact
    assert impact["after"]["rows"] >= 0

    rec = client.get(f"/datasets/{dataset_id}", params={"user_id": "test"}).json()
    assert rec["report"]["impact"]["after"]["rows"] == impact["after"]["rows"]
    assert rec["report"]["impact"].get("recalculated") is True

    # Verificar diferenciación en HTML
    html_resp = client.get(f"/datasets/{dataset_id}/report.html", params={"user_id": "test"})
    assert html_resp.status_code == 200
    assert "Recalculado" in html_resp.text
    assert "Métricas de después y delta actualizadas" in html_resp.text


def test_reanalyze_with_schema_validation(client: TestClient):
    """Verifica la validación de esquema opcional en el reanálisis."""
    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "edad": [25, 30, 35, 40],
        "precio": [100.0, 200.0, None, 150.0],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("validate.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    re_resp = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "validate_schema": True},
    )
    assert re_resp.status_code == 200
    body = re_resp.json()
    assert "validation" in body
    validation = body["validation"]
    assert validation is not None
    assert "score" in validation
    assert "readiness" in validation
    assert "dimensions" in validation
    assert isinstance(validation["dimensions"], list)
    assert len(validation["dimensions"]) > 0

    rec = client.get(f"/datasets/{dataset_id}", params={"user_id": "test"}).json()
    assert "validation" in rec["report"]
    assert rec["report"]["validation"]["score"] == validation["score"]

    html_resp = client.get(f"/datasets/{dataset_id}/report.html", params={"user_id": "test"})
    assert html_resp.status_code == 200
    assert "Validación de esquema" in html_resp.text
    assert "Puntuación de calidad" in html_resp.text


def test_reanalyze_with_custom_rules(client: TestClient):
    """Verifica el uso de reglas personalizadas en la validación durante el reanálisis."""
    df = pd.DataFrame({
        "valor": [10, 20, 5, 30],
        "categoria": ["A", "B", "A", "C"],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("custom.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    custom = '[{"kind": "min", "column": "valor", "min": 0, "critical": true}, {"kind": "not_null", "column": "categoria"}]'
    re_resp = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "custom_rules": custom},
    )
    assert re_resp.status_code == 200
    body = re_resp.json()
    assert "validation" in body
    validation = body["validation"]
    assert validation is not None
    assert "results" in validation
    results = validation["results"]
    assert len(results) >= 1
    labels = [r.get("label") for r in results]
    assert any("valor" in str(l) for l in labels)

    rec = client.get(f"/datasets/{dataset_id}", params={"user_id": "test"}).json()
    assert "validation" in rec["report"]
    assert len(rec["report"]["validation"]["results"]) >= 1

    # Caso inválido
    bad_resp = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "custom_rules": "not-a-json"},
    )
    assert bad_resp.status_code == 400


def test_impact_history_endpoint(client: TestClient):
    """Verifica el registro y recuperación del historial de impactos tras aplicaciones sucesivas."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, None, 100.0],
        "cat": ["a", "b", "a", "b", "c"],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("history.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    # Primera aplicación sin overrides
    apply1 = client.post(f"/datasets/{dataset_id}/apply", params={"user_id": "test"})
    assert apply1.status_code == 200

    # Segunda aplicación con overrides
    apply2 = client.post(
        f"/datasets/{dataset_id}/apply",
        params={"user_id": "test", "impute_numeric": "mean", "scale_numeric": True},
    )
    assert apply2.status_code == 200

    # Consultar historial
    hist_resp = client.get(f"/datasets/{dataset_id}/impact/history", params={"user_id": "test"})
    assert hist_resp.status_code == 200
    data = hist_resp.json()
    assert data["dataset_id"] == dataset_id
    assert data["count"] == 2
    history = data["history"]
    assert len(history) == 2
    assert "applied_at" in history[0]
    assert "impact" in history[0]
    assert "overrides" in history[1]
    assert history[1]["overrides"].get("impute_numeric") == "mean"
    assert history[1]["overrides"].get("scale_numeric") is True

    # Verificar que el impacto actual es el de la última aplicación
    rec = client.get(f"/datasets/{dataset_id}", params={"user_id": "test"}).json()
    assert "impact_history" in rec["report"]
    assert len(rec["report"]["impact_history"]) == 2
    assert rec["report"]["impact"] == history[-1]["impact"]


def test_validation_history_endpoint(client: TestClient):
    """Verifica el registro y recuperación del historial de validaciones de esquema tras reanálisis sucesivos."""
    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "edad": [25, 30, 35, 40],
        "precio": [100.0, 200.0, None, 150.0],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("val_hist.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    # Primera validación con reglas sugeridas
    re1 = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "validate_schema": True},
    )
    assert re1.status_code == 200
    assert "validation" in re1.json()

    # Segunda validación con reglas personalizadas
    custom = '[{"kind": "min", "column": "edad", "min": 0, "critical": true}]'
    re2 = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "custom_rules": custom},
    )
    assert re2.status_code == 200

    # Consultar historial
    hist_resp = client.get(f"/datasets/{dataset_id}/validation/history", params={"user_id": "test"})
    assert hist_resp.status_code == 200
    data = hist_resp.json()
    assert data["dataset_id"] == dataset_id
    assert data["count"] == 2
    history = data["history"]
    assert len(history) == 2
    assert "validated_at" in history[0]
    assert history[0]["rules_source"] == "suggested"
    assert history[1]["rules_source"] == "custom"
    assert "validation" in history[0]
    assert history[1]["rules_count"] == 1


def test_validation_history_export_endpoints(client: TestClient):
    """Verifica la exportación del historial de validaciones en CSV y HTML tras múltiples reanálisis."""
    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "edad": [25, 30, 35, 40],
        "precio": [100.0, 200.0, None, 150.0],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("val_export.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    # Primera validación
    re1 = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "validate_schema": True},
    )
    assert re1.status_code == 200

    # Segunda validación con reglas personalizadas
    custom = '[{"kind": "min", "column": "edad", "min": 0, "critical": true}]'
    re2 = client.post(
        f"/datasets/{dataset_id}/reanalyze",
        params={"user_id": "test", "custom_rules": custom},
    )
    assert re2.status_code == 200

    # CSV
    csv_resp = client.get(f"/datasets/{dataset_id}/validation/history.csv", params={"user_id": "test"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers.get("content-type", "")
    content = csv_resp.text
    assert "validated_at" in content
    assert "score" in content
    assert "readiness" in content
    assert "suggested" in content
    assert "custom" in content
    lines = [line for line in content.strip().splitlines() if line]
    assert len(lines) >= 3  # header + 2 rows

    # HTML
    html_resp = client.get(f"/datasets/{dataset_id}/validation/history.html", params={"user_id": "test"})
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers.get("content-type", "")
    html = html_resp.text
    assert "Historial de validaciones de esquema" in html
    assert "Puntuación" in html
    assert "suggested" in html or "custom" in html
    assert dataset_id in html


def test_issues_export_endpoints(client: TestClient):
    """Verifica la exportación de issues de calidad en CSV y HTML tras la carga de un dataset con problemas conocidos."""
    df = pd.DataFrame({
        "id": [1, 1, 2, 3],  # duplicados
        "edad": [25, 25, None, 40],  # missing
        "constante": [1, 1, 1, 1],  # baja varianza
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("issues_export.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    # CSV
    csv_resp = client.get(f"/datasets/{dataset_id}/issues.csv", params={"user_id": "test"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers.get("content-type", "")
    content = csv_resp.text
    assert "code" in content
    assert "severity" in content
    assert "duplicate_rows" in content or "some_missing" in content or "high_missing" in content
    lines = [line for line in content.strip().splitlines() if line]
    assert len(lines) >= 2  # header + al menos 1 issue

    # HTML
    html_resp = client.get(f"/datasets/{dataset_id}/issues.html", params={"user_id": "test"})
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers.get("content-type", "")
    html = html_resp.text
    assert "Issues de calidad detectados" in html
    assert "Severidad" in html
    assert dataset_id in html


def test_plan_export_endpoints(client: TestClient):
    """Verifica la exportación del plan de limpieza en CSV y HTML."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, None],
        "cat": ["a", "b", "a", "b"],
        "id": [1, 2, 3, 4],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("plan_export.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    # El plan se genera automáticamente en el análisis
    plan_csv = client.get(f"/datasets/{dataset_id}/plan.csv", params={"user_id": "test"})
    assert plan_csv.status_code == 200
    assert "text/csv" in plan_csv.headers.get("content-type", "")
    content = plan_csv.text
    assert "action" in content
    assert "justification" in content
    assert "drop_column" in content or "impute" in content or len(content.splitlines()) > 1

    plan_html = client.get(f"/datasets/{dataset_id}/plan.html", params={"user_id": "test"})
    assert plan_html.status_code == 200
    assert "text/html" in plan_html.headers.get("content-type", "")
    html = plan_html.text
    assert "Plan de limpieza" in html
    assert "Acción" in html
    assert dataset_id in html


def test_advisor_export_endpoints(client: TestClient):
    """Verifica la exportación del asesor de modelado en CSV y HTML."""
    df = pd.DataFrame({
        "num1": [1.0, 2.0, 3.0, 4.0, 5.0],
        "num2": [10.0, 20.0, 30.0, 40.0, 50.0],
        "cat": ["a", "b", "a", "b", "a"],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("advisor.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    csv_resp = client.get(f"/datasets/{dataset_id}/advisor.csv", params={"user_id": "test"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers.get("content-type", "")
    content = csv_resp.text
    assert "strategy" in content
    assert "recommendation_" in content

    html_resp = client.get(f"/datasets/{dataset_id}/advisor.html", params={"user_id": "test"})
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers.get("content-type", "")
    html = html_resp.text
    assert "Asesor de estrategias de modelado" in html
    assert "Estrategia:" in html
    assert dataset_id in html


def test_profile_export_endpoints(client: TestClient):
    """Verifica la exportación del perfil de columnas en CSV y HTML."""
    df = pd.DataFrame({
        "num": [1.0, 2.0, 3.0, None],
        "cat": ["a", "b", "a", "b"],
    })
    csv_bytes = df.to_csv(index=False).encode()
    resp = client.post(
        "/datasets",
        files={"file": ("profile.csv", csv_bytes, "text/csv")},
        params={"user_id": "test"},
    )
    assert resp.status_code == 201
    dataset_id = resp.json()["dataset_id"]

    csv_resp = client.get(f"/datasets/{dataset_id}/profile.csv", params={"user_id": "test"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers.get("content-type", "")
    content = csv_resp.text
    assert "name" in content
    assert "dtype" in content
    assert "missing" in content
    assert "num" in content
    assert "cat" in content

    html_resp = client.get(f"/datasets/{dataset_id}/profile.html", params={"user_id": "test"})
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers.get("content-type", "")
    assert "Perfil estadístico de columnas" in html_resp.text
    assert "num" in html_resp.text
    assert "cat" in html_resp.text
