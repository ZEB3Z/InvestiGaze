# Team Ownership

The foundation is maintained by Brutas. Each owner should work on their assigned files and use the shared contract rather than changing another owner's interface in isolation.

| Owner | Owned files / areas | First task after foundation |
|---|---|---|
| **Brutas** (leader; GitHub `ZEB3Z`) | Contracts, orchestrator, rules, registry, API, DB, gateway pipeline, PII/language steps, lexical/contextual/word-marks modules, shared ML utilities, configuration, CI and project coordination | Review the foundation, lock contract version `0.1.0`, then coordinate contract changes through pull requests. |
| **Baguis** | `gateway/ocr.py`, `gateway/image_sanitize.py`, `modules/image_forensics.py`, `modules/consistency.py`, corresponding tests | Replace OCR and image-sanitization stubs with isolated implementations that preserve input privacy and the documented post-EXIF coordinate convention. |
| **Dioso** | `gateway/url_guard.py`, `modules/retrieval.py`, `modules/fusion.py`, corresponding tests | Propose URL safety policy and retrieval/fusion interfaces; do not enable fetching until consent, domain policy, timeout, redirect, and SSRF tests exist. |
| **Ocampo** | `modules/stylometry.py`, `modules/attribution.py`, `frontend/` | Build frontend components against the fixtures and generated API types; agree on whether stylometry predicts AI authorship, deception, or both (`TODO(decision)`). |

## Parallel-work rules

1. Work only in your owned paths unless the owner explicitly agrees to a shared change.
2. Every shared-interface change starts with a proposal and leader review.
3. Use one task branch and one pull request per coherent change.
4. Do not commit datasets, raw submissions, model weights, private test-set records, local databases, or generated artifacts.
5. Add tests for every replacement stub and keep the health endpoint accurate.
6. Never merge a real module that fabricates output on missing/unsupported input; return `skipped` instead.

## Cross-owner integration points

- Every analysis module implements `AnalysisModule` and returns `ModuleResult`.
- All module results use contract signal names and domains.
- The orchestrator handles latency and per-module failures.
- Fusion consumes only documented module results and keeps AI-likelihood separate from risk.
- Frontend offsets use Unicode code points, not raw JavaScript UTF-16 indices.
- Contract changes require leader review and a version bump.
