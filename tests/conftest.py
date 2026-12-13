from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pulseiq import config
from pulseiq.api.main import create_app
from pulseiq.service import PredictionService


@pytest.fixture(scope="session")
def service() -> PredictionService:
    return PredictionService.load_or_train(config.ARTIFACT_DIR)


@pytest.fixture(scope="session")
def sample_features(service) -> dict:
    import pandas as pd
    from pulseiq.data import load_dataset
    X, _ = load_dataset(config.DATA_PATH)
    return {k: float(v) for k, v in X.iloc[0].items()}


@pytest.fixture()
def client(service, tmp_path: Path):
    app = create_app(service=service, db_path=tmp_path / "test.db")
    with TestClient(app) as c:
        yield c
