import pandas as pd
import pytest

from pulseiq.data import EXPECTED_FEATURES, TARGET_COL, load_dataset


def test_dataset_shape_and_labels(tmp_path):
    from pulseiq import config
    X, y = load_dataset(config.DATA_PATH)
    assert X.shape == (569, EXPECTED_FEATURES)
    assert set(y.unique()) == {0, 1}
    assert int(y.sum()) == 212  # malignant count in WDBC
    assert not X.isna().any().any()
    assert (X >= 0).all().all()


def test_missing_target_column_is_rejected(tmp_path):
    from pulseiq import config
    df = pd.read_csv(config.DATA_PATH).drop(columns=[TARGET_COL])
    path = tmp_path / "bad.csv"
    df.to_csv(path, index=False)
    with pytest.raises(ValueError, match="missing"):
        load_dataset(path)


def test_missing_values_are_rejected(tmp_path):
    from pulseiq import config
    df = pd.read_csv(config.DATA_PATH)
    df.loc[0, "mean radius"] = None
    path = tmp_path / "nan.csv"
    df.to_csv(path, index=False)
    with pytest.raises(ValueError, match="missing values"):
        load_dataset(path)


def test_unknown_label_is_rejected(tmp_path):
    from pulseiq import config
    df = pd.read_csv(config.DATA_PATH)
    df.loc[0, TARGET_COL] = "unknown"
    path = tmp_path / "label.csv"
    df.to_csv(path, index=False)
    with pytest.raises(ValueError, match="labels"):
        load_dataset(path)


def test_duplicates_are_dropped(tmp_path):
    from pulseiq import config
    df = pd.read_csv(config.DATA_PATH)
    df = pd.concat([df, df.head(5)], ignore_index=True)
    path = tmp_path / "dups.csv"
    df.to_csv(path, index=False)
    X, _ = load_dataset(path)
    assert len(X) == 569
