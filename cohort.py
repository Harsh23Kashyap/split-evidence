"""Prospectively fixed authored inputs; no observed model-score data."""
from itertools import combinations_with_replacement

LENGTHS = (0, 1, 2, 5, 10, 20, 39, 40, 41, 80, 100, 1000)
PATTERNS = ('ramp', 'reversed', 'constant', 'alternating', 'spike')
MODES = ('zero', 'mean', 'mean+p-value', 'clip', 'randomize', 'keep', 'p-value')
GRID = ('0', '0.001', '0.01', '0.05', '0.1', '0.25', '0.5', '0.9', '1')
ALPHAS = ('0.01', '0.05', '0.1')
NORMALIZATIONS = ('no', 'train', 'combined')


def scalar(n, pattern):
    x = [i - n // 2 for i in range(n)]
    if pattern == 'reversed':
        return x[::-1]
    if pattern == 'constant':
        return [3] * n
    if pattern == 'alternating':
        return [-1 if i % 2 == 0 else 1 for i in range(n)]
    if pattern == 'spike':
        return [0] * (n - 1) + [10 * n] if n else []
    assert pattern == 'ramp'
    return x


def normalization(n, pattern):
    a = list(range(n))
    if pattern == 'shifted':
        return a, [i + 2 for i in a]
    if pattern == 'scaled':
        return a, [2 * i for i in a]
    if pattern == 'constant':
        return [3] * n, a
    assert pattern == 'alternating'
    a = [-1 if i % 2 == 0 else 1 for i in a]
    return a, [-v for v in a]


def merger_grid():
    for indices in combinations_with_replacement(range(len(GRID)), 10):
        yield list(indices), [float(GRID[i]) for i in indices]


def dependent_probabilities(family, power, t):
    ranks = []
    for i in range(10):
        if family == 'comonotone':
            rank = t
        elif family == 'shifted':
            rank = (t + 100 * i) % 1000
        else:
            assert family == 'alternating'
            rank = t if i % 2 == 0 else 999 - t
        ranks.append(rank)
    return [((rank + 1) / 1000) ** power for rank in ranks]
