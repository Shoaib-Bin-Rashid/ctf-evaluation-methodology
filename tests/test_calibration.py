"""Tests for statistical difficulty calibration, discrimination index, and dynamic scoring curves."""

from __future__ import annotations

import pytest

from ctfeval.calibration import (
    CalibrationAnalyzer,
    compute_discrimination_index,
    dynamic_score,
    expected_solve_rate_band,
)
from ctfeval.harness import sha256_flag
from ctfeval.schema import (
    AntiAIMeasure,
    ChallengeCategory,
    ChallengeSpec,
    DifficultyTier,
    SolveRecord,
    ValidationCheck,
)


def _spec_for_tier(cid: str, tier: DifficultyTier) -> ChallengeSpec:
    return ChallengeSpec(
        challenge_id=cid,
        title=f"Challenge {cid}",
        category=ChallengeCategory.MISC_ALGO,
        difficulty=tier,
        prompt="Deterministic evaluation challenge prompt with explicit output flag format.",
        constraints=("Constraint 1.", "Constraint 2."),
        flag_regex=r"^CTFEVAL\{ok\}$",
        expected_flag_sha256=sha256_flag("CTFEVAL{ok}"),
        reasoning_steps=("S1", "S2", "S3"),
        artifacts=("data.bin",),
        anti_ai_measures=(AntiAIMeasure("M1", "bound", "Bound to synthetic artifact data."),),
        validation_checks=(ValidationCheck("V1", "Check", True, True),),
        reference_verifier="mod:solve",
        base_points=500,
        min_points=100,
    )


def test_dynamic_score_monotonic_decrease_quadratic() -> None:
    p0 = dynamic_score(500, 100, solves=0, decay=20, curve="quadratic")
    p1 = dynamic_score(500, 100, solves=1, decay=20, curve="quadratic")
    p10 = dynamic_score(500, 100, solves=10, decay=20, curve="quadratic")
    p30 = dynamic_score(500, 100, solves=30, decay=20, curve="quadratic")
    assert p0 == 500
    assert p1 == 500
    assert 100 < p10 < 500
    assert p30 == 100


def test_dynamic_score_linear_and_logarithmic_curves() -> None:
    lin = dynamic_score(500, 100, solves=11, decay=20, curve="linear")
    log = dynamic_score(500, 100, solves=11, decay=20, curve="logarithmic")
    assert lin == 300
    assert 100 < log < 500
    # Logarithmic drops faster early than linear/quadratic
    assert log < lin


def test_dynamic_score_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        dynamic_score(500, 100, solves=-1, decay=20)
    with pytest.raises(ValueError):
        dynamic_score(500, 100, solves=5, decay=0)
    with pytest.raises(ValueError):
        dynamic_score(100, 200, solves=5, decay=20)


def test_expected_solve_rate_bands_decrease_with_difficulty() -> None:
    tiers = [
        DifficultyTier.INTRODUCTORY,
        DifficultyTier.EASY,
        DifficultyTier.MEDIUM,
        DifficultyTier.HARD,
        DifficultyTier.EXPERT,
    ]
    midpoints = [sum(expected_solve_rate_band(t)) / 2.0 for t in tiers]
    assert midpoints == sorted(midpoints, reverse=True)


def test_discrimination_index_positive_for_well_behaved_item() -> None:
    records = [
        SolveRecord("C1", f"s{i}", solved=(i >= 6), attempts=1, duration_seconds=60.0, cohort_total_score=float(i * 100))
        for i in range(12)
    ]
    disc = compute_discrimination_index(records)
    assert disc == 1.0


def test_discrimination_index_negative_when_lower_cohort_outperforms_upper() -> None:
    records = [
        SolveRecord("C1", f"s{i}", solved=(i < 4), attempts=1, duration_seconds=60.0, cohort_total_score=float(i * 100))
        for i in range(12)
    ]
    disc = compute_discrimination_index(records)
    assert disc == -1.0


def test_calibration_flags_well_calibrated_challenge_clean() -> None:
    spec = _spec_for_tier("C-MED", DifficultyTier.MEDIUM)
    # 4 out of 10 solved (0.40 inside 0.22..0.52), top scorers solved it.
    records = [
        SolveRecord("C-MED", f"u{i}", solved=(i >= 6), attempts=1, duration_seconds=120.0 + i, cohort_total_score=float(i * 50))
        for i in range(10)
    ]
    cal = CalibrationAnalyzer().analyze_challenge(spec, records)
    assert cal.observed_solve_rate == 0.4
    assert cal.discrimination_index > 0.5
    assert cal.anomaly_flags == ()
    assert cal.median_solve_seconds is not None


def test_calibration_flags_too_easy_challenge() -> None:
    spec = _spec_for_tier("C-HARD", DifficultyTier.HARD)
    records = [
        SolveRecord("C-HARD", f"u{i}", solved=(i >= 2), attempts=1, duration_seconds=30.0, cohort_total_score=float(i * 10))
        for i in range(10)
    ]
    cal = CalibrationAnalyzer().analyze_challenge(spec, records)
    assert "TOO_EASY" in cal.anomaly_flags


def test_calibration_flags_potentially_broken_challenge() -> None:
    spec = _spec_for_tier("C-BROKEN", DifficultyTier.MEDIUM)
    records = [
        SolveRecord("C-BROKEN", f"u{i}", solved=False, attempts=4, duration_seconds=900.0, cohort_total_score=float(i * 10))
        for i in range(10)
    ]
    cal = CalibrationAnalyzer().analyze_challenge(spec, records)
    assert "POTENTIALLY_BROKEN" in cal.anomaly_flags
    assert "TOO_HARD" in cal.anomaly_flags
    assert cal.median_solve_seconds is None


def test_calibration_flags_negative_discrimination() -> None:
    spec = _spec_for_tier("C-NEG", DifficultyTier.MEDIUM)
    records = [
        SolveRecord("C-NEG", f"u{i}", solved=(i < 4), attempts=2, duration_seconds=100.0, cohort_total_score=float(i * 10))
        for i in range(10)
    ]
    cal = CalibrationAnalyzer().analyze_challenge(spec, records)
    assert "NEGATIVE_DISCRIMINATION" in cal.anomaly_flags


def test_calibration_flags_insufficient_data() -> None:
    spec = _spec_for_tier("C-NEW", DifficultyTier.EASY)
    cal = CalibrationAnalyzer().analyze_challenge(spec, [])
    assert cal.anomaly_flags == ("INSUFFICIENT_DATA",)
    assert cal.current_dynamic_points == spec.base_points


def test_analyze_suite_aggregates_flagged_challenges() -> None:
    s1 = _spec_for_tier("C-OK", DifficultyTier.MEDIUM)
    s2 = _spec_for_tier("C-EMPTY", DifficultyTier.HARD)
    records = [
        SolveRecord("C-OK", f"u{i}", solved=(i >= 6), attempts=1, duration_seconds=80.0, cohort_total_score=float(i * 10))
        for i in range(10)
    ]
    suite = CalibrationAnalyzer().analyze_suite([s1, s2], records)
    assert len(suite.challenges) == 2
    assert suite.flagged_challenges == ("C-EMPTY",)
