"""Explicit preprocessing contracts and three established p-value mergers."""
import math

MODES = ('zero', 'mean', 'mean+p-value', 'clip', 'randomize', 'keep', 'p-value')
NORMALIZATIONS = ('no', 'train', 'combined')


def values(sequence):
    result = list(sequence)
    if not result:
        raise ValueError('empty vector')
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in result):
        raise ValueError('expected finite numeric values')
    return [float(x) for x in result]


def tail_ids(sequence):
    ordered = sorted(range(len(sequence)), key=lambda i: (sequence[i], i))
    count = len(sequence) // 40
    return (ordered[:count], ordered[-count:]) if count else ([], [])


def preprocess(sequence, mode):
    x = values(sequence)
    if mode not in MODES:
        raise ValueError('unknown outlier mode')
    low, high = tail_ids(x)
    removed = set(low + high)
    row_ids = list(range(len(x)))
    if not removed or mode in ('keep', 'p-value'):
        return {'values': x, 'row_ids': row_ids, 'tail_count': len(low)}
    if mode == 'randomize':
        ids = [i for i in row_ids if i not in removed]
        return {'values': [x[i] for i in ids], 'row_ids': ids, 'tail_count': len(low)}
    result = x.copy()
    if mode == 'clip':
        for i in low:
            result[i] = x[low[-1]]
        for i in high:
            result[i] = x[high[0]]
    else:
        replacement = 0.0 if mode == 'zero' else math.fsum(x) / len(x)
        for i in removed:
            result[i] = replacement
    return {'values': result, 'row_ids': row_ids, 'tail_count': len(low)}


def joint_remove(matrix):
    rows = [list(row) for row in matrix]
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError('expected a nonempty rectangular matrix')
    columns = [values(column) for column in zip(*rows)]
    excluded = set()
    for column in columns:
        low, high = tail_ids(column)
        excluded.update(low + high)
    ids = [i for i in range(len(rows)) if i not in excluded]
    return {'row_ids': ids, 'values': [rows[i] for i in ids], 'excluded_ids': sorted(excluded)}


def fit_reference(suspect, validation, mode):
    a, b = values(suspect), values(validation)
    if mode not in NORMALIZATIONS:
        raise ValueError('unknown normalization')
    if mode == 'no':
        return {'mode': mode, 'mean': 0.0, 'std': 1.0, 'reference_count': 0}
    reference = a if mode == 'train' else a + b
    mean = math.fsum(reference) / len(reference)
    variance = math.fsum((x - mean) ** 2 for x in reference) / len(reference)
    if variance == 0:
        raise ValueError('zero reference variance')
    return {'mode': mode, 'mean': mean, 'std': math.sqrt(variance), 'reference_count': len(reference)}


def apply_reference(sequence, reference):
    x = values(sequence)
    return x if reference['mode'] == 'no' else [(v - reference['mean']) / reference['std'] for v in x]


def normalize(suspect, validation, mode):
    reference = fit_reference(suspect, validation, mode)
    return {'reference': reference, 'suspect': apply_reference(suspect, reference),
            'validation': apply_reference(validation, reference)}


def merge(sequence):
    p = values(sequence)
    if len(p) != 10 or any(x < 0 or x > 1 for x in p):
        raise ValueError('expected ten probabilities in [0,1]')
    # At p=1, use the equation's continuous limit rather than log(0).
    if 1.0 in p:
        literal = stable = 1.0
    else:
        literal = 1.0 - math.exp(math.fsum(math.log(1.0 - x) for x in p))
        stable = -math.expm1(math.fsum(math.log1p(-x) for x in p))
    return {'source_product': stable, 'literal_formula': literal,
            'maximum_p': max(p), 'bonferroni_minimum': min(1.0, 10 * min(p))}
