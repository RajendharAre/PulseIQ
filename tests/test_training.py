"""End-to-end retraining into a temp directory. Slow (about a minute); run with: pytest -m slow"""
import json

import pytest

from pulseiq import config
from pulseiq.metrics import METRIC_NAMES
from pulseiq.train import run_training


@pytest.mark.slow
def test_retrain_produces_all_artifacts(tmp_path):
    metrics = run_training(artifact_dir=tmp_path)
    for name in ["model.joblib", "metrics.json", "feature_stats.json", "importance.json"]:
        assert (tmp_path / name).exists(), name
    assert metrics["test"]["calibrated_at_threshold"]["recall"] >= 0.9
    assert metrics["nested_cv"]["outer_folds"] == config.CV_FOLDS
    assert metrics["nested_cv"]["inner_folds"] == config.NESTED_INNER_FOLDS
    assert len(metrics["nested_cv"]["selected_family_by_outer_fold"]) == config.CV_FOLDS
    assert set(metrics["nested_cv"]["selected_procedure_outer_metrics"]) == set(METRIC_NAMES)
    for model_metrics in metrics["cv_comparison"].values():
        for metric in METRIC_NAMES:
            assert 0 <= model_metrics[metric]["ci_95"]["lower"]
            assert model_metrics[metric]["ci_95"]["upper"] <= 1
    for report in metrics["test"].values():
        assert set(report["confidence_intervals_95"]) == set(METRIC_NAMES)
    json.loads((tmp_path / "metrics.json").read_text())
