# Manuscript and Evidence Audit — 19 December 2026

## Scope and files

This report reviews the December 2026 Google Docs PDF manuscript at `paper/Research_Paper.pdf` against the original and rerun experimental records in `evidence/concurrency_pilot_verified.zip`. It evaluates the current Stage I controlled-reference pilot, **not** the proposed but unexecuted Stage II LLM-generation campaign.

## Reproducibility and record checks

- The evidence ZIP passed an archive integrity test with no corrupt member.
- The original and rerun trial records were parsed and re-evaluated with the archived `audit.py`. Recalculated classifications agreed with the stored trial classifications.
- Original controlled `results/trials.jsonl`: **492 cases**, comprising 480 workload trials and 12 invalid-input checks, **2,412 requests**. Classifications: 392 passes, 100 verified violations.
- Original exploratory `results/unforced_trials.jsonl`: **120 cases**, **600 requests**. Classifications: 23 passes, 97 violations.
- Rerun controlled: **492 cases**, **2,412 requests**, 392 passes, 100 violations.
- Rerun unforced: **120 cases**, **600 requests**, 45 passes, 75 violations.
- Across the original and rerun evidence: **1,224 cases** and **6,024 requests**.
- Within the faulty controlled references, the originally reported **100/120** violations reproduced exactly. Protected concurrent references showed **0/120** violations; sequential workloads showed **0/240** violations in each execution.
- The original faulty unforced violations **97/120** differed from the rerun's **75/120**. Environment and runtime dependencies differed, so this variation cannot be attributed solely to scheduling.
- The bundle contains six oracle self-checks, manifest hashes, environments, raw JSONL records, summaries and reproduction logs. The repository includes the complete ZIP as a binary artifact.

## Structural and layout checks

- The current PDF exports as **28 A4 pages** with text content and a conventional abstract, contents page, eight main sections and 11 bibliography entries.
- The contents page includes working document-navigation links. The references include clickable external links.
- The export has a relatively sparse penultimate page preceding the references, and no visible running page numbers. These are editorial/layout improvement opportunities, **not** evidence defects.
- The paper distinguishes the executed SQLite/in-process reference pilot from the proposed PostgreSQL/LLM-generated code experiment. No independent model-generation campaign has been conducted.
- The manuscript's section 5.6 now links to this public GitHub repository and the archived trial-level evidence stored under `evidence/`.

## Literature review checks

- Citations cover database/application concurrency integrity, stateful REST API testing, backend generation benchmarking, concurrent code generation and specification explicitness.
- Citation [7] has been updated from the preprint-only form to the 2026 ISSTA/Proceedings of the ACM on Software Engineering publication: DOI `10.1145/3832286`.
- Before journal submission, verify every publication's final author order, page range, volume, issue and reported benchmark metric against publisher metadata, and apply a single prescribed bibliographic style.

## Interpretation and academic cautions

1. **Constructed controls are not model samples.** All six implementations are intentionally selected, so measured percentages are reference-test outcomes rather than estimates of LLM-generated defect prevalence.
2. **Controlled interleaving is injected.** The faulty reference deliberately uses a synchronization barrier to induce the targeted stale-read mechanism; the protected implementation is not subjected to the same internal barrier. This is oracle validation, not a causal comparison of production concurrency mechanisms.
3. **State oracle is not independently blinded.** The code and oracle originate within the same research workflow. Auditing archived classifications with that same oracle confirms consistency but cannot independently prove complete oracle correctness; separate manual specification review is needed.
4. **Real deployments are untested.** SQLite, in-process ASGI requests, fixed synthetic fixtures and short request batches do not establish PostgreSQL, networked or distributed-service performance.
5. **Future work remains open.** The planned 120 independent code-generation attempts and the A/B specification comparison must not be described as completed.
6. **No finite pass implies exhaustive correctness.** The absence of a detected invariant violation does not prove all possible executions are safe.

## Review conclusion

The reported Stage I trial counts and the central controlled-versus-unforced observations are internally consistent with the archived records. The paper is a defensible descriptive **controlled pilot** when presented with its explicit limitations. Independent scientific review, final formatting against the institution's template, and confirmation of every bibliography record remain appropriate before formal publication. This review is not a claim of independent peer review, a runtime code-safety certification or proof of production correctness.
