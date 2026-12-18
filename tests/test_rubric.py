"""Tests for the 6-dimension anti-AI-solving and task-quality rubric evaluator."""

from __future__ import annotations

import pytest

from ctfeval.harness import sha256_flag
from ctfeval.rubric import RubricEvaluator, RubricVerdict
from ctfeval.schema import (
    AntiAIMeasure,
    ChallengeCategory,
    ChallengeSpec,
    DifficultyTier,
    ValidationCheck,
)
from examples.sample_challenges import ALL_CHALLENGES


def _build_spec(**overrides: object) -> ChallengeSpec:
    base: dict[str, object] = {
        "challenge_id": "RUBRIC-01",
        "title": "High-Quality Task",
        "category": ChallengeCategory.MISC_ALGO,
        "difficulty": DifficultyTier.MEDIUM,
        "prompt": (
            "Analyze the attached synthetic graph artifact and output the exact shortest path "
            "cost in required flag format CTFEVAL{ok}."
        ),
        "constraints": (
            "Weights are positive integers.",
            "Output format must match ^CTFEVAL\\{[a-z]+\\}$.",
        ),
        "flag_regex": r"^CTFEVAL\{[a-z]+\}$",
        "expected_flag_sha256": sha256_flag("CTFEVAL{ok}"),
        "reasoning_steps": ("Step 1", "Step 2", "Step 3", "Step 4"),
        "artifacts": ("graph.json", "weights.csv"),
        "anti_ai_measures": (
            AntiAIMeasure("M-1", "greedy_trap", "Greedy shortcut produces wrong path cost.", True),
            AntiAIMeasure("M-2", "artifact_binding", "Graph weights are bound to synthetic artifact.", True),
            AntiAIMeasure("M-3", "exact_digest", "Output is checked against SHA-256 digest.", True),
        ),
        "validation_checks": (
            ValidationCheck("C-1", "Reference passes and naive greedy fails", True, True),
        ),
        "reference_verifier": "demo:solve",
        "deterministic_seed": 42,
    }
    base.update(overrides)
    return ChallengeSpec(**base)  # type: ignore[arg-type]


def test_high_quality_spec_scores_release_ready() -> None:
    report = RubricEvaluator().evaluate(_build_spec())
    assert report.verdict == RubricVerdict.RELEASE_READY
    assert report.weighted_score == 100.0
    assert len(report.dimensions) == 6
    assert report.blocking_issues == ()


def test_ambiguous_prompt_reduces_clarity_score() -> None:
    spec = _build_spec(
        prompt="Maybe inspect the data and approximately guess the answer somehow, etc."
    )
    report = RubricEvaluator().evaluate(spec)
    assert report.score_for("prompt_ambiguity_avoidance") < 2.5


def test_missing_artifacts_triggers_blocking_rejection() -> None:
    spec = _build_spec(artifacts=())
    report = RubricEvaluator().evaluate(spec)
    assert report.verdict == RubricVerdict.REJECT
    assert any("artifact_bound_verification" in b for b in report.blocking_issues)


def test_single_step_task_triggers_blocker() -> None:
    spec = _build_spec(reasoning_steps=("Only one step",))
    report = RubricEvaluator().evaluate(spec)
    assert report.verdict == RubricVerdict.REJECT
    assert report.score_for("multi_step_reasoning") == 1.5


def test_no_anti_ai_measures_scores_zero_search_resistance() -> None:
    spec = _build_spec(anti_ai_measures=())
    report = RubricEvaluator().evaluate(spec)
    assert report.score_for("search_resistance") == 0.0
    assert report.verdict == RubricVerdict.REJECT


def test_missing_negative_control_and_seed_yields_needs_revision() -> None:
    spec = _build_spec(
        reasoning_steps=("Step 1", "Step 2"),
        anti_ai_measures=(
            AntiAIMeasure("M-1", "artifact_binding", "Uses synthetic artifact data.", True),
        ),
        validation_checks=(ValidationCheck("C-1", "Positive check only", True, False),),
        deterministic_seed=None,
    )
    report = RubricEvaluator().evaluate(spec)
    assert report.verdict == RubricVerdict.NEEDS_REVISION
    assert 60.0 <= report.weighted_score < 80.0


def test_unknown_dimension_lookup_raises_key_error() -> None:
    report = RubricEvaluator().evaluate(_build_spec())
    with pytest.raises(KeyError):
        report.score_for("nonexistent_dim")


def test_all_five_sample_challenges_are_release_ready() -> None:
    evaluator = RubricEvaluator()
    for spec, _ref, _naive in ALL_CHALLENGES:
        report = evaluator.evaluate(spec)
        assert report.verdict == RubricVerdict.RELEASE_READY, (
            f"{spec.challenge_id} got {report.verdict} ({report.weighted_score}): {report.blocking_issues}"
        )
        assert report.weighted_score >= 90.0
