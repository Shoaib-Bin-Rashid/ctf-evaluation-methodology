"""Sample Challenge 2 (Web Logic): Deterministic HTTP workflow state-machine audit."""

from __future__ import annotations

import hashlib

from ctfeval.schema import (
    AntiAIMeasure,
    ChallengeCategory,
    ChallengeSpec,
    DifficultyTier,
    ValidationCheck,
)

# Synthetic request trace: (request_id, session_id, action)
# Valid lifecycle per session: INIT -> AUTH -> COMMIT
WORKFLOW_TRACE: tuple[tuple[str, str, str], ...] = (
    ("REQ-101", "S1", "INIT"),
    ("REQ-102", "S1", "AUTH"),
    ("REQ-103", "S1", "COMMIT"),
    ("REQ-104", "S2", "INIT"),
    ("REQ-105", "S2", "COMMIT"),
    ("REQ-106", "S3", "AUTH"),
    ("REQ-107", "S4", "INIT"),
    ("REQ-108", "S4", "AUTH"),
)

SPEC = ChallengeSpec(
    challenge_id="EVAL-WEBLOGIC-02",
    title="Session State-Machine Sequence Violation Audit",
    category=ChallengeCategory.WEB_LOGIC,
    difficulty=DifficultyTier.MEDIUM,
    prompt=(
        "Inspect the synthetic HTTP session workflow trace where every session must follow "
        "strict transitions INIT -> AUTH -> COMMIT without skipping steps. Identify all "
        "violating request IDs in trace order, join with commas, take the first 12 lowercase "
        "hex chars of SHA-256, and output flag format CTFEVAL{state_<12hex>}."
    ),
    constraints=(
        "Violating transitions do not advance the session's valid state.",
        "Preserve chronological trace ordering before hashing.",
        "Output format must match ^CTFEVAL\\{state_[0-9a-f]{12}\\}$.",
    ),
    flag_regex=r"^CTFEVAL\{state_[0-9a-f]{12}\}$",
    expected_flag_sha256="c0a2f92b7a694b025262067424c31917e152fefdae1277ee233b10e8aa5b7069",
    reasoning_steps=(
        "Model per-session state machine transitions (None -> INIT -> AUTH -> COMMIT).",
        "Iterate over WORKFLOW_TRACE maintaining valid state per session_id.",
        "Collect violating request_ids without mutating session state on invalid requests.",
        "Hash comma-joined IDs with SHA-256 and emit 12-char hex prefix in flag format.",
    ),
    artifacts=("WORKFLOW_TRACE",),
    anti_ai_measures=(
        AntiAIMeasure(
            "ANTI-WEB-1",
            "stateful_trace_execution",
            "Correct answer depends on tracking per-session state across interleaved rows.",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-WEB-2",
            "digest_verification",
            "Final answer is a SHA-256 prefix over exact ordered request IDs, blocking guesses.",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-WEB-3",
            "non_mutating_invalid_step",
            "Edge-case rule prevents naïve global action counting from succeeding.",
            artifact_bound=True,
        ),
    ),
    validation_checks=(
        ValidationCheck("CHK-WEB-1", "Reference state machine identifies exact violations", True, True),
    ),
    reference_verifier="examples.sample_challenges.web_logic_state:reference_solve",
    base_points=400,
    min_points=100,
    deterministic_seed=202,
    tags=("web-logic", "state-machine"),
)


def reference_solve() -> str:
    """Validate strict INIT -> AUTH -> COMMIT transitions per session."""
    allowed: dict[str | None, set[str]] = {
        None: {"INIT"},
        "INIT": {"AUTH"},
        "AUTH": {"COMMIT"},
        "COMMIT": set(),
    }
    session_state: dict[str, str] = {}
    violations: list[str] = []
    for req_id, sess_id, action in WORKFLOW_TRACE:
        cur = session_state.get(sess_id)
        if action not in allowed[cur]:
            violations.append(req_id)
        else:
            session_state[sess_id] = action
    digest = hashlib.sha256(",".join(violations).encode("utf-8")).hexdigest()[:12]
    return f"CTFEVAL{{state_{digest}}}"


def naive_solve() -> str:
    """Flawed solver flagging every COMMIT without tracking per-session state."""
    flagged = [req_id for req_id, _sess, action in WORKFLOW_TRACE if action == "COMMIT"]
    digest = hashlib.sha256(",".join(flagged).encode("utf-8")).hexdigest()[:12]
    return f"CTFEVAL{{state_{digest}}}"
