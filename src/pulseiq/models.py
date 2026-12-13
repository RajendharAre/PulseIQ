"""Model zoo. Every call returns freshly constructed, unfitted estimators."""
from __future__ import annotations

from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from . import config


def _logistic(seed: int) -> Pipeline:
    # Scaling matters for LR; wrapping it in a Pipeline keeps it leak-free under CV.
    return Pipeline([
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(C=1.0, max_iter=5000, class_weight="balanced", random_state=seed)),
    ])


def _forest(seed: int) -> RandomForestClassifier:
    return RandomForestClassifier(
        n_estimators=config.RF_TREES,
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=-1,
    )


def _boosting(seed: int) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        learning_rate=0.05,
        max_iter=200,
        max_leaf_nodes=15,
        l2_regularization=1.0,
        random_state=seed,
    )


def build_candidates(seed: int = config.RANDOM_STATE) -> dict:
    """Return the four model families compared in the study."""
    stacking = StackingClassifier(
        estimators=[("lr", _logistic(seed)), ("rf", _forest(seed)), ("gb", _boosting(seed))],
        final_estimator=LogisticRegression(max_iter=5000),
        stack_method="predict_proba",
        cv=config.STACK_CV,
        n_jobs=1,
    )
    return {
        "logistic_regression": _logistic(seed),
        "random_forest": _forest(seed),
        "gradient_boosting": _boosting(seed),
        "stacking_ensemble": stacking,
    }


HYPERPARAMETER_GRIDS = {
    "logistic_regression": {"clf__C": [0.1, 1.0, 10.0]},
    "random_forest": {"min_samples_leaf": [1, 2]},
    "gradient_boosting": {"learning_rate": [0.05, 0.1]},
    "stacking_ensemble": {"final_estimator__C": [0.1, 1.0]},
}
