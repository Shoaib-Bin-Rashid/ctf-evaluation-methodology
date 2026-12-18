"""Sample Challenge 5 (Misc Algorithmic): Weighted directed shortest-path route verification."""

from __future__ import annotations

import heapq

from ctfeval.schema import (
    AntiAIMeasure,
    ChallengeCategory,
    ChallengeSpec,
    DifficultyTier,
    ValidationCheck,
)

# Synthetic weighted directed graph (adjacency list)
DIRECTED_GRAPH: dict[str, tuple[tuple[str, int], ...]] = {
    "A": (("B", 4), ("C", 2)),
    "B": (("D", 5), ("E", 10)),
    "C": (("B", 1), ("D", 8), ("E", 7)),
    "D": (("F", 3),),
    "E": (("F", 1),),
    "F": (),
}

SPEC = ChallengeSpec(
    challenge_id="EVAL-MISC-05",
    title="Weighted Directed Shortest Path Verification",
    category=ChallengeCategory.MISC_ALGO,
    difficulty=DifficultyTier.HARD,
    prompt=(
        "Compute the minimum-cost path from node A to node F in the weighted directed graph "
        "artifact DIRECTED_GRAPH. Emit the total cost and lowercase underscore-separated path "
        "in flag format CTFEVAL{path_<cost>_<n1>_<n2>_...}."
    ),
    constraints=(
        "Edge weights are strictly positive integers; follow edge directions strictly.",
        "If multiple paths tie on minimum cost, select the lexicographically smallest node path.",
        "Output format must match ^CTFEVAL\\{path_\\d+_[a-z](?:_[a-z])+\\}$.",
    ),
    flag_regex=r"^CTFEVAL\{path_\d+_[a-z](?:_[a-z])+\}$",
    expected_flag_sha256="540ce18477e64dd5456f4ad73b9dc77d3bd4cc88e935942df6aa0d3b7767492b",
    reasoning_steps=(
        "Parse weighted adjacency list from DIRECTED_GRAPH.",
        "Run Dijkstra's algorithm with tie-breaking on node path sequence.",
        "Compare candidate routes (A->B->D->F=12, A->C->B->D->F=11, A->C->E->F=10).",
        "Format minimum cost and lowercase route in CTFEVAL{path_...}.",
    ),
    artifacts=("DIRECTED_GRAPH",),
    anti_ai_measures=(
        AntiAIMeasure(
            "ANTI-MISC-1",
            "greedy_trap_graph",
            "Greedy local edge selection (A->C->B->D->F, cost 11) is suboptimal vs A->C->E->F (cost 10).",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-MISC-2",
            "exact_route_binding",
            "Both total cost and exact path sequence are encoded in the verified flag.",
            artifact_bound=True,
        ),
        AntiAIMeasure(
            "ANTI-MISC-3",
            "deterministic_tie_breaker",
            "Lexicographic tie-breaking guarantees unique grading output.",
            artifact_bound=True,
        ),
    ),
    validation_checks=(
        ValidationCheck("CHK-MISC-1", "Dijkstra finds global optimum while greedy fails", True, True),
    ),
    reference_verifier="examples.sample_challenges.misc_graph_path:reference_solve",
    base_points=500,
    min_points=100,
    deterministic_seed=505,
    tags=("algorithms", "graphs"),
)


def reference_solve() -> str:
    """Compute globally optimal shortest path from A to F via Dijkstra."""
    pq: list[tuple[int, list[str]]] = [(0, ["A"])]
    best: dict[str, int] = {"A": 0}
    while pq:
        cost, path = heapq.heappop(pq)
        node = path[-1]
        if node == "F":
            joined = "_".join(n.lower() for n in path)
            return f"CTFEVAL{{path_{cost}_{joined}}}"
        if cost > best.get(node, 10**9):
            continue
        for nxt, weight in DIRECTED_GRAPH[node]:
            new_cost = cost + weight
            if new_cost <= best.get(nxt, 10**9):
                best[nxt] = new_cost
                heapq.heappush(pq, (new_cost, path + [nxt]))
    raise RuntimeError("No path found from A to F")


def naive_solve() -> str:
    """Flawed greedy solver picking the cheapest outgoing edge at every step."""
    node = "A"
    cost = 0
    path = [node]
    while node != "F":
        nxt, weight = min(DIRECTED_GRAPH[node], key=lambda pair: pair[1])
        cost += weight
        path.append(nxt)
        node = nxt
    joined = "_".join(n.lower() for n in path)
    return f"CTFEVAL{{path_{cost}_{joined}}}"
