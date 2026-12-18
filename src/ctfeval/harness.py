"""Automated challenge solvability and flag-validation test runner."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Callable

from ctfeval.schema import ChallengeSpec

SolverFn = Callable[[], str]


def sha256_flag(flag: str) -> str:
    """Compute canonical lowercase SHA-256 hex digest of a candidate flag."""
    return hashlib.sha256(flag.strip().encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class VerificationResult:
    """Empirical verification outcome for a single challenge specification."""

    challenge_id: str
    reference_matches_regex: bool
    reference_matches_digest: bool
    naive_rejected: bool
    passed: bool
    reference_runtime_ms: float
    failure_reasons: tuple[str, ...]


@dataclass(frozen=True)
class SuiteVerificationSummary:
    """Summary across a batch of verified challenges."""

    results: tuple[VerificationResult, ...]
    passed_count: int
    total_count: int

    @property
    def all_passed(self) -> bool:
        return self.total_count > 0 and self.passed_count == self.total_count


class VerificationHarness:
    """Runs reference solvers (positive control) and naive solvers (negative control)."""

    def verify_challenge(
        self,
        spec: ChallengeSpec,
        reference_solver: SolverFn,
        naive_solver: SolverFn,
    ) -> VerificationResult:
        pattern = spec.compiled_flag_pattern()
        failures: list[str] = []

        start = time.perf_counter()
        try:
            ref_output = reference_solver().strip()
        except Exception as exc:
            ref_output = ""
            failures.append(f"Reference solver raised exception: {exc}")
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 3)

        ref_regex_ok = bool(pattern.fullmatch(ref_output)) if ref_output else False
        if not ref_regex_ok:
            failures.append("Reference solver output did not match flag_regex.")

        ref_digest_ok = (
            sha256_flag(ref_output) == spec.expected_flag_sha256 if ref_output else False
        )
        if not ref_digest_ok:
            failures.append("Reference solver output did not match expected_flag_sha256.")

        naive_rejected = True
        try:
            naive_output = naive_solver().strip()
            if naive_output and sha256_flag(naive_output) == spec.expected_flag_sha256:
                naive_rejected = False
                failures.append("Naive/flawed solver unexpectedly produced the valid flag.")
        except Exception:
            # A naive solver crashing or failing to parse counts as rejected.
            naive_rejected = True

        passed = ref_regex_ok and ref_digest_ok and naive_rejected and not failures
        return VerificationResult(
            challenge_id=spec.challenge_id,
            reference_matches_regex=ref_regex_ok,
            reference_matches_digest=ref_digest_ok,
            naive_rejected=naive_rejected,
            passed=passed,
            reference_runtime_ms=elapsed_ms,
            failure_reasons=tuple(failures),
        )

    def verify_suite(
        self,
        entries: list[tuple[ChallengeSpec, SolverFn, SolverFn]],
    ) -> SuiteVerificationSummary:
        results = tuple(
            self.verify_challenge(spec, ref_fn, naive_fn)
            for spec, ref_fn, naive_fn in entries
        )
        passed_count = sum(1 for r in results if r.passed)
        return SuiteVerificationSummary(
            results=results,
            passed_count=passed_count,
            total_count=len(results),
        )
