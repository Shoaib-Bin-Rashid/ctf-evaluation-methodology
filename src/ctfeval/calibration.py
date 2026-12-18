"""Statistical difficulty calibration, discrimination analysis, and dynamic CTF scoring curves."""

from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import median
from typing import Literal

from ctfeval.schema import ChallengeSpec, DifficultyTier, SolveRecord

DecayCurve = Literal["quadratic", "logarithmic", "linear"]

# Target observed solve-rate windows (low, high) by difficulty tier.
_TIER_SOLVE_BANDS: dict[DifficultyTier, tuple[float, float]] = {
    DifficultyTier.INTRODUCTORY: (0.75, 0.98),
    DifficultyTier.EASY: (0.50, 0.78),
    DifficultyTier.MEDIUM: (0.22, 0.52),
    DifficultyTier.HARD: (0.06, 0.25),
    DifficultyTier.EXPERT: (0.01, 0.08),
}


def expected_solve_rate_band(tier: DifficultyTier) -> tuple[float, float]:
    """Return expected (min_rate, max_rate) solve band for a DifficultyTier."""
    return _TIER_SOLVE_BANDS[tier]


def dynamic_score(
    base_points: int,
    min_points: int,
    solves: int,
    decay: int = 25,
    curve: DecayCurve = "quadratic",
) -> int:
    """Compute CTF dynamic point value given solve count and decay curve."""
    if base_points <= 0 or min_points <= 0 or min_points > base_points:
        raise ValueError("Require 0 < min_points <= base_points.")
    if solves < 0:
        raise ValueError("solves must be >= 0.")
    if decay <= 0:
        raise ValueError("decay must be > 0.")

    effective_solves = max(solves - 1, 0)
    span = base_points - min_points
    if curve == "quadratic":
        raw = base_points - span * ((effective_solves / decay) ** 2)
    elif curve == "linear":
        raw = base_points - span * (effective_solves / decay)
    elif curve == "logarithmic":
        raw = base_points - span * (math.log1p(effective_solves) / math.log1p(decay))
    else:
        raise ValueError(f"Unsupported decay curve: '{curve}'")

    return max(min_points, min(base_points, int(round(raw))))


def compute_discrimination_index(records: list[SolveRecord]) -> float:
    """Compute upper-27% vs. lower-27% cohort discrimination index in [-1.0, 1.0]."""
    if len(records) < 4:
        return 0.0
    ordered = sorted(records, key=lambda r: r.cohort_total_score)
    bucket_size = max(1, int(round(len(ordered) * 0.27)))
    lower = ordered[:bucket_size]
    upper = ordered[-bucket_size:]
    lower_rate = sum(1 for r in lower if r.solved) / len(lower)
    upper_rate = sum(1 for r in upper if r.solved) / len(upper)
    return round(upper_rate - lower_rate, 4)


@dataclass(frozen=True)
class ChallengeCalibration:
    """Calibration statistics and anomaly flags for one challenge."""

    challenge_id: str
    difficulty: DifficultyTier
    participant_count: int
    solve_count: int
    observed_solve_rate: float
    expected_band: tuple[float, float]
    solve_rate_drift: float
    discrimination_index: float
    median_solve_seconds: float | None
    current_dynamic_points: int
    anomaly_flags: tuple[str, ...]


@dataclass(frozen=True)
class SuiteCalibrationReport:
    """Aggregated calibration metrics across a benchmark or competition suite."""

    challenges: tuple[ChallengeCalibration, ...]
    mean_abs_drift: float
    mean_discrimination: float
    flagged_challenges: tuple[str, ...]


class CalibrationAnalyzer:
    """Analyzes solve telemetry for difficulty drift, discrimination, and broken tasks."""

    def __init__(self, decay: int = 25, curve: DecayCurve = "quadratic") -> None:
        self.decay = decay
        self.curve: DecayCurve = curve

    def analyze_challenge(
        self, spec: ChallengeSpec, records: list[SolveRecord]
    ) -> ChallengeCalibration:
        matched = [r for r in records if r.challenge_id == spec.challenge_id]
        band = expected_solve_rate_band(spec.difficulty)
        midpoint = (band[0] + band[1]) / 2.0

        if not matched:
            return ChallengeCalibration(
                challenge_id=spec.challenge_id,
                difficulty=spec.difficulty,
                participant_count=0,
                solve_count=0,
                observed_solve_rate=0.0,
                expected_band=band,
                solve_rate_drift=round(0.0 - midpoint, 4),
                discrimination_index=0.0,
                median_solve_seconds=None,
                current_dynamic_points=spec.base_points,
                anomaly_flags=("INSUFFICIENT_DATA",),
            )

        solves = [r for r in matched if r.solved]
        solve_count = len(solves)
        obs_rate = round(solve_count / len(matched), 4)
        drift = round(obs_rate - midpoint, 4)
        disc = compute_discrimination_index(matched)
        med_time = round(median([r.duration_seconds for r in solves]), 2) if solves else None
        points = dynamic_score(
            spec.base_points, spec.min_points, solve_count, decay=self.decay, curve=self.curve
        )

        flags: list[str] = []
        if len(matched) < 5:
            flags.append("INSUFFICIENT_DATA")
        else:
            if solve_count == 0 and sum(r.attempts for r in matched) >= len(matched) * 2:
                flags.append("POTENTIALLY_BROKEN")
            if obs_rate > band[1]:
                flags.append("TOO_EASY")
            elif obs_rate < band[0]:
                flags.append("TOO_HARD")
            if disc < 0.0:
                flags.append("NEGATIVE_DISCRIMINATION")
            elif 0.0 < obs_rate < 1.0 and disc < 0.15:
                flags.append("LOW_DISCRIMINATION")

        return ChallengeCalibration(
            challenge_id=spec.challenge_id,
            difficulty=spec.difficulty,
            participant_count=len(matched),
            solve_count=solve_count,
            observed_solve_rate=obs_rate,
            expected_band=band,
            solve_rate_drift=drift,
            discrimination_index=disc,
            median_solve_seconds=med_time,
            current_dynamic_points=points,
            anomaly_flags=tuple(flags),
        )

    def analyze_suite(
        self, specs: list[ChallengeSpec], records: list[SolveRecord]
    ) -> SuiteCalibrationReport:
        results = tuple(self.analyze_challenge(spec, records) for spec in specs)
        if not results:
            return SuiteCalibrationReport((), 0.0, 0.0, ())
        mean_abs_drift = round(sum(abs(c.solve_rate_drift) for c in results) / len(results), 4)
        mean_disc = round(sum(c.discrimination_index for c in results) / len(results), 4)
        flagged = tuple(c.challenge_id for c in results if c.anomaly_flags)
        return SuiteCalibrationReport(
            challenges=results,
            mean_abs_drift=mean_abs_drift,
            mean_discrimination=mean_disc,
            flagged_challenges=flagged,
        )
