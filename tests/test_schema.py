"""Tests for ChallengeSpec, AntiAIMeasure, ValidationCheck, and SolveRecord schema validation."""

from __future__ import annotations

import pytest

from ctfeval.harness import sha256_flag
from ctfeval.schema import (
    AntiAIMeasure,
    ChallengeCategory,
    ChallengeSpec,
    DifficultyTier,
    SolveRecord,
    ValidationCheck,
)


def _valid_spec(**overrides: object) -> ChallengeSpec:
    base: dict[str, object] = {
        "challenge_id": "EVAL-TEST-01",
        "title": "Sample Evaluation Task",
        "category": ChallengeCategory.CRYPTO,
        "difficulty": DifficultyTier.MEDIUM,
        "prompt": "Compute the deterministic digest from the artifact and emit flag format CTFEVAL{ok}.",
        "constraints": ("ASCII input only.", "Output must match CTFEVAL{ok}."),
        "flag_regex": r"^CTFEVAL\{[a-z]+\}$",
        "expected_flag_sha256": sha256_flag("CTFEVAL{ok}"),
        "reasoning_steps": ("Parse artifact", "Transform", "Emit flag"),
        "artifacts": ("artifact.json",),
        "anti_ai_measures": (
            AntiAIMeasure("A-1", "artifact_bound", "Requires inspecting local synthetic artifact."),
        ),
        "validation_checks": (ValidationCheck("V-1", "Reference passes and naive fails", True, True),),
        "reference_verifier": "pkg.mod:reference_solve",
    }
    base.update(overrides)
    return ChallengeSpec(**base)  # type: ignore[arg-type]


def test_valid_challenge_spec_compiles_flag_regex() -> None:
    spec = _valid_spec()
    pattern = spec.compiled_flag_pattern()
    assert pattern.fullmatch("CTFEVAL{ok}") is not None
    assert pattern.fullmatch("BAD{ok}") is None


def test_challenge_spec_rejects_short_prompt() -> None:
    with pytest.raises(ValueError, match="at least 20 characters"):
        _valid_spec(prompt="Too short")


def test_challenge_spec_rejects_empty_constraints() -> None:
    with pytest.raises(ValueError, match="at least one explicit prompt constraint"):
        _valid_spec(constraints=())


def test_challenge_spec_rejects_invalid_regex() -> None:
    with pytest.raises(ValueError, match="Invalid flag_regex"):
        _valid_spec(flag_regex="[unclosed")


def test_challenge_spec_rejects_invalid_sha256_digest() -> None:
    with pytest.raises(ValueError, match="64-character SHA-256"):
        _valid_spec(expected_flag_sha256="not-a-valid-sha256")


def test_challenge_spec_rejects_invalid_points_bounds() -> None:
    with pytest.raises(ValueError, match="min_points <= base_points"):
        _valid_spec(base_points=100, min_points=200)


def test_anti_ai_measure_rejects_short_description() -> None:
    with pytest.raises(ValueError, match="at least 10 characters"):
        AntiAIMeasure("A-1", "control", "short")


def test_validation_check_rejects_empty_fields() -> None:
    with pytest.raises(ValueError, match="check_id"):
        ValidationCheck("", "desc")
    with pytest.raises(ValueError, match="description"):
        ValidationCheck("V-1", "   ")


def test_solve_record_validation() -> None:
    rec = SolveRecord("EVAL-1", "solver-a", True, 2, 45.5, 1200.0)
    assert rec.solved is True
    with pytest.raises(ValueError, match="attempts"):
        SolveRecord("EVAL-1", "solver-a", True, 0, 10.0, 100.0)
    with pytest.raises(ValueError, match="duration_seconds"):
        SolveRecord("EVAL-1", "solver-a", True, 1, -1.0, 100.0)


def test_challenge_spec_rejects_empty_reference_verifier() -> None:
    with pytest.raises(ValueError, match="reference_verifier"):
        _valid_spec(reference_verifier="   ")
