# InvestiGaze Data Contract

**Contract version:** `0.1.0`  
**Implementation:** `backend/app/contracts.py`

## Purpose and safety boundary

The contract is the shared interface between the gateway, analysis modules, fusion, verdict rules, API and frontend. Results are advisory decision support. They do not establish fraud, falsity, image manipulation, or authorship.

All models inherit `Strict`: undeclared fields are rejected and instances are immutable. The contract uses Pydantic v2. API responses must match `AnalysisResult`; frontend types are generated from FastAPI's OpenAPI schema.

## Input and module lifecycle

`InputType` accepts `text`, `url`, `image`, and `screenshot`. `ModuleName` identifies the eight independent analysis components. A module returns one of `ok`, `skipped`, or `error`.

A module that cannot run returns `skipped` with a reason. It never returns a made-up score. A module exception is isolated by the orchestrator; its `detail` contains the exception type only, never the exception message or submitted content.

Stubs are deterministic, set `is_stub: true`, and include an explicit `SIMULATED` warning. Stubs do not invent analysis signals.

## Signal domains

| Signal | Contract domain | Interpretation |
|---|---:|---|
| `lexical_deception` | 0 to 1 | Higher is riskier |
| `scam_indicator_count` | 0 or greater | Count, not a probability |
| `stylometry_ai` | 0 to 1 | AI-likeness, not deception |
| `stylometry_deception` | 0 to 1 | Higher is riskier |
| `contextual_ai` | 0 to 1 | AI-likeness, not deception |
| `contextual_deception` | 0 to 1 | Higher is riskier |
| `mean_token_logprob` | 0 or less | Log-probability statistic |
| `burstiness` | Any finite real number | Stylometric statistic |
| `image_tamper` | 0 to 1 | Higher is riskier |
| `clip_similarity` | -1 to 1 | Similarity only; never a risk score |

All numeric signals must be finite. AI-likelihood signals never enter risk-score fusion or the two-risk-family verdict requirement. `clip_similarity` is not a risk measure.

## Text marks and image hotspots

**Text offsets are Unicode code point offsets into `sanitized_text`.** Python string indexing uses code points. JavaScript strings index UTF-16 code units, so the frontend must convert or use the shared `sliceByCodePoints` helper. Emoji are common in advertisements and will break naive JavaScript slicing.

`TextMark.start` is inclusive and `TextMark.end` is exclusive. The range must be non-empty, and an `AnalysisResult` rejects marks that extend past `sanitized_text`.

Hotspot `x`, `y`, `width`, and `height` are normalized fractions from 0 to 1. **Coordinates refer to the image after EXIF orientation has been applied.** The current image gateway is a pass-through stub and does not strip EXIF metadata or transform coordinates.

## Source and attribution records

`Source.similarity` must be finite. `domain_rating` is `trusted`, `untrusted`, or `unlisted`. `simulated` distinguishes fixture/simulated retrieval from a real retrieval operation.

The five `Attribution` values (`chatgpt`, `claude`, `gemini`, `human`, `unknown`) each lie in [0, 1] and must sum to 1 within a tolerance of 0.001. `experimental` is fixed to `true`; attribution must never be presented as proof of authorship.

## Result invariants

- `verdict` is `abstain` if and only if `abstain_reason` is set.
- `risk_score` is null for an abstaining result.
- Risk and AI-likelihood values, when present, are in [0, 1]. They are separate quantities.
- `is_simulated` must be true when a stub module contributes an `ok` result. The API also sets it true while gateway stubs or the stub fuser contribute.
- `contract_version` changes only through an approved contract revision.

## Verdict placeholders

`backend/config/rules.yaml` holds the current placeholder values: `t_low: 0.35`, `t_high: 0.70`, `signal_fire: 0.50`, `scam_count_fire: 1`, and `min_text_chars: 50`. **Every value is PLACEHOLDER, NOT VALIDATED.** The calibration method, final fusion feature list, verdict thresholds, and minimum text length are `TODO(decision)`.

Risk families are `lexical_deception`, `contextual_deception`, `stylometry_deception`, `scam_indicator_count`, and `image_tamper`. AI signals and CLIP similarity do not count. `likely_deceptive` requires the high placeholder threshold and at least two distinct risk families. Short text abstains when no image signal exists. Unsupported language abstains.

The source rule hook currently does nothing. Its future limit is one verdict tier at most; source evidence can never alone create or remove `likely_deceptive`. Source rule logic is `TODO(decision)`.

## Privacy and persistence

`SanitizedInput` is created only by `gateway/pipeline.py`. Raw request bodies are processed in memory, never written to disk, and never logged. HMAC-SHA256 of the raw input is persisted with the HMAC key supplied by the environment. The database has no raw text, image, or URL columns. The schema's `review_items.sanitized_text` field is reserved for a future scrubbed value; review storage is disabled while the PII step is a stub.

## Change control

Changing a field name, type, meaning, unit, or invariant requires the leader's review and a contract version bump. Update the Pydantic model, generated OpenAPI TypeScript types, fixtures, tests, and this document in the same pull request. Avoid silently redefining signal semantics.
