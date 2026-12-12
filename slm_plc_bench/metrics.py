"""Statistics: how much can a success rate measured on few runs be trusted?"""

import math


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95 % confidence interval (z = 1.96) of a proportion, Wilson method.

    The textbook "p ± 1.96 standard errors" (Wald) interval breaks down with few runs or a
    proportion near 0 or 1: 0 successes out of 15 gives [0 %, 0 %], as if it were certain.
    Wilson stays honest: 0/15 gives [0 %, 20 %].
    """
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom              # pulled towards 50 % when n is small
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def mcnemar_exact(a_only: int, b_only: int) -> float:
    """Two-sided p-value of the exact McNemar test, to compare A and B on the same runs.

    a_only: runs passed by A and failed by B; b_only: the reverse. Runs that both pass or
    both fail say nothing about the difference and are ignored. If A and B are equally good,
    each disagreement goes either way with probability 1/2, like a coin flip.
    """
    n = a_only + b_only
    if n == 0:
        return 1.0
    k = min(a_only, b_only)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n   # P(at most k heads in n flips)
    return min(1.0, 2 * tail)
