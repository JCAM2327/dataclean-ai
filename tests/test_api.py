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

    # Verificar que el plan regenerado incluye las acciones esperadas
    get_resp = client.get(f"/datasets/{dataset_id}", params={"user_id": "test"})
    report = get_resp.json()["report"]
    plan_actions = [step["action"] for step in report.get("plan", [])]
    assert "scale_standard" in plan_actions or any("scale" in a for a in plan_actions)
    assert any("encode" in a for a in plan_actions)
