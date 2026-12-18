# Case Study: Mapping CTF Problem Authoring to AI Evaluation Benchmark Engineering

## 1. Motivation & Domain Bridge

Designing high-signal Capture The Flag (CTF) challenges — such as collegiate competition authoring inspired by RCSC-style problem setting — solves the exact same engineering failure modes encountered when building modern AI code and reasoning benchmarks:

| CTF Problem-Setting Discipline | 1:1 Equivalent in AI Evaluation Engineering | Implemented in `ctfeval` |
| --- | --- | --- |
| Unambiguous problem statement & strict flag format | Zero-ambiguity task prompts & machine-checkable output contracts | `ctfeval.schema.ChallengeSpec` |
| Preventing unintended shortcuts, Googleable trivia, or one-shot guesses | Contamination resistance, search resistance & multi-step reasoning depth | `ctfeval.rubric.RubricEvaluator` |
| Difficulty tiering & dynamic scoring decay | Benchmark stratification, solve-rate drift tracking & item discrimination | `ctfeval.calibration.CalibrationAnalyzer` |
| Pre-competition author solve script + broken-attempt verification | Automated positive-control + negative-control grading harness | `ctfeval.harness.VerificationHarness` |

---

## 2. Structural Failure Modes in Both Domains

1. **Specification Ambiguity (False Negatives):** If a prompt omits tie-breaking rules, casing, delimiter rules, or boundary semantics (`>` vs `>=`), competent solvers fail for formatting reasons rather than reasoning deficits. `ChallengeSpec` enforces explicit constraints and compiled regex contracts before a task enters review.
2. **Shortcut Collapse (False Positives):** If a task relies on well-known textbook ciphers, static strings, or greedy heuristics, both LLMs and pattern-matching scripts solve it without genuine multi-step reasoning. `RubricEvaluator` scores 6 explicit dimensions (`multi_step_reasoning`, `artifact_bound_verification`, `prompt_ambiguity_avoidance`, `search_resistance`, `reproducibility`, `grading_determinism`) and rejects any task whose minimum dimension drops below `2.0/5.0`.
3. **Unverified Grading & Broken Tasks:** Shipping a task without empirically proving that (a) a deterministic reference solver passes AND (b) a plausible flawed/naive solver fails produces noisy benchmark scores. `VerificationHarness` validates both controls against SHA-256 flag commitments so answer keys never need to be stored in plaintext inside metadata.
4. **Miscalibrated Difficulty & Negative Discrimination:** A task labeled `HARD` that 80% of cohorts solve wastes evaluation budget; worse, a task with negative discrimination (stronger cohorts solve it less often than weaker cohorts) usually indicates a trick requirement or broken verifier.

---

## 3. Worked Calibration Analysis (Synthetic Illustrative Example)

> **Important Disclosure:** All numbers in the table below are **100% synthetic illustrative data** constructed solely to demonstrate how `ctfeval.calibration` detects difficulty drift, discrimination anomalies, and broken tasks. They do **not** represent real historical competition logs or actual participant counts.

Suppose a synthetic cohort of 20 evaluated solvers attempts four tasks with dynamic scoring parameters `base_points=500`, `min_points=100`, `decay=20`, `curve="quadratic"`:

| Synthetic Task | Target Tier | Expected Solve Band | Synthetic Observed Rate | Drift vs. Midpoint | Upper/Lower Discrimination | Automated Flags |
| --- | --- | --- | --- | --- | --- | --- |
| `SYNTH-EASY-1` | `easy` | `0.50 – 0.78` | `0.65` (13/20) | `+0.01` | `+0.60` | None (well-calibrated) |
| `SYNTH-MED-2` | `medium` | `0.22 – 0.52` | `0.85` (17/20) | `+0.48` | `+0.20` | `TOO_EASY` |
| `SYNTH-HARD-3` | `hard` | `0.06 – 0.25` | `0.00` (0/20, 48 attempts) | `-0.155` | `0.00` | `POTENTIALLY_BROKEN`, `TOO_HARD` |
| `SYNTH-REV-4` | `medium` | `0.22 – 0.52` | `0.40` (8/20) | `+0.03` | `-0.40` | `NEGATIVE_DISCRIMINATION` |

### Actionable Engineering Triage from Telemetry

- **`SYNTH-EASY-1`**: Healthy drift (`+0.01`) and strong positive discrimination (`+0.60`) — retain in benchmark suite.
- **`SYNTH-MED-2`**: `TOO_EASY` indicates either an unintended shortcut or an overly generous tier label — audit against `RubricEvaluator` or re-tier to `introductory`/`easy`.
- **`SYNTH-HARD-3`**: Zero solves despite high attempt volume (`POTENTIALLY_BROKEN`) — immediately re-run `VerificationHarness` against the live artifact environment to rule out broken deployment or mismatched digest.
- **`SYNTH-REV-4`**: Observed rate sits inside the expected band, yet `NEGATIVE_DISCRIMINATION` (`-0.40`) reveals that top-scoring solvers failed while lower-scoring solvers succeeded — classic symptom of an ambiguous edge case or inverted specification constraint.

---

## 4. Recommended Release Pipeline for AI Evaluation Tasks

1. **Author & Specify:** Express task metadata, prompt constraints, flag regex, and SHA-256 digest in `ChallengeSpec`.
2. **Rubric Gate:** Run `RubricEvaluator().evaluate(spec)` and require `RubricVerdict.RELEASE_READY` (`>= 80/100` with zero dimension blockers).
3. **Dual-Control Empirical Harness:** Run `VerificationHarness().verify_challenge(spec, reference_solve, naive_solve)` in CI to prove positive solvability and negative-control rejection.
4. **Pilot Calibration:** Collect pilot telemetry as `SolveRecord` entries and run `CalibrationAnalyzer().analyze_suite(...)` to catch drift, low discrimination, or broken tasks before benchmark release.
