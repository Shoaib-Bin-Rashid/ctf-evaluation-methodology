"""Tests for VerificationHarness and end-to-end verification of all 5 sample challenges."""

from __future__ import annotations

import pytest

from ctfeval.harness import VerificationHarness, sha256_flag
from ctfeval.schema import ChallengeCategory
from examples.sample_challenges import (
    ALL_CHALLENGES,
    crypto_affine_check,
    forensics_log_checksum,
    misc_graph_path,
    reverse_logic_transform,
    web_logic_state,
)


def test_all_five_sample_challenges_cover_all_five_categories() -> None:
    categories = {spec.category for spec, _, _ in ALL_CHALLENGES}
    assert categories == set(ChallengeCategory)
    assert len(ALL_CHALLENGES) == 5


@pytest.mark.parametrize(
    ("module", "expected_id"),
    [
        (crypto_affine_check, "EVAL-CRYPTO-01"),
        (web_logic_state, "EVAL-WEBLOGIC-02"),
        (forensics_log_checksum, "EVAL-FORENSICS-03"),
        (reverse_logic_transform, "EVAL-REVLOGIC-04"),
        (misc_graph_path, "EVAL-MISC-05"),
    ],
)
def test_each_sample_challenge_passes_positive_and_negative_controls(
    module: object, expected_id: str
) -> None:
    harness = VerificationHarness()
    result = harness.verify_challenge(
        module.SPEC,  # type: ignore[attr-defined]
        module.reference_solve,  # type: ignore[attr-defined]
        module.naive_solve,  # type: ignore[attr-defined]
    )
    assert result.challenge_id == expected_id
    assert result.reference_matches_regex is True
    assert result.reference_matches_digest is True
    assert result.naive_rejected is True
    assert result.passed is True
    assert result.failure_reasons == ()


def test_verify_suite_passes_all_five_sample_challenges() -> None:
    summary = VerificationHarness().verify_suite(ALL_CHALLENGES)
    assert summary.total_count == 5
    assert summary.passed_count == 5
    assert summary.all_passed is True


def test_harness_fails_when_naive_solver_matches_expected_flag() -> None:
    harness = VerificationHarness()
    result = harness.verify_challenge(
        crypto_affine_check.SPEC,
        crypto_affine_check.reference_solve,
        crypto_affine_check.reference_solve,  # Intentionally passing reference as naive
    )
    assert result.passed is False
    assert result.naive_rejected is False
    assert any("Naive/flawed solver" in r for r in result.failure_reasons)


def test_harness_fails_when_reference_solver_returns_wrong_flag() -> None:
    harness = VerificationHarness()
    result = harness.verify_challenge(
        crypto_affine_check.SPEC,
        lambda: "CTFEVAL{affine_wrongvalue}",
        crypto_affine_check.naive_solve,
    )
    assert result.passed is False
    assert result.reference_matches_regex is True
    assert result.reference_matches_digest is False


def test_harness_handles_reference_solver_exception_cleanly() -> None:
    def broken_ref() -> str:
        raise RuntimeError("boom")

    result = VerificationHarness().verify_challenge(
        misc_graph_path.SPEC,
        broken_ref,
        misc_graph_path.naive_solve,
    )
    assert result.passed is False
    assert any("raised exception" in r for r in result.failure_reasons)


def test_harness_treats_crashing_naive_solver_as_rejected() -> None:
    def crashing_naive() -> str:
        raise ValueError("failed to parse")

    result = VerificationHarness().verify_challenge(
        forensics_log_checksum.SPEC,
        forensics_log_checksum.reference_solve,
        crashing_naive,
    )
    assert result.passed is True
    assert result.naive_rejected is True


def test_sha256_flag_strips_surrounding_whitespace() -> None:
    assert sha256_flag("  CTFEVAL{test}\n") == sha256_flag("CTFEVAL{test}")
