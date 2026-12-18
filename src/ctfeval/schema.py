"""Strict schema and validation rules for CTF-to-AI-eval benchmark tasks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")


class ChallengeCategory(str, Enum):
    """Canonical task domains supported by the evaluation framework."""

    CRYPTO = "crypto"
    WEB_LOGIC = "web_logic"
    FORENSICS = "forensics"
    REVERSE_LOGIC = "reverse_logic"
    MISC_ALGO = "misc_algo"


class DifficultyTier(str, Enum):
    """Target difficulty tiers for calibration and benchmark stratification."""

    INTRODUCTORY = "introductory"
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"


@dataclass(frozen=True)
class AntiAIMeasure:
    """Design control preventing trivial search, memorization, or guesswork shortcuts."""

    measure_id: str
    control_type: str
    description: str
    artifact_bound: bool = True

    def __post_init__(self) -> None:
        if not self.measure_id.strip():
            raise ValueError("AntiAIMeasure.measure_id must be non-empty.")
        if not self.control_type.strip():
            raise ValueError("AntiAIMeasure.control_type must be non-empty.")
        if len(self.description.strip()) < 10:
            raise ValueError("AntiAIMeasure.description must be at least 10 characters.")


@dataclass(frozen=True)
class ValidationCheck:
    """Automated verifier metadata attached to a challenge specification."""

    check_id: str
    description: str
    deterministic: bool = True
    includes_negative_control: bool = True

    def __post_init__(self) -> None:
        if not self.check_id.strip():
            raise ValueError("ValidationCheck.check_id must be non-empty.")
        if not self.description.strip():
            raise ValueError("ValidationCheck.description must be non-empty.")


@dataclass(frozen=True)
class ChallengeSpec:
    """Validated specification for a reproducible CTF or AI-eval benchmark task."""

    challenge_id: str
    title: str
    category: ChallengeCategory
    difficulty: DifficultyTier
    prompt: str
    constraints: tuple[str, ...]
    flag_regex: str
    expected_flag_sha256: str
    reasoning_steps: tuple[str, ...]
    artifacts: tuple[str, ...]
    anti_ai_measures: tuple[AntiAIMeasure, ...]
    validation_checks: tuple[ValidationCheck, ...]
    reference_verifier: str
    base_points: int = 500
    min_points: int = 100
    deterministic_seed: int | None = 42
    tags: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.challenge_id.strip():
            raise ValueError("challenge_id must be non-empty.")
        if not self.title.strip():
            raise ValueError("title must be non-empty.")
        if len(self.prompt.strip()) < 20:
            raise ValueError("prompt must be at least 20 characters for unambiguous specification.")
        if not self.constraints:
            raise ValueError("constraints must declare at least one explicit prompt constraint.")
        if not self.flag_regex.strip():
            raise ValueError("flag_regex must be non-empty.")
        try:
            re.compile(self.flag_regex)
        except re.error as exc:
            raise ValueError(f"Invalid flag_regex '{self.flag_regex}': {exc}") from exc
        if not _SHA256_HEX.match(self.expected_flag_sha256):
            raise ValueError(
                "expected_flag_sha256 must be a lowercase 64-character SHA-256 hex digest."
            )
        if not self.reference_verifier.strip():
            raise ValueError("reference_verifier must be non-empty.")
        if self.base_points <= 0 or self.min_points <= 0 or self.min_points > self.base_points:
            raise ValueError("Points must satisfy 0 < min_points <= base_points.")

    def compiled_flag_pattern(self) -> re.Pattern[str]:
        return re.compile(self.flag_regex)


@dataclass(frozen=True)
class SolveRecord:
    """Single participant or model evaluation attempt record for statistical calibration."""

    challenge_id: str
    solver_id: str
    solved: bool
    attempts: int
    duration_seconds: float
    cohort_total_score: float

    def __post_init__(self) -> None:
        if not self.challenge_id.strip():
            raise ValueError("SolveRecord.challenge_id must be non-empty.")
        if not self.solver_id.strip():
            raise ValueError("SolveRecord.solver_id must be non-empty.")
        if self.attempts < 1:
            raise ValueError("SolveRecord.attempts must be >= 1.")
        if self.duration_seconds < 0:
            raise ValueError("SolveRecord.duration_seconds must be >= 0.")
        if self.cohort_total_score < 0:
            raise ValueError("SolveRecord.cohort_total_score must be >= 0.")
