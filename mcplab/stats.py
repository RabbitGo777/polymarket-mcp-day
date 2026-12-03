"""The few statistics the notebooks need."""

import numpy as np


def brier(p, outcome):
    """Mean squared error of a probability against a 0/1 outcome: 0 is perfect, 0.25 is a coin flip."""
    p, outcome = np.asarray(p, float), np.asarray(outcome, float)
    return float(np.mean((p - outcome) ** 2))


def wilson(k, n, z=1.96):
    """A 95% interval for a rate of k in n, sane at 0 and n where the normal one is not."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    p = k / n
    centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return np.clip(centre - half, 0, 1), np.clip(centre + half, 0, 1)
