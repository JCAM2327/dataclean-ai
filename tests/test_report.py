"""Pruebas del renderizado de informes HTML."""

from dataclean.report import render_report_html


def test_html_includes_aggregated_importance_bars():
    record = {
        "filename": "test.csv",
        "dataset_id": "abc",
        "created_at": "2026-11-06",
        "applied": False,
        "summary": {"issue_count": 0},
        "report": {
            "issues": [],
            "plan": [],
            "target": {"found": False},
            "modeling": {
                "status": "compared",
                "task": "classification",
                "rows_used": 50,
                "winner": "regresion_logistica",
                "lift_vs_baseline": 0.1,
                "aggregated_importances": [
                    {"feature": "edad", "max_importance": 0.45, "mean_importance": 0.3, "model_count": 2},
                    {"feature": "ingreso", "max_importance": 0.35, "mean_importance": 0.25, "model_count": 2},
                ],
            },
        },
    }
    html = render_report_html(record)
    assert "bar-row" in html
    assert "bar-track" in html
    assert "edad" in html
    assert "Visualización (importancia máxima)" in html


def test_html_includes_cluster_distribution():
    record = {
        "filename": "test.csv",
        "dataset_id": "abc",
        "created_at": "2026-11-14",
        "applied": False,
        "summary": {"issue_count": 0},
        "report": {
            "issues": [],
            "plan": [],
            "target": {"found": False},
            "modeling": {},
        },
        "advisor": {
            "strategy": "unsupervised",
            "clustering_viable": True,
            "clustering_results": {
                "best_k": 2,
                "best_silhouette": 0.45,
                "best_inertia": 12.34,
                "n_samples": 10,
                "labels": [0, 0, 0, 0, 0, 1, 1, 1, 1, 1],
            },
        },
    }
    html = render_report_html(record)
    assert "Distribución de etiquetas de cluster" in html
    assert "Cluster" in html
    assert "Conteo" in html
    assert "Porcentaje" in html
    assert "50.0%" in html
    assert "Inercia" in html
    assert "12.34" in html


def test_html_includes_cleaning_impact():
    record = {
        "filename": "test.csv",
        "dataset_id": "abc",
        "created_at": "2026-12-10",
        "applied": True,
        "summary": {"issue_count": 2},
        "report": {
            "issues": [],
            "plan": [],
            "target": {"found": False},
            "modeling": {},
            "impact": {
                "before": {"rows": 100, "columns": 5, "duplicate_rows": 10, "issue_count": 8, "high_or_critical": 2},
                "after": {"rows": 90, "columns": 4, "duplicate_rows": 0, "issue_count": 1, "high_or_critical": 0},
                "delta": {"rows_removed": 10, "columns_removed": 1, "issues_resolved": 7},
            },
        },
    }
    html = render_report_html(record)
    assert "Impacto de la limpieza" in html
    assert "Antes" in html
    assert "Después" in html
    assert "100" in html
    assert "90" in html
    assert "7" in html
