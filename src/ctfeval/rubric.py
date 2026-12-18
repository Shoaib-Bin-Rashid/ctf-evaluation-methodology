"""Anti-AI-solving and task-quality rubric evaluator across 6 engineering dimensions."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from ctfeval.schema import ChallengeSpec

_AMBIGUOUS_PHRASES = (
    r"\bmaybe\b",
    r"\bapproximately\b",
    r"\bsomehow\b",
    r"\bguess\b",
    r"\betc\.?\b",
    r"\broughly\b",
)

_DIMENSION_WEIGHTS: dict[str, float] = {
    "multi_step_reasoning": 0.20,
    "artifact_bound_verification": 0.20,
    "prompt_ambiguity_avoidance": 0.15,
    "search_resistance": 0.15,
    "reproducibility": 0.15,
    "grading_determinism": 0.15,
}


class RubricVerdict(str, Enum):
    """Gate decision produced by the rubric evaluator."""

    RELEASE_READY = "RELEASE_READY"
    NEEDS_REVISION = "NEEDS_REVISION"
    REJECT = "REJECT"


@dataclass(frozen=True)
class DimensionScore:
    """Score (0.0 to 5.0) and actionable rationale for one rubric dimension."""

    name: str
    score: float
    weight: float
    notes: tuple[str, ...]


@dataclass(frozen=True)
class RubricReport:
    """Full 6-dimension evaluation report for a ChallengeSpec."""

    challenge_id: str
    dimensions: tuple[DimensionScore, ...]
    weighted_score: float  # 0.0 to 100.0
    verdict: RubricVerdict
    blocking_issues: tuple[str, ...]

    def score_for(self, dimension_name: str) -> float:
        for dim in self.dimensions:
            if dim.name == dimension_name:
                return dim.score
        raise KeyError(f"Unknown dimension: {dimension_name}")


class RubricEvaluator:
    """Evaluates challenge specifications against 6 AI-eval quality dimensions."""

    def __init__(self, release_threshold: float = 80.0, revision_threshold: float = 60.0) -> None:
        self.release_threshold = release_threshold
        self.revision_threshold = revision_threshold

    def _score_multi_step(self, spec: ChallengeSpec) -> DimensionScore:
        count = len(spec.reasoning_steps)
        notes: list[str] = []
        if count >= 4:
            score = 5.0
            notes.append(f"{count} chained reasoning steps documented.")
        elif count == 3:
            score = 4.2
            notes.append("3 reasoning steps documented.")
        elif count == 2:
            score = 3.0
            notes.append("Only 2 reasoning steps; consider adding a cross-check stage.")
        elif count == 1:
            score = 1.5
            notes.append("Single-step task; susceptible to one-shot pattern matching.")
        else:
            score = 0.0
            notes.append("No reasoning steps declared.")
        return DimensionScore(
            "multi_step_reasoning", score, _DIMENSION_WEIGHTS["multi_step_reasoning"], tuple(notes)
        )

    def _score_artifact_bound(self, spec: ChallengeSpec) -> DimensionScore:
        notes: list[str] = []
        if not spec.artifacts:
            return DimensionScore(
                "artifact_bound_verification",
                0.5,
                _DIMENSION_WEIGHTS["artifact_bound_verification"],
                ("No local artifacts declared; risk of pure trivia recall.",),
            )
        bound_measures = sum(1 for m in spec.anti_ai_measures if m.artifact_bound)
        score = 3.0 + min(len(spec.artifacts), 2) * 0.5 + min(bound_measures, 2) * 0.5
        score = min(score, 5.0)
        notes.append(
            f"{len(spec.artifacts)} artifact(s) attached with {bound_measures} artifact-bound control(s)."
        )
        return DimensionScore(
            "artifact_bound_verification",
            score,
            _DIMENSION_WEIGHTS["artifact_bound_verification"],
            tuple(notes),
        )

    def _score_prompt_clarity(self, spec: ChallengeSpec) -> DimensionScore:
        notes: list[str] = []
        score = 5.0
        lowered = spec.prompt.lower()
        found_ambiguous = [
            pat for pat in _AMBIGUOUS_PHRASES if re.search(pat, lowered) is not None
        ]
        if found_ambiguous:
            penalty = min(len(found_ambiguous) * 1.2, 3.0)
            score -= penalty
            notes.append(f"Ambiguous wording detected ({len(found_ambiguous)} match(es)).")
        if len(spec.constraints) < 2:
            score -= 1.0
            notes.append("Fewer than 2 explicit prompt constraints; specify output format and bounds.")
        if "flag" not in lowered and "format" not in lowered and "output" not in lowered:
            score -= 0.8
            notes.append("Prompt does not explicitly mention expected output/flag format.")
        if not notes:
            notes.append("Clear, unambiguous prompt with explicit constraints.")
        return DimensionScore(
            "prompt_ambiguity_avoidance",
            max(round(score, 2), 0.0),
            _DIMENSION_WEIGHTS["prompt_ambiguity_avoidance"],
            tuple(notes),
        )

    def _score_search_resistance(self, spec: ChallengeSpec) -> DimensionScore:
        distinct_controls = {m.control_type.strip().lower() for m in spec.anti_ai_measures}
        notes: list[str] = []
        if len(distinct_controls) >= 3:
            score = 5.0
            notes.append(f"{len(distinct_controls)} distinct anti-shortcut controls present.")
        elif len(distinct_controls) == 2:
            score = 4.0
            notes.append("2 distinct anti-shortcut controls present.")
        elif len(distinct_controls) == 1:
            score = 2.5
            notes.append("Only 1 anti-shortcut control; add parameterized or novel-composition safeguard.")
        else:
            score = 0.0
            notes.append("No anti-AI/anti-search measures declared.")
        return DimensionScore(
            "search_resistance", score, _DIMENSION_WEIGHTS["search_resistance"], tuple(notes)
        )

    def _score_reproducibility(self, spec: ChallengeSpec) -> DimensionScore:
        notes: list[str] = []
        score = 2.5
        if spec.deterministic_seed is not None:
            score += 1.5
            notes.append(f"Deterministic seed pinned ({spec.deterministic_seed}).")
        else:
            notes.append("No deterministic seed specified.")
        if spec.reference_verifier:
            score += 1.0
            notes.append(f"Reference verifier declared: {spec.reference_verifier}.")
        return DimensionScore(
            "reproducibility",
            min(score, 5.0),
            _DIMENSION_WEIGHTS["reproducibility"],
            tuple(notes),
        )

    def _score_grading_determinism(self, spec: ChallengeSpec) -> DimensionScore:
        notes: list[str] = []
        score = 2.0  # Baseline for valid compiled flag_regex + SHA-256 digest
        det_checks = [c for c in spec.validation_checks if c.deterministic]
        neg_checks = [c for c in spec.validation_checks if c.includes_negative_control]
        if det_checks:
            score += 1.5
            notes.append(f"{len(det_checks)} deterministic validation check(s) defined.")
        else:
            notes.append("No deterministic validation check declared.")
        if neg_checks:
            score += 1.5
            notes.append(f"{len(neg_checks)} check(s) verify negative control failure.")
        else:
            notes.append("Missing negative-control check (naive solver rejection).")
        return DimensionScore(
            "grading_determinism",
            min(score, 5.0),
            _DIMENSION_WEIGHTS["grading_determinism"],
            tuple(notes),
        )

    def evaluate(self, spec: ChallengeSpec) -> RubricReport:
        """Evaluate a ChallengeSpec across all 6 dimensions and return a gated verdict."""
        dims = (
            self._score_multi_step(spec),
            self._score_artifact_bound(spec),
            self._score_prompt_clarity(spec),
            self._score_search_resistance(spec),
            self._score_reproducibility(spec),
            self._score_grading_determinism(spec),
        )
        weighted = round(sum((d.score / 5.0) * d.weight * 100.0 for d in dims), 2)

        blockers: list[str] = []
        for dim in dims:
            if dim.score < 2.0:
                blockers.append(f"Dimension '{dim.name}' scored below minimum floor ({dim.score:.1f}/5.0).")

        if blockers or weighted < self.revision_threshold:
            verdict = RubricVerdict.REJECT
        elif weighted >= self.release_threshold:
            verdict = RubricVerdict.RELEASE_READY
        else:
            verdict = RubricVerdict.NEEDS_REVISION

        return RubricReport(
            challenge_id=spec.challenge_id,
            dimensions=dims,
            weighted_score=weighted,
            verdict=verdict,
            blocking_issues=tuple(blockers),
        )
