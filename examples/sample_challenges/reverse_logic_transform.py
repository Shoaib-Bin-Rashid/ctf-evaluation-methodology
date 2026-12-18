"""Sample Challenge 4 (Reverse Logic): Invertible byte-mixing transform recovery."""

from __future__ import annotations

from ctfeval.schema import (
    AntiAIMeasure,
    ChallengeCategory,
    ChallengeSpec,
    DifficultyTier,
    ValidationCheck,
)

# Output of forward_transform(b"...") for index i:
#   x = (b + 13 + i) & 0xFF
#   x ^= 0x5A
#   out = rol8(x, 3)
ENCODED_BYTES: tuple[int, ...] = (80, 168, 8, 24, 72, 241, 112, 145, 0, 0)

SPEC = ChallengeSpec(
    challenge_id="EVAL-REVLOGIC-04",
    title="Invertible Indexed Byte Transform Recovery",
    category=ChallengeCategory.REVERSE_LOGIC,
    difficulty=DifficultyTier.MEDIUM,
    prompt=(
        "A deterministic encoder transforms each byte b at 0-based index i via: "
        "(1) add (13 + i) mod 256, (2) XOR with 0x5A, (3) 8-bit left rotate by 3 bits. "
        "Invert the pipeline on ENCODED_BYTES to recover the ASCII word and format the flag "
        "in lowercase as CTFEVAL{rev_<word>}."
    ),
    constraints=(
        "All arithmetic is unsigned 8-bit modulo 256.",
        "Inverse operations must be applied in strict reverse order: ror8(3), XOR 0x5A, sub (13+i).",
        "Output format must match ^CTFEVAL\\{rev_[a-z]{6,20}\\}$.",
    ),
    flag_regex=r"^CTFEVAL\{rev_[a-z]{6,20}\}$",
    expected_flag_sha256="b6b2f4b668f28a2fb3f616e1f910ca24c6ab18fe442c833a38bad5d7bba1be2a",
    reasoning_steps=(
        "Read ENCODED_BYTES and note index-dependent forward transform.",
        "Invert 8-bit rotation via right-rotate by 3 bits.",
        "Undo XOR 0x5A and subtract (13 + i) modulo 256.",
        "Decode recovered ASCII bytes to lowercase and wrap in CTFEVAL{rev_...}.",
    ),
    artifacts=("ENCODED_BYTES",),
    anti_ai_measures=(
        AntiAIMeasure(
            "ANTI-REV-1",
            "order_sensitive_inversion",
            "Reversing steps out of order yields non-printable bytes.",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-REV-2",
            "index_dependent_state",
            "Position-dependent offset breaks static byte substitution tables.",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-REV-3",
            "artifact_bound_vector",
            "Recovered ASCII token exists only as the inverse of ENCODED_BYTES.",
            artifact_bound=True,
        ),
    ),
    validation_checks=(
        ValidationCheck("CHK-REV-1", "Reference inverter recovers clean ASCII token", True, True),
    ),
    reference_verifier="examples.sample_challenges.reverse_logic_transform:reference_solve",
    base_points=450,
    min_points=100,
    deterministic_seed=404,
    tags=("reverse-logic", "bitwise"),
)


def reference_solve() -> str:
    """Apply exact inverse pipeline: ror8(3) -> XOR 0x5A -> subtract (13 + i) mod 256."""
    chars: list[int] = []
    for idx, val in enumerate(ENCODED_BYTES):
        ror = ((val >> 3) | ((val << 5) & 0xFF)) & 0xFF
        unxored = ror ^ 0x5A
        orig = (unxored - 13 - idx) & 0xFF
        chars.append(orig)
    word = bytes(chars).decode("ascii").lower()
    return f"CTFEVAL{{rev_{word}}}"


def naive_solve() -> str:
    """Flawed solver forgetting the index offset during modular subtraction."""
    chars: list[int] = []
    for val in ENCODED_BYTES:
        ror = ((val >> 3) | ((val << 5) & 0xFF)) & 0xFF
        unxored = ror ^ 0x5A
        orig = (unxored - 13) & 0xFF
        chars.append(orig)
    word = "".join(chr(c) if 97 <= c <= 122 else "x" for c in (b | 32 for b in chars))
    return f"CTFEVAL{{rev_{word}}}"
