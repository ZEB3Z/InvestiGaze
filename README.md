# InvestiGaze Foundation

A runnable foundation for the InvestiGaze local advisory-screening prototype. This repository provides the shared data contract, module boundaries, deterministic stubs, orchestration, placeholder verdict rules, local API, hash-only persistence, evaluation utilities, API-connected frontend health page, fixtures, tests, and team ownership conventions.

**This is not a detection system.** All analysis modules, gateway steps, and fusion are currently stubs. Results are advisory and never prove fraud, falsity, image manipulation, or authorship. The verdict thresholds in `backend/config/rules.yaml` are placeholders and are not validated.

## 1. Requirements

- Windows 10/11 with Windows PowerShell 5.1 or PowerShell 7
- Python 3.11 (64-bit)
- Node.js 20 LTS or newer, with npm
- Git
- Optional: Docker Desktop for PostgreSQL 16

The foundation is designed to run on a CPU-only laptop. The default setup installs only the base Python dependencies and the `ml` optional group; no GPU or paid cloud service is required. The optional `nlp`, `vision`, and `deep` groups are not required for the foundation.

## 2. Fresh-clone setup (PowerShell)

Open PowerShell and run:

```powershell
git clone https://github.com/ZEB3Z/investigaze.git
Set-Location investigaze

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

Copy-Item .env.example .env
python tasks.py setup
python tasks.py migrate
```

`tasks.py setup` installs the Python package with `[ml,dev]`, installs the frontend dependencies, exports the FastAPI OpenAPI schema, and generates TypeScript types.

If PowerShell blocks virtual-environment activation, allow it for the current terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Set a private HMAC key in `.env` before using the application beyond local development. For example, generate one in PowerShell:

```powershell
$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
$key = [Convert]::ToBase64String($bytes)
(Get-Content .env) -replace '^INVESTIGAZE_HMAC_KEY=.*$', "INVESTIGAZE_HMAC_KEY=$key" | Set-Content -Encoding Ascii .env
```

The example key in `.env.example` is deliberately not suitable for deployment.

## 3. Run the backend and frontend

Use two PowerShell terminals. Activate the same `.venv` in the backend terminal.

**Terminal 1 — API:**

```powershell
Set-Location investigaze
.\.venv\Scripts\Activate.ps1
python tasks.py dev
```

The API listens only on `127.0.0.1:8000`.

**Terminal 2 — frontend:**

```powershell
Set-Location investigaze\frontend
npm run dev
```

Open `http://127.0.0.1:5173`. The page calls `GET http://127.0.0.1:8000/api/v1/health` and lists registered stubs. This is the only frontend view in the foundation; result screens and the application shell are out of scope.

Useful API endpoints:

- `GET /api/v1/health` — status, contract version, and current stub list.
- `POST /api/v1/analyze` — multipart text or image analysis. The URL route requires consent but responds `501` because fetching is not implemented.
- `GET /api/v1/history` — current development user's HMAC-only history.
- `GET /docs` — local FastAPI OpenAPI documentation.

Example text request from PowerShell:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/analyze" `
  -F "input_type=text" `
  -F "text=The public notice says residents should verify the claim using official sources."
```

Example image request:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/analyze" `
  -F "input_type=image" `
  -F "file=@sample.png;type=image/png"
```

Accepted images are JPEG, PNG, and WEBP, checked by file signature, with a 10 MB limit. Text has a 20,000-character limit. Upload request bodies are bounded and buffered in memory so Starlette's multipart upload spool does not roll accepted files to disk.

## 4. PostgreSQL option

SQLite is the default. To use PostgreSQL 16, start the local container:

```powershell
docker compose up -d postgres
```

In `.env`, set:

```text
DATABASE_URL=postgresql+psycopg://investigaze:investigaze_dev_only@127.0.0.1:5432/investigaze
```

Then run migrations again:

```powershell
python tasks.py migrate
```

The Compose password is for local development only. Do not expose the container outside the local machine or reuse this password.

## 5. Standard project commands

Run these from the repository root with the virtual environment active:

```powershell
python tasks.py setup
python tasks.py migrate
python tasks.py dev
python tasks.py test
python tasks.py lint
python tasks.py types
```

- `setup` installs Python/frontend dependencies and generates API types.
- `migrate` applies Alembic migrations.
- `dev` starts Uvicorn on loopback.
- `test` runs pytest, TypeScript type-checking, and Vitest.
- `lint` runs Ruff static checks and the TypeScript check.
- `types` exports FastAPI's OpenAPI schema and regenerates `frontend/src/types/api.d.ts`.

## 6. Replace a stub module (worked example)

The following illustrates the intended replacement workflow without adding a real detection method. `LexicalModule` currently inherits the explicit no-score behavior from `StubAnalysisModule`:

```python
# Example replacement for backend/app/modules/lexical.py.
# It loads an already-trained artifact; this repository does not train or provide it.
from functools import lru_cache
from pathlib import Path

import joblib

from backend.app.contracts import ModuleName, ModuleResult, ModuleStatus, SignalName
from backend.app.modules.base import StubAnalysisModule


@lru_cache(maxsize=1)
def load_lexical_model(artifact_path: str):
    return joblib.load(artifact_path)


class LexicalModule(StubAnalysisModule):
    name = ModuleName.LEXICAL
    version = "0.2.0"
    requires_text = True

    def __init__(self):
        self.artifact_path = Path("artifacts/lexical/0.2.0/model.joblib")
        self.model = (
            load_lexical_model(str(self.artifact_path.resolve()))
            if self.artifact_path.is_file()
            else None
        )
        self.is_stub = self.model is None

    def skip_reason(self, item):
        reason = super().skip_reason(item)
        if reason is not None:
            return reason
        if self.model is None:
            return "Approved lexical model artifact is unavailable."
        return None

    def run(self, item):
        if self.model is None or item.text is None:
            raise RuntimeError("LexicalModule.run called without its required model/input.")
        classes = list(self.model.classes_)
        if 1 not in classes:
            raise ValueError("The trained classifier must expose positive class label 1.")
        positive_index = classes.index(1)
        probability = float(self.model.predict_proba([item.text])[0][positive_index])
        if not 0.0 <= probability <= 1.0:
            raise ValueError("The classifier returned a probability outside [0, 1].")
        return ModuleResult(
            module=self.name,
            status=ModuleStatus.OK,
            version=self.version,
            is_stub=False,
            signals={SignalName.LEXICAL_DECEPTION: probability},
            warnings=(),
        )
```


This example is executable only after the team has trained, evaluated, and saved the approved scikit-learn artifact at the shown path. Until that artifact exists, the module reports itself as a stub and returns `skipped`; it does not fabricate a score. `joblib` is already in the required `ml` dependency group. In the real integration, keep model loading cached, validate model provenance and output, add module tests and benchmark results, and let the health endpoint stop listing the module only when its real artifact is loaded successfully.

For a module that cannot analyze a particular item, return `ModuleStatus.SKIPPED` with a useful `detail`; do not emit a fallback score. Let the orchestrator isolate runtime failures and keep exception details free of user content.

## 7. Contract and privacy rules

Read [`docs/CONTRACT.md`](docs/CONTRACT.md) before changing shared interfaces and [`docs/OWNERSHIP.md`](docs/OWNERSHIP.md) before editing another developer's area.

Important constraints:

- `gateway/pipeline.py` is the only production factory for `SanitizedInput`.
- Raw text, images, and URLs are not database columns. Only HMAC-SHA256 and non-content metadata are persisted.
- Raw request bodies are bounded and processed in memory. Do not add request/body logging.
- PII, OCR, image sanitation, language, and URL steps are stubs. Their warnings are visible in the result.
- Review storage is disabled while PII scrubbing is stubbed, regardless of consent. Once PII scrubbing is implemented, retention defaults to 7 days and is configurable with `INVESTIGAZE_REVIEW_RETENTION_DAYS`; expired review rows can be purged with `python -m backend.app.db.purge`.
- URL fetching is not implemented and the URL endpoint returns `501`.
- The app refuses to start outside `APP_ENV=dev` while gateway stubs exist.
- Contract changes require leader review and a version bump.

## 8. Datasets, splits, and artifacts

`data/manifest.yaml` is a public-safe template with anonymized source IDs. The actual dataset identities, source URLs, licenses, counts, checksums, and subset definitions are not published here. Keep the completed team manifest outside the repository or in `data/private_manifest.yaml` (ignored by Git). Do not put dataset records, private source lists, or restricted metadata in the public manifest.

`backend/ml/splits.py` owns the common group-aware, label-stratified 70/15/15 split (`seed=42`). Use the same generated split map for every baseline comparison. Generated split maps are ignored by Git because record IDs and group assignments may be confidential.

`backend/ml/metrics.py` owns the shared metrics. `backend/ml/artifacts.py` saves model weights with an audit `metadata.json` under `artifacts/<module>/<version>/`. Dataset files, private manifests, generated splits, local database files, credentials, and model artifacts are excluded from Git. See [`docs/PUBLISHING.md`](docs/PUBLISHING.md) before making the repository public.

The Philippine holdout test-set loader raises `PermissionError` unless `INVESTIGAZE_UNLOCK_TEST=1` is explicitly set. Do not use the held-out test set for tuning.

## 9. Team ownership and collaboration

See [`docs/OWNERSHIP.md`](docs/OWNERSHIP.md) for the file ownership map and each developer's first task. Use one branch per task and pull requests only. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for review and integration rules.

## 10. Current TODO decisions

These have intentionally not been decided by the foundation:

- `TODO(decision)`: calibration method and final fusion feature list.
- `TODO(decision)`: validated verdict thresholds and minimum text length.
- `TODO(decision)`: source rule logic, within the documented one-tier cap.
- `TODO(decision)`: whether stylometry predicts AI authorship, deception, or both.
- `TODO(decision)`: dataset licenses, expected counts, checksums, and subset definitions.

No placeholder threshold or fixture value should be presented as a validated result.
