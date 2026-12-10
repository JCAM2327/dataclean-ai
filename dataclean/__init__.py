"""DataClean AI — perfilado, calidad, limpieza, modelos y asesor."""

__version__ = "0.59.0"

from dataclean.cli import analyze_frame, main
from dataclean.io import load_dataframe
from dataclean.plan import apply_plan, build_cleaning_plan
from dataclean.profile import profile_dataframe
from dataclean.quality import detect_issues
from dataclean.target import detect_target
from dataclean.advisor import suggest_modeling_strategy
from dataclean.report import render_report_html
from dataclean.store import DatasetStore
from dataclean.validation import assess_quality, suggest_rules
from dataclean.models import compare_models
from dataclean.eda import run_eda

__all__ = [
    "__version__",
    "analyze_frame",
    "main",
    "load_dataframe",
    "apply_plan",
    "build_cleaning_plan",
    "profile_dataframe",
    "detect_issues",
    "detect_target",
    "suggest_modeling_strategy",
    "render_report_html",
    "DatasetStore",
    "assess_quality",
    "suggest_rules",
    "compare_models",
    "run_eda",
]
