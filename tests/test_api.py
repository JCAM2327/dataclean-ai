"""Pruebas de la API FastAPI: cobertura básica, autenticación opcional y escenarios de error."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dataclean.api import app


@pytest.fixture
def client(tmp_path: Path):
    import os
    os.environ["DATACLEAN_STORE_ROOT"] = str(tmp_path / "store")
    os.environ.pop("DATACLEAN_API_KEY", None)
    from dataclean import api as api_mod
    api_mod.store = api_mod.DatasetStore(tmp_path / "store")
    api_mod.API_KEY = None
    return TestClient(app)


def test_health(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_upload_and_get(client: TestClient, tmp_path: Path):
    csv = tmp_path / "sample.csv"
    csv.write_text("id,edad,objetivo\n1,30,1\n2,40,0\n3,35,1\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post(
            "/datasets",
            files={"file": ("sample.csv", f, "text/csv")},
            params={"user_id": "testuser", "bootstrap_resamples": 5},
        )
    assert r.status_code == 201
    data = r.json()
    assert "dataset_id" in data
    assert "summary" in data
    ds_id = data["dataset_id"]

    r2 = client.get(f"/datasets/{ds_id}", params={"user_id": "testuser"})
    assert r2.status_code == 200
    assert r2.json()["dataset_id"] == ds_id

    r3 = client.get(f"/datasets/{ds_id}/report.html", params={"user_id": "testuser"})
    assert r3.status_code == 200
    assert "Informe" in r3.text


def test_download_report_html(client: TestClient, tmp_path: Path):
    csv = tmp_path / "sample.csv"
    csv.write_text("id,valor\n1,10\n2,20\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post(
            "/datasets",
            files={"file": ("sample.csv", f, "text/csv")},
            params={"user_id": "testuser"},
        )
    assert r.status_code == 201
    ds_id = r.json()["dataset_id"]

    r2 = client.get(f"/datasets/{ds_id}/report.html/download", params={"user_id": "testuser"})
    assert r2.status_code == 200
    assert r2.headers.get("content-type", "").startswith("text/html")
    assert "Informe" in r2.text
    assert f"informe_{ds_id}.html" in r2.headers.get("content-disposition", "")


def test_download_cleaned_not_available(client: TestClient, tmp_path: Path):
    csv = tmp_path / "sample.csv"
    csv.write_text("a,b\n1,2\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post(
            "/datasets",
            files={"file": ("sample.csv", f, "text/csv")},
            params={"user_id": "testuser"},
        )
    assert r.status_code == 201
    ds_id = r.json()["dataset_id"]

    r2 = client.get(f"/datasets/{ds_id}/cleaned.csv", params={"user_id": "testuser"})
    assert r2.status_code == 404
    assert "limpios" in r2.json()["detail"].lower() or "cleaned" in r2.json()["detail"].lower()


def test_apply_cleaning_plan(client: TestClient, tmp_path: Path):
    csv = tmp_path / "sample.csv"
    csv.write_text("id,edad,objetivo\n1,30,1\n2,40,0\n3,35,1\n1,30,1\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post(
            "/datasets",
            files={"file": ("sample.csv", f, "text/csv")},
            params={"user_id": "testuser"},
        )
    assert r.status_code == 201
    ds_id = r.json()["dataset_id"]

    # Antes de aplicar, cleaned no debe existir
    r_before = client.get(f"/datasets/{ds_id}/cleaned.csv", params={"user_id": "testuser"})
    assert r_before.status_code == 404

    # Aplicar plan
    r_apply = client.post(f"/datasets/{ds_id}/apply", params={"user_id": "testuser"})
    assert r_apply.status_code == 200
    data = r_apply.json()
    assert data["applied"] is True
    assert data["dataset_id"] == ds_id
    assert data["rows_after"] <= data["rows_before"]

    # Después debe poder descargarse
    r_after = client.get(f"/datasets/{ds_id}/cleaned.csv", params={"user_id": "testuser"})
    assert r_after.status_code == 200
    assert r_after.headers.get("content-type", "").startswith("text/csv")
    assert f"cleaned_{ds_id}.csv" in r_after.headers.get("content-disposition", "")
    assert b"edad" in r_after.content or b"objetivo" in r_after.content


def test_empty_file(client: TestClient):
    r = client.post("/datasets", files={"file": ("empty.csv", b"", "text/csv")})
    assert r.status_code == 400
    assert "vacío" in r.json()["detail"].lower() or "empty" in r.json()["detail"].lower()


def test_invalid_file(client: TestClient):
    r = client.post("/datasets", files={"file": ("bad.txt", b"not a csv", "text/plain")})
    assert r.status_code == 400


def test_not_found(client: TestClient):
    r = client.get("/datasets/nonexistent", params={"user_id": "testuser"})
    assert r.status_code == 404


def test_user_isolation(client: TestClient, tmp_path: Path):
    csv = tmp_path / "sample.csv"
    csv.write_text("a,b\n1,2\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post(
            "/datasets",
            files={"file": ("sample.csv", f, "text/csv")},
            params={"user_id": "user1"},
        )
    assert r.status_code == 201
    ds_id = r.json()["dataset_id"]

    r2 = client.get(f"/datasets/{ds_id}", params={"user_id": "user2"})
    assert r2.status_code == 404


def test_auth_required_missing_key(tmp_path: Path):
    import os
    os.environ["DATACLEAN_API_KEY"] = "secret123"
    os.environ["DATACLEAN_STORE_ROOT"] = str(tmp_path / "store")
    from importlib import reload
    from dataclean import api as api_mod
    reload(api_mod)
    api_mod.store = api_mod.DatasetStore(tmp_path / "store")
    client = TestClient(api_mod.app)

    csv = tmp_path / "sample.csv"
    csv.write_text("a,b\n1,2\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post(
            "/datasets",
            files={"file": ("sample.csv", f, "text/csv")},
        )
    assert r.status_code == 401


def test_auth_required_wrong_key(tmp_path: Path):
    import os
    os.environ["DATACLEAN_API_KEY"] = "secret123"
    os.environ["DATACLEAN_STORE_ROOT"] = str(tmp_path / "store")
    from importlib import reload
    from dataclean import api as api_mod
    reload(api_mod)
    api_mod.store = api_mod.DatasetStore(tmp_path / "store")
    client = TestClient(api_mod.app)

    csv = tmp_path / "sample.csv"
    csv.write_text("a,b\n1,2\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post(
            "/datasets",
            files={"file": ("sample.csv", f, "text/csv")},
            headers={"X-API-Key": "wrong"},
        )
    assert r.status_code == 401


def test_auth_required_correct_key(tmp_path: Path):
    import os
    os.environ["DATACLEAN_API_KEY"] = "secret123"
    os.environ["DATACLEAN_STORE_ROOT"] = str(tmp_path / "store")
    from importlib import reload
    from dataclean import api as api_mod
    reload(api_mod)
    api_mod.store = api_mod.DatasetStore(tmp_path / "store")
    client = TestClient(api_mod.app)

    csv = tmp_path / "sample.csv"
    csv.write_text("a,b\n1,2\n", encoding="utf-8")
    with csv.open("rb") as f:
        r = client.post(
            "/datasets",
            files={"file": ("sample.csv", f, "text/csv")},
            headers={"X-API-Key": "secret123"},
        )
    assert r.status_code == 201
    assert "dataset_id" in r.json()
