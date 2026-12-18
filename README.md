# ctf-evaluation-methodology (`ctfeval`)

A zero-dependency Python evaluation engineering framework bridging CTF challenge authoring (inspired by RCSC competition problem setting) to rigorous AI code and reasoning benchmark engineering.

## Package Architecture

| Module | Responsibility |
| --- | --- |
| `src/ctfeval/schema.py` | Strict task specification dataclasses (`ChallengeSpec`, `DifficultyTier`, `AntiAIMeasure`, `ValidationCheck`, `SolveRecord`) with compiled regex and SHA-256 commitment validation. |
| `src/ctfeval/rubric.py` | 6-dimension task-quality and anti-AI-shortcut rubric evaluator (`multi_step_reasoning`, `artifact_bound_verification`, `prompt_ambiguity_avoidance`, `search_resistance`, `reproducibility`, `grading_determinism`). |
| `src/ctfeval/calibration.py` | Statistical difficulty calibration analyzer: expected vs. observed solve-rate drift, upper/lower cohort discrimination index, quadratic/logarithmic/linear dynamic scoring curves, and broken-task anomaly flags. |
| `src/ctfeval/harness.py` | Automated dual-control test runner verifying that reference solvers match flag regex + SHA-256 digest while naive/flawed solvers fail cleanly. |
| `examples/sample_challenges/` | 5 safe, purely educational algorithmic challenges (`crypto`, `web_logic`, `forensics`, `reverse_logic`, `misc_algo`), each with a verified `reference_solve()` and negative-control `naive_solve()`. |

## Quickstart

```bash
python3 -m pip install -e ".[dev]"
pytest -v
```

## Methodology Case Study

- [`docs/CASE_STUDY_CTF_TO_AI_EVAL.md`](docs/CASE_STUDY_CTF_TO_AI_EVAL.md) — Maps CTF authoring, anti-shortcut design, calibration telemetry, and automated verification 1:1 to AI evaluation benchmark engineering (with explicitly labeled synthetic worked examples).

## License

MIT License — see [`LICENSE`](LICENSE).
