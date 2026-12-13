# Contributing to InvestiGaze

## Branch and pull-request policy

- Use one branch per coherent task. Suggested format: `owner/short-task-name` (for example, `baguis/image-sanitize-stub`).
- Push work to your branch and open a pull request. Do not commit directly to `main` or merge your own pull request without review.
- Keep changes within your owned files. Shared contract, registry, API, database, verdict, and pipeline changes require Brutas/leader review.
- Keep pull requests focused. Include the problem, changed interfaces, test commands/output, limitations, and any `TODO(decision)` items.
- Do not include datasets, raw submissions, private test-set material, model weights, local databases, secrets, or generated artifacts.

## Replacing a stub

1. Read `docs/CONTRACT.md` and the relevant module/gateway owner entry in `docs/OWNERSHIP.md`.
2. Preserve public names and Pydantic contract fields. Propose any interface change separately and obtain leader review plus a contract version bump before merging it.
3. Implement the owner-assigned function/module. Do not silently fetch URLs, persist raw inputs, scrub data incompletely, or create made-up signals.
4. On unsupported or unavailable input, return `skipped` with a non-sensitive reason. On unexpected exceptions, let the orchestrator convert the failure into an isolated module error.
5. Add tests for success, invalid input, unavailable input, privacy, and resource/error handling appropriate to the component.
6. Set `IS_STUB = False` only when the gateway step is actually implemented and tested. For analysis modules, set `is_stub = False` only when a real implementation replaces the stub.
7. Update fixtures/docs and regenerate OpenAPI TypeScript types when public API contracts change.
8. Run from the repository root:

   ```powershell
   python tasks.py test
   python tasks.py lint
   ```

9. Confirm `/api/v1/health` no longer lists the component only after it has been fully implemented. Do not hide an unfinished component from health checks.

## Data and evaluation policy

- All model comparisons use the shared `backend/ml/splits.py` output and `backend/ml/metrics.py` utilities.
- Preserve group separation across train, validation, and test.
- Keep the Philippine test set locked until the designated final evaluation.
- Record dataset terms, provenance, checksums, model versions, library versions, metrics, split hash, seed, and Git commit in artifact metadata.
- Dataset license and counts remain unresolved until independently verified.

## Review checklist

- [ ] Correct owner reviewed the change.
- [ ] No unrelated owner files were changed.
- [ ] Contract fields and signal semantics are unchanged or appropriately versioned.
- [ ] No raw request content enters logs, disk, or database columns.
- [ ] Stub/skip/error behavior is explicit and non-fabricating.
- [ ] Tests cover new behavior and pass locally.
- [ ] README/docs/fixtures are updated when required.
