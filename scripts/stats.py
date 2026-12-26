"""Small-sample statistics for AI experiments. Standard library only."""
from math import comb, sqrt


def wilson(k, n, z=1.96):
    """Wilson score 95% interval for k successes out of n. Returns (lo, hi) or (None, None)."""
    if n == 0:
        return (None, None)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value. b, c = discordant pair counts."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def holm(ps: list[float]) -> list[float]:
    """Holm-adjusted p-values, in the order of the input."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def percentile(xs, q):
    """Linear-interpolation percentile, q in [0, 100]."""
    if not xs:
        return None
    xs = sorted(xs)
    pos = (len(xs) - 1) * q / 100
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def fmt_p(p):
    """'p < 0.001' or 'p = 0.0625' (4 significant digits, never 'p = < 0.001')."""
    if p < 0.001:
        return "p < 0.001"
    return f"p = {p:.4g}"


def fmt_rate(value, ci):
    """'0.786 [0.524, 0.924]' or 'n/a'."""
    if value is None:
        return "n/a"
    return f"{value:.3f} [{ci[0]:.3f}, {ci[1]:.3f}]"
