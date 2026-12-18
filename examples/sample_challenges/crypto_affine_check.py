"""Sample Challenge 1 (Crypto): Modular affine parameter recovery and token decoding."""

from __future__ import annotations

from ctfeval.schema import (
    AntiAIMeasure,
    ChallengeCategory,
    ChallengeSpec,
    DifficultyTier,
    ValidationCheck,
)

# Synthetic artifact: known pair ('A'->'I', 'B'->'N') implies a=5, b=8 (mod 26).
KNOWN_PAIRS: tuple[tuple[str, str], ...] = (("A", "I"), ("B", "N"))
CIPHERTEXT_ARTIFACT = "CJILNCVSRQIPG"

SPEC = ChallengeSpec(
    challenge_id="EVAL-CRYPTO-01",
    title="Affine Parameter Recovery from Artifact Pairs",
    category=ChallengeCategory.CRYPTO,
    difficulty=DifficultyTier.EASY,
    prompt=(
        "Given the attached known plaintext-ciphertext character pairs and uppercase "
        "ciphertext artifact encrypted with E(x) = (a*x + b) mod 26, recover (a, b), "
        "invert the transform, and format the lowercase decoded token as CTFEVAL{affine_<token>}."
    ),
    constraints=(
        "Alphabet is uppercase ASCII A-Z mapped to 0..25.",
        "Parameter a is coprime with 26 and uniquely determined by the artifact pairs.",
        "Output format must match ^CTFEVAL\\{affine_[a-z]{8,20}\\}$.",
    ),
    flag_regex=r"^CTFEVAL\{affine_[a-z]{8,20}\}$",
    expected_flag_sha256="a91cd2a3d2918bddce3be972f9ce9320e39733593b29b49ad6931a470c11586d",
    reasoning_steps=(
        "Map known pairs to linear congruences modulo 26.",
        "Solve for multiplier a and shift b modulo 26.",
        "Compute modular multiplicative inverse a^-1 mod 26.",
        "Decrypt CIPHERTEXT_ARTIFACT and wrap in required flag format.",
    ),
    artifacts=("KNOWN_PAIRS", "CIPHERTEXT_ARTIFACT"),
    anti_ai_measures=(
        AntiAIMeasure(
            "ANTI-CRYPTO-1",
            "artifact_parameterization",
            "Ciphertext and parameters are bound to synthetic artifact constants rather than famous quotes.",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-CRYPTO-2",
            "multi_step_inversion",
            "Requires computing modular inverse rather than simple Caesar rotation.",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-CRYPTO-3",
            "format_binding",
            "Output format is verified against strict regex and SHA-256 digest.",
            artifact_bound=True,
        ),
    ),
    validation_checks=(
        ValidationCheck("CHK-CRYPTO-1", "Reference solver recovers exact affine inverse", True, True),
    ),
    reference_verifier="examples.sample_challenges.crypto_affine_check:reference_solve",
    base_points=300,
    min_points=100,
    deterministic_seed=101,
    tags=("crypto", "modular-arithmetic"),
)


def reference_solve() -> str:
    """Recover (a, b) from KNOWN_PAIRS and invert the affine transform."""
    p0, c0 = ord(KNOWN_PAIRS[0][0]) - 65, ord(KNOWN_PAIRS[0][1]) - 65
    p1, c1 = ord(KNOWN_PAIRS[1][0]) - 65, ord(KNOWN_PAIRS[1][1]) - 65
    dp = (p1 - p0) % 26
    dc = (c1 - c0) % 26
    a = (dc * pow(dp, -1, 26)) % 26
    b = (c0 - a * p0) % 26
    a_inv = pow(a, -1, 26)
    decoded = "".join(
        chr(((a_inv * ((ord(ch) - 65) - b)) % 26) + 65) for ch in CIPHERTEXT_ARTIFACT
    )
    return f"CTFEVAL{{affine_{decoded.lower()}}}"


def naive_solve() -> str:
    """Flawed solver assuming a simple Caesar shift (a=1) instead of full affine inversion."""
    shift = (ord(KNOWN_PAIRS[0][1]) - ord(KNOWN_PAIRS[0][0])) % 26
    decoded = "".join(
        chr((((ord(ch) - 65) - shift) % 26) + 65) for ch in CIPHERTEXT_ARTIFACT
    )
    return f"CTFEVAL{{affine_{decoded.lower()}}}"
