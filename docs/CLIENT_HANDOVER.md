# Client handover guide

## What you are receiving

- A working, tested, containerised prototype of an explainable disease-risk platform.
- Trained model artifacts, the dataset, and the source for the training pipeline, API and dashboard.
- Documentation for engineers (architecture, API, testing), data science (model card, metrics), operations (deployment,
  security) and stakeholders (impact metrics, roadmap).

## Set up in five minutes

```bash
make install     # Python and Node dependencies
make api         # terminal 1
make web         # terminal 2, then open http://localhost:5173
```

Or with Docker: `docker compose up --build`, then open http://localhost:8080.

## A five-minute demo script

1. **Overview:** point to the recall and precision KPIs, the calibration diagram and the threshold trade-off.
2. **Assess risk:** press *Load sample record*, then *Assess risk*. Explain the probability ring and the band.
3. **Explanation:** read the top bars: red raises risk, teal lowers it. Note the percentage-point scale.
4. **Predictions:** open the row you just created. Show the stored inputs and explanation.
5. **Explainability:** explain global importance and why it is not the same as a per-patient explanation.

## Decisions the client needs to make

| Decision | Options | Recommendation |
|---|---|---|
| Hosting | Own cloud account, client's hospital IT, managed PaaS | Start with a managed container service in a region that satisfies data-residency rules |
| Data | Public benchmark only, or de-identified local data | Public benchmark for demos; local data only after governance approval |
| Authentication | API key (current), SSO | SSO before any real users |
| Database | SQLite (current), PostgreSQL | PostgreSQL before multi-instance deployment |
| Licence | Choose before publishing the repository | Decide with the client; the repository ships without a licence file on purpose |
| Clinical owner | Named clinician to sign off thresholds and use | Required before any pilot |

## What is in scope and what is not

In scope: the delivered codebase, documentation, tests, Docker setup, and a handover session.

Not in scope unless agreed separately: clinical validation studies, regulatory submissions, hospital integration
(EHR/FHIR), production security audit, and hosting costs.

## Known limitations to tell the client plainly

- The model is trained on one 569-patient benchmark. Its results will not automatically transfer to other populations
  or equipment.
- Recall on the held-out test set is 92.9% (39/42; 95% bootstrap CI 85.7%–100.0%), below the 95% training target.
  Three malignant cases were missed. Clinicians must stay in the loop.
- The product is decision support, not a diagnostic device.

## Support and next steps

Priority next steps are in [ROADMAP.md](ROADMAP.md): external validation, PostgreSQL, SSO, and the pilot measurement
plan in [IMPACT_METRICS.md](IMPACT_METRICS.md).
