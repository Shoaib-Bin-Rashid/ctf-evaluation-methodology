"""Registry of all 5 educational sample challenges with reference and naive solvers."""

from __future__ import annotations

from ctfeval.harness import SolverFn
from ctfeval.schema import ChallengeSpec
from examples.sample_challenges import (
    crypto_affine_check,
    forensics_log_checksum,
    misc_graph_path,
    reverse_logic_transform,
    web_logic_state,
)

ALL_CHALLENGES: list[tuple[ChallengeSpec, SolverFn, SolverFn]] = [
    (
        crypto_affine_check.SPEC,
        crypto_affine_check.reference_solve,
        crypto_affine_check.naive_solve,
    ),
    (
        web_logic_state.SPEC,
        web_logic_state.reference_solve,
        web_logic_state.naive_solve,
    ),
    (
        forensics_log_checksum.SPEC,
        forensics_log_checksum.reference_solve,
        forensics_log_checksum.naive_solve,
    ),
    (
        reverse_logic_transform.SPEC,
        reverse_logic_transform.reference_solve,
        reverse_logic_transform.naive_solve,
    ),
    (
        misc_graph_path.SPEC,
        misc_graph_path.reference_solve,
        misc_graph_path.naive_solve,
    ),
]
