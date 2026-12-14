# Split Evidence

An interactive review desk for preprocessing and repeated-test evidence, related to Maini and colleagues’ *LLM Dataset Inference*. [Open the desk](https://harsh23kashyap.github.io/split-evidence/) · [Findings](FINDINGS.md) · [Protocol](PROTOCOL.md).

The application offers three practical reviews: inspect ten p-values with exact threshold arithmetic, compare native and guarded preprocessing fixtures, and trace row identities through independent column deletion. Export contains the complete selected fixture, not just the visible window. Inputs stay in the browser.

Across 420 authored scalar configurations, 355 nonempty cases returned in both implementations; 98 returned different multisets. These are configuration counts, including deliberately duplicated empty inputs, not independent natural datasets. The optional per-feature deletion path mixed 1,103 of 1,199 restacked rows across five authored matrices. Joint removal preserved identity but retained fewer rows; the stronger no-trimming control also preserved identity. This does not establish a failure of the paper’s selected final-score pipeline.

A separate 52,766-case mathematical census compares Equation 2 with established maximum-p and Bonferroni controls. Their purposes and power differ. Maximum-p is not universally stronger. Eight deliberately tiny probability stresses expose cancellation in our literal floating translation; the stable implementation passes the registered tolerance. This is not evidence that an author implementation failed on these inputs.

No model forward passes, natural-data detection experiments, general calibration proof, privacy guarantee or legal ownership test were performed. The incoming Cornell Tech appointment begins in January 2027. The full selected preprint was read, published prose changes were reviewed, and relevant code was pinned; this is not a comprehensive later-literature survey.

## Run locally

Python 3.12+ and Node 24 are used in CI. The first recorded local run used Python 3.14.7 and NumPy 2.4.4. No model, GPU or token is needed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python verify_release.py
python3 -m http.server 8000 --directory site
```

Open http://127.0.0.1:8000/ . Never run study.py against the original results directory: it refuses to overwrite it. reproduce.py creates a temporary input-attested Git directory and validates a fresh complete census. It currently requires all nine scientific bodies to match exactly on the tested runtime. The first same-Mac reproduction passed. First Linux CI stopped on raw scalar byte inequality before deployment; that failed run remains preserved. The supplemental [portability review](PORTABILITY_REVIEW.md) implements the already registered cross-platform numerical and native tie-multiset contract and preserves complete fresh results separately. Cross-platform bit identity is not claimed.

READING.md is an immutable reading-time ledger; its last entry predates the protocol and outcomes. Current completed scientific evidence is in FINDINGS.md and the receipts below.

## Evidence

- PROTOCOL.md: prospectively frozen inputs, endpoints and tolerances.
- results/: untouched first outputs, expected native exceptions, execution provenance and terminal state.
- independent-check.json: first independent check, retained unchanged.
- independent-check-coverage.json and qa/CHECKER_COVERAGE_FOLLOWUP.md: enhanced coverage over unchanged outcomes, with the first checker preserved in executed/.
- SOURCE_EXECUTION.json: maps first-executed source hashes to retained current or archived files; the public snapshot has a different history.
- FRESH_REPRODUCTION.json: original local fresh reproduction receipt.
- SCIENTIFIC_SEAL.json and WEBSITE_RELEASE.json: separate scientific and application file hashes.
- check_browser_math.mjs: all saved native fixture projections, 474,894 values and 474,894 exact decisions, all 43,758 canonical grid IDs, and invalid-input guards.

Native local QA covered all scalar modes, lengths and patterns; normalization choices and explicit nonfinite results; all row sizes and stages; exact p-value boundaries and invalid states; actual complete exports; finite playback; phone/tablet layouts and real 404/retry. The missing-data check initially encountered browser caching; no-store fetch now exposes actual availability and recovery. Manual spoken screen-reader, OS reduced-motion emulation, 200% zoom, exhaustive SVG/contrast inspection and external usability remain gaps. Hosted proof and first performance responses are recorded separately after release.

Original authored code is MIT licensed. Source credit and required notices remain in THIRD_PARTY_NOTICES.md and vendor/LICENSE.
