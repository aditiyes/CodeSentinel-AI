# CodeSentinel AI

**Predict defects. Understand risks. Build better software.**

CodeSentinel AI is a Python source analysis demo that extracts software metrics and presents a transparent, rule-based code-risk score with recommendations. It parses code but never executes or stores uploaded source.

> **Model status:** This release is in demonstration mode. It does not contain a trained defect-prediction model. Risk bands are heuristic indicators based on documented metric thresholds, not probabilities and not confirmed bugs. No labeled dataset has yet been validated for this application.

## What it does

- Analyze one `.py` file or a `.zip` Python project.
- Extract LOC, logical LOC, functions, classes, cyclomatic complexity, nesting depth, function lengths, parameters, comment density, maintainability index, imports, exception handlers, returns, and repeated-line indicators.
- Assign a low/medium/high heuristic risk band and show the metric signals behind it.
- Generate metric-based recommendations and export results as CSV.
- Reject unsupported inputs and unsafe ZIP paths; enforce file, archive, and size limits.
- Run as a responsive web app using FastAPI and Jinja templates.

## Architecture

```text
Browser
  └── FastAPI routes (app/main.py)
       ├── Upload validation and ZIP safety
       ├── AST metrics and Radon maintainability (app/analysis.py)
       └── Jinja report pages (app/templates/) + CSS/JS (app/static/)
```

Uploaded files are processed temporarily for the request and are not retained after analysis. There is no account system, database, analysis history, or model training pipeline in this first release.

## Technology

Python 3.11+, FastAPI, Uvicorn, Jinja2, Radon, Bootstrap 5, Chart.js, and pytest.

## Run locally

From the repository folder, create and activate a virtual environment, then install dependencies:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). API documentation is available at `/docs`; the health check is `/healthz`.

Run tests:

```powershell
python -m pytest -q
```

## Deployment

The repository includes a Render Blueprint in `render.yaml` and a Dockerfile. For Render, create a new Blueprint from this repository and deploy the `codesentinel-ai` web service. Render will use Python 3.11.11 and the configured `/healthz` health check. See [docs/deployment.md](docs/deployment.md).

## Risk score methodology

The 0–100 score is an uncalibrated sum of explicit thresholds for cyclomatic complexity, maximum function length, nesting depth, maintainability index, file size, comment density, and broad exception handling. Bands are LOW (0–39), MEDIUM (40–69), and HIGH (70–100). The score is a prioritization aid only; it is not trained on defect labels, does not represent a defect probability, and cannot confirm the presence of a bug.

The maintainability index is calculated by Radon. Cyclomatic complexity is a simple AST-based count of decision points; it is not a replacement for a separately validated model.

## Security and limitations

- Uploaded source code is never executed, persisted, or sent to a prediction service.
- ZIP entries are inspected without extracting to a filesystem; traversal paths, symlinks, oversized archives, and excessive compression ratios are rejected.
- This public demo has no authentication or user-specific history. Do not treat it as a private code hosting service.
- No trained classifier, SHAP explanations, PostgreSQL persistence, PDF reports, or GitHub repository cloning is implemented yet.
- Heuristic thresholds need validation against a suitable, licensed, labeled benchmark before any machine-learning defect claims can be made.
- External Bootstrap and Chart.js assets load from jsDelivr.

## Tests and CI

Run `pytest -q`. GitHub Actions runs the same test suite on pushes and pull requests.

## License

MIT. See [LICENSE](LICENSE).
