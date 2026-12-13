# Resources and references

## Datasets

| Resource | Link | Use in this project |
|---|---|---|
| Breast Cancer Wisconsin (Diagnostic), UCI ML Repository | https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic | Primary dataset (569 rows, 30 features) |
| scikit-learn `load_breast_cancer` | https://scikit-learn.org/stable/datasets/toy_dataset.html#breast-cancer-dataset | Offline copy used to generate `data/wdbc.csv` |

Original study: W. N. Street, W. H. Wolberg and O. L. Mangasarian, "Nuclear feature extraction for breast tumor
diagnosis", IS&T/SPIE International Symposium on Electronic Imaging: Science and Technology, 1905, 861–870 (1993).

## Methods and references

| Method | Where used | Reference |
|---|---|---|
| Platt (sigmoid) scaling | `train.py`, `CalibratedClassifierCV(method="sigmoid")` | J. Platt, "Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods" (1999) |
| Calibration error (ECE) and reliability diagrams | `metrics.py`, dashboard | C. Guo, G. Pleiss, Y. Sun, K. Weinberger, "On Calibration of Modern Neural Networks", ICML (2017) |
| Brier score | `metrics.py` | G. W. Brier, "Verification of forecasts expressed in terms of probability", Monthly Weather Review (1950) |
| Random forests | `models.py` | L. Breiman, "Random Forests", Machine Learning (2001) |
| Stacked generalisation | `models.py` (`StackingClassifier`) | D. H. Wolpert, "Stacked generalization", Neural Networks (1992) |
| Permutation feature importance | `train.py` | L. Breiman (2001), section on variable importance |
| Occlusion attribution | `explain.py` | M. Zeiler and R. Fergus, "Visualizing and Understanding Convolutional Networks", ECCV (2014) |
| Precision–recall analysis for imbalanced classes | `metrics.py` | J. Davis and M. Goadrich, "The Relationship Between Precision-Recall and ROC Curves", ICML (2006) |
| Wilson score interval (recall uncertainty in the model card) | `docs/MODEL_CARD.md` | E. B. Wilson, "Probable Inference, the Law of Succession, and Statistical Inference", JASA (1927) |

## Libraries and documentation

- Python and data: [scikit-learn](https://scikit-learn.org/stable/) ·
  [calibration guide](https://scikit-learn.org/stable/modules/calibration.html) ·
  [permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html) ·
  [pandas](https://pandas.pydata.org/docs/) · [NumPy](https://numpy.org/doc/) · [joblib](https://joblib.readthedocs.io/)
- API: [FastAPI](https://fastapi.tiangolo.com/) · [Pydantic](https://docs.pydantic.dev/) · [Uvicorn](https://www.uvicorn.org/) ·
  [HTTPX](https://www.python-httpx.org/)
- Frontend: [React](https://react.dev/) · [Vite](https://vitejs.dev/) · [Recharts](https://recharts.org/en-US/) ·
  [Vitest](https://vitest.dev/)
- Testing: [pytest](https://docs.pytest.org/) · [pytest-cov](https://pytest-cov.readthedocs.io/) ·
  [Playwright for Python](https://playwright.dev/python/)
- Delivery: [Docker](https://docs.docker.com/) · [Docker Compose](https://docs.docker.com/compose/) ·
  [nginx](https://nginx.org/en/docs/) · [GitHub Actions](https://docs.github.com/actions)
- Security references: [OWASP Top 10](https://owasp.org/www-project-top-ten/) ·
  [OWASP API Security Top 10](https://owasp.org/API-Security/) ·
  [Content-Security-Policy (MDN)](https://developer.mozilla.org/docs/Web/HTTP/CSP)
- Health data standards for future work: [HL7 FHIR R4](https://hl7.org/fhir/R4/) ·
  [HIPAA (HHS)](https://www.hhs.gov/hipaa/index.html) · [GDPR (EUR-Lex)](https://eur-lex.europa.eu/eli/reg/2016/679/oj)

Verify links before publishing; third-party URLs change over time.
