import csv
import io

from pulseiq.api import deps


def batch_csv(service, features, invalid_value=None):
    headers = ["patient_code", *service.features]
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=headers, lineterminator="\n")
    writer.writeheader()
    row = {"patient_code": "BATCH-1", **features}
    if invalid_value is not None:
        row[service.features[0]] = invalid_value
    writer.writerow(row)
    return stream.getvalue()


def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["threshold"] > 0


def test_features_catalog(client):
    feats = client.get("/api/v1/features").json()
    assert len(feats) == 30
    assert all({"name", "min", "max", "mean", "median"} <= set(f) for f in feats)


def test_model_card_and_importance(client):
    card = client.get("/api/v1/model").json()
    assert card["test"]["calibrated_at_threshold"]["roc_auc"] > 0.9
    assert card["nested_cv"]["outer_folds"] > 1
    assert card["nested_cv"]["inner_folds"] > 1
    assert card["test"]["calibrated_at_threshold"]["confidence_intervals_95"]["recall"]["lower"] <= \
        card["test"]["calibrated_at_threshold"]["recall"]
    assert len(client.get("/api/v1/model/importance").json()) == 30


def test_predict_persists_and_is_retrievable(client, sample_features):
    r = client.post("/api/v1/predict", json={"patient_code": "P-TEST-1", "features": sample_features})
    assert r.status_code == 201
    body = r.json()
    assert body["patient_code"] == "P-TEST-1"
    assert len(body["explanation"]["top_features"]) == 10

    got = client.get(f"/api/v1/predictions/{body['id']}").json()
    assert got["id"] == body["id"]
    assert set(got["features"]) == set(sample_features)


def test_batch_validation_reports_bad_rows_without_persisting(client, service, sample_features):
    content = batch_csv(service, sample_features) + batch_csv(
        service, sample_features, invalid_value="not-a-number"
    ).split("\n", 1)[1]

    response = client.post(
        "/api/v1/predict/batch/validate",
        content=content,
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_rows"] == 2
    assert body["valid_rows"] == 1
    assert body["invalid_rows"] == 1
    assert body["rows"][1]["row_number"] == 3
    assert "must be numeric" in body["rows"][1]["error"]
    assert client.get("/api/v1/predictions").json()["total"] == 0


def test_batch_prediction_persists_valid_rows_and_reports_invalid_rows(client, service, sample_features):
    content = batch_csv(service, sample_features) + batch_csv(
        service, sample_features, invalid_value="-1"
    ).split("\n", 1)[1]

    response = client.post(
        "/api/v1/predict/batch",
        content=content,
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_rows"] == 2
    assert body["predicted_rows"] == 1
    assert body["invalid_rows"] == 1
    predicted = body["rows"][0]
    assert predicted["status"] == "predicted"
    assert predicted["assessment_id"]
    assert body["rows"][1]["status"] == "invalid"
    assert "non-negative" in body["rows"][1]["error"]
    assert client.get("/api/v1/predictions").json()["total"] == 1
    detail = client.get(f"/api/v1/predictions/{predicted['assessment_id']}").json()
    assert detail["explanation"] == {}


def test_batch_rejects_wrong_columns(client, service, sample_features):
    content = batch_csv(service, sample_features).replace(service.features[0], "unknown feature", 1)

    response = client.post(
        "/api/v1/predict/batch/validate",
        content=content,
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 422
    assert "Missing columns" in response.json()["detail"]
    assert "Unexpected columns" in response.json()["detail"]


def test_batch_rejects_more_than_500_rows_without_persisting(client, service, sample_features):
    row = batch_csv(service, sample_features).split("\n", 1)[1]
    content = batch_csv(service, sample_features) + row * 500

    response = client.post(
        "/api/v1/predict/batch",
        content=content,
        headers={"Content-Type": "text/csv"},
    )

    assert response.status_code == 413
    assert "500-row limit" in response.json()["detail"]
    assert client.get("/api/v1/predictions").json()["total"] == 0


def test_predict_rejects_missing_features(client, sample_features):
    feats = dict(sample_features)
    feats.pop("worst area")
    r = client.post("/api/v1/predict", json={"features": feats})
    assert r.status_code == 422
    assert "worst area" in r.json()["detail"]


def test_predict_rejects_negative_values(client, sample_features):
    feats = {**sample_features, "area error": -5.0}
    r = client.post("/api/v1/predict", json={"features": feats})
    assert r.status_code == 422


def test_patient_code_must_not_contain_spaces_or_names(client, sample_features):
    r = client.post("/api/v1/predict", json={"patient_code": "John Smith", "features": sample_features})
    assert r.status_code == 422


def test_unknown_prediction_is_404(client):
    assert client.get("/api/v1/predictions/999999").status_code == 404


def test_list_and_filter_predictions(client, sample_features):
    for _ in range(3):
        client.post("/api/v1/predict", json={"features": sample_features})
    all_items = client.get("/api/v1/predictions?limit=2").json()
    assert all_items["total"] == 3 and len(all_items["items"]) == 2
    bands = client.get("/api/v1/predictions?risk_band=high").json()
    assert all(i["risk_band"] == "high" for i in bands["items"])


def test_patient_code_search_is_case_insensitive_paginated_and_combinable(client, sample_features):
    for patient_code in ("REF-ALPHA-1", "REF-BETA-2", "REF-ALPHA-3"):
        response = client.post(
            "/api/v1/predict",
            json={"patient_code": patient_code, "features": sample_features},
        )
        assert response.status_code == 201

    matching = client.get("/api/v1/predictions", params={"patient_code": "alpha"}).json()
    assert matching["total"] == 2
    assert {item["patient_code"] for item in matching["items"]} == {"REF-ALPHA-1", "REF-ALPHA-3"}

    page = client.get(
        "/api/v1/predictions",
        params={"patient_code": "ALPHA", "limit": 1, "offset": 1},
    ).json()
    assert page["total"] == 2
    assert len(page["items"]) == 1

    filtered = client.get(
        "/api/v1/predictions",
        params={"patient_code": "alpha", "risk_band": matching["items"][0]["risk_band"]},
    ).json()
    assert filtered["total"] == 2

    no_matches = client.get(
        "/api/v1/predictions", params={"patient_code": "not-found"}
    ).json()
    assert no_matches == {"total": 0, "items": []}


def test_patient_code_search_ignores_blank_values_and_rejects_long_values(client, sample_features):
    client.post("/api/v1/predict", json={"patient_code": "REF-1", "features": sample_features})
    all_records = client.get("/api/v1/predictions").json()
    blank_search = client.get("/api/v1/predictions", params={"patient_code": "  "}).json()
    assert blank_search["total"] == all_records["total"]
    assert client.get("/api/v1/predictions", params={"patient_code": "x" * 65}).status_code == 422


def test_analytics_summary_counts(client, sample_features):
    client.post("/api/v1/predict", json={"features": sample_features})
    s = client.get("/api/v1/analytics/summary").json()
    assert s["total_predictions"] == 1
    assert set(s["risk_band_counts"]) == {"low", "moderate", "high"}


def test_random_sample_endpoint(client):
    s = client.get("/api/v1/samples/random").json()
    assert len(s["features"]) == 30
    assert s["reference_diagnosis"] in {"malignant", "benign"}


def test_api_key_enforced_when_configured(client, monkeypatch, sample_features):
    monkeypatch.setattr(deps.config, "API_KEY", "s3cret")
    assert client.get("/api/v1/features").status_code == 401
    assert client.get("/api/v1/features", headers={"X-API-Key": "s3cret"}).status_code == 200
    # Health stays open for load balancers.
    assert client.get("/api/v1/health").status_code == 200


def test_request_id_and_latency_headers(client):
    r = client.get("/api/v1/health", headers={"X-Request-ID": "abc123"})
    assert r.headers["X-Request-ID"] == "abc123"
    assert "X-Response-Time-ms" in r.headers
