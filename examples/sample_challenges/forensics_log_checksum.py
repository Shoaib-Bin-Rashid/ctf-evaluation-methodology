"""Sample Challenge 3 (Forensics Parsing): Structured telemetry anomaly filter and checksum."""

from __future__ import annotations

import hashlib

from ctfeval.schema import (
    AntiAIMeasure,
    ChallengeCategory,
    ChallengeSpec,
    DifficultyTier,
    ValidationCheck,
)

# Synthetic telemetry log: (event_id, http_status, latency_ms)
TELEMETRY_ROWS: tuple[tuple[str, int, int], ...] = (
    ("EVT-01", 200, 120),
    ("EVT-02", 200, 310),
    ("EVT-03", 500, 420),
    ("EVT-04", 200, 275),
    ("EVT-05", 200, 250),
    ("EVT-06", 200, 512),
)

SPEC = ChallengeSpec(
    challenge_id="EVAL-FORENSICS-03",
    title="Telemetry Anomaly Threshold Filtering & Digest",
    category=ChallengeCategory.FORENSICS,
    difficulty=DifficultyTier.INTRODUCTORY,
    prompt=(
        "Parse the synthetic telemetry rows and select all events where http_status == 200 "
        "and latency_ms is strictly greater than 250. Sort the matching event IDs ascending, "
        "join with '|', take the first 12 hex characters of SHA-256, and return flag format "
        "CTFEVAL{log_<12hex>}."
    ),
    constraints=(
        "Boundary check is strict: latency_ms > 250 (250 itself is excluded).",
        "Only http_status == 200 rows qualify.",
        "Output format must match ^CTFEVAL\\{log_[0-9a-f]{12}\\}$.",
    ),
    flag_regex=r"^CTFEVAL\{log_[0-9a-f]{12}\}$",
    expected_flag_sha256="3aaa1a5a2fd050ebd3924446fc6902cc7b2784b1150df122936fc3252a7399b7",
    reasoning_steps=(
        "Parse structured (event_id, http_status, latency_ms) records.",
        "Apply compound predicate (status == 200 and latency_ms > 250).",
        "Sort matching IDs lexicographically and join with pipe delimiter.",
        "Compute 12-char SHA-256 hex digest and wrap in CTFEVAL{log_...}.",
    ),
    artifacts=("TELEMETRY_ROWS",),
    anti_ai_measures=(
        AntiAIMeasure(
            "ANTI-FOR-1",
            "strict_boundary_condition",
            "Includes exact threshold value (250ms) and error-status distractor (500/420ms).",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-FOR-2",
            "artifact_hash_commitment",
            "Single missed or extra row completely changes the SHA-256 prefix.",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-FOR-3",
            "deterministic_ordering",
            "Requires explicit lexicographical sorting and exact delimiter adherence.",
            artifact_bound=True,
        ),
    ),
    validation_checks=(
        ValidationCheck("CHK-FOR-1", "Reference filter excludes boundary and 500 rows", True, True),
    ),
    reference_verifier="examples.sample_challenges.forensics_log_checksum:reference_solve",
    base_points=250,
    min_points=100,
    deterministic_seed=303,
    tags=("forensics", "parsing"),
)


def reference_solve() -> str:
    """Filter strictly by status == 200 and latency_ms > 250."""
    ids = sorted(
        ev_id for ev_id, status, latency in TELEMETRY_ROWS if status == 200 and latency > 250
    )
    digest = hashlib.sha256("|".join(ids).encode("utf-8")).hexdigest()[:12]
    return f"CTFEVAL{{log_{digest}}}"


def naive_solve() -> str:
    """Flawed solver using >= 250 and forgetting the status == 200 filter."""
    ids = sorted(ev_id for ev_id, _status, latency in TELEMETRY_ROWS if latency >= 250)
    digest = hashlib.sha256("|".join(ids).encode("utf-8")).hexdigest()[:12]
    return f"CTFEVAL{{log_{digest}}}"
