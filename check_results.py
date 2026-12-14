"""Independent rational/Decimal oracles for every saved operator and decision."""
import ast
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction
import gzip
import hashlib
from itertools import combinations_with_replacement, product
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
D = Decimal


def load(name):
    body = (ROOT / 'results' / name).read_bytes()
    return json.loads(gzip.decompress(body) if name.endswith('.gz') else body)


def near(actual, expected, absolute=1e-12, relative=1e-12):
    assert isinstance(actual, (int, float)) and not isinstance(actual, bool) and math.isfinite(actual)
    a, b = D(str(actual)), D(expected)
    assert abs(a - b) <= max(D(str(absolute)), D(str(relative)) * abs(b)), (actual, str(expected))


def array(actual, expected):
    assert len(actual) == len(expected)
    for a, b in zip(actual, expected):
        if isinstance(b, list):
            array(a, b)
        elif isinstance(b, dict):
            assert a == b
        else:
            near(a, b)


def scalar_oracle(x, mode, native=False):
    n = len(x)
    if not native and not n:
        return None
    r = n // 40
    ordering = sorted(range(n), key=lambda i: (x[i], i))
    low = ordering[:r]
    high = ordering[-r:] if r or native else []
    selected = set(low + high)
    if mode == 'clip' and not r and native:
        return 'IndexError'
    ids = list(range(n))
    answer = [Fraction(v) for v in x]
    if mode == 'randomize':
        ids = [i for i in ids if i not in selected]
        return [answer[i] for i in ids], ids
    if mode not in ('keep', 'p-value'):
        if mode == 'clip' and r:
            for i in low: answer[i] = Fraction(x[low[-1]])
            for i in high: answer[i] = Fraction(x[high[0]])
        elif mode in ('zero', 'mean', 'mean+p-value'):
            replacement = Fraction(0) if mode == 'zero' else Fraction(sum(x), n) if n else Fraction(0)
            for i in selected: answer[i] = replacement
    return answer, ids


def normalization_oracle(a, b, mode):
    if mode == 'no':
        mean, sigma, count = D(0), D(1), 0
    else:
        ref = a if mode == 'train' else a + b
        count = len(ref); mean = sum(map(D, ref)) / count
        sigma = (sum((D(v) - mean) ** 2 for v in ref) / count).sqrt()
    if not sigma:
        def nonfinite(v):
            return {'nonfinite': 'nan' if D(v) == mean else '+inf' if D(v) > mean else '-inf'}
        return None, [[nonfinite(v)] for v in a], [[nonfinite(v)] for v in b]
    return {'mode': mode, 'mean': mean, 'std': sigma, 'reference_count': count}, [[(D(v) - mean) / sigma] for v in a], [[(D(v) - mean) / sigma] for v in b]


def probability_oracle(ps):
    return {'source_product': 1 - math.prod(1 - p for p in ps),
            'maximum_p': max(ps), 'bonferroni_minimum': min(Fraction(1), 10 * min(ps))}


def main():
    assert not (ROOT / 'results/FIRST_FAILURE.txt').exists()
    assert load('terminal.json')['state'] == 'completed'
    for item in load('manifest.json'):
        body = (ROOT / 'results' / item['file']).read_bytes()
        if item['file'].endswith('.gz'): body = gzip.decompress(body)
        assert hashlib.sha256(body).hexdigest() == item['uncompressed_sha256']
    native_source = (ROOT / 'vendor/linear_di.py').read_bytes()
    proof = load('source-isolation.json')
    assert hashlib.sha256(native_source).hexdigest() == proof['whole_file_sha256'] == '3f7f3cc905eee16419dba4097b0a88a1e36e3d7fe0c5e6350e0bf5f509824ce5'
    tree = ast.parse(native_source.decode())
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in proof['definitions']:
            assert hashlib.sha256(ast.get_source_segment(native_source.decode(), node).encode()).hexdigest() == proof['definitions'][node.name]
    assert proof['main_statement'] == 'train_metrics, val_metrics = normalize_and_stack(train_metrics, val_metrics)'
    assert hashlib.sha256(proof['main_statement'].encode()).hexdigest() == proof['main_statement_sha256']
    scalar = load('scalar.json.gz')
    expected_keys = list(product((0, 1, 2, 5, 10, 20, 39, 40, 41, 80, 100, 1000),
                                 ('ramp', 'reversed', 'constant', 'alternating', 'spike'),
                                 ('zero', 'mean', 'mean+p-value', 'clip', 'randomize', 'keep', 'p-value')))
    assert len(scalar) == len(expected_keys) == 420
    with localcontext() as context:
        context.prec = 60
        for i, (row, (n, pattern, mode)) in enumerate(zip(scalar, expected_keys)):
            assert (row['id'], row['n'], row['pattern'], row['mode']) == (i, n, pattern, mode)
            x = [k - n // 2 for k in range(n)]
            if pattern == 'reversed': x = x[::-1]
            if pattern == 'constant': x = [3] * n
            if pattern == 'alternating': x = [-1 if k % 2 == 0 else 1 for k in range(n)]
            if pattern == 'spike': x = ([0] * (n - 1) + [10 * n]) if n else []
            assert row['input'] == x
            guarded = scalar_oracle(x, mode)
            if guarded is None:
                assert row['guarded']['state'] == 'exception' and row['guarded']['type'] == 'ValueError'
            else:
                assert row['guarded']['state'] == 'returned'
                array(row['guarded']['output']['values'], [D(v.numerator) / v.denominator for v in guarded[0]])
                assert row['guarded']['output']['row_ids'] == guarded[1]
                assert row['guarded']['output']['tail_count'] == n // 40
            native = scalar_oracle(x, mode, native=True)
            if native == 'IndexError':
                assert row['native']['state'] == 'exception' and row['native']['type'] == 'IndexError'
            else:
                assert row['native']['state'] == 'returned'
                expected = [D(v.numerator) / v.denominator for v in native[0]]
                array(sorted(row['native']['output']), sorted(expected))
                if len(set(x)) == len(x): array(row['native']['output'], expected)
            comparison = row['native']['state'] == row['guarded']['state'] == 'returned' and n > 0
            matched = sorted(row['native']['output']) == sorted(row['guarded']['output']['values']) if comparison else None
            assert row['scalar_multiset_matches_guarded'] is matched
        rows = load('rows.json'); assert [r['n'] for r in rows] == [40, 41, 80, 100, 1000]
        for row in rows:
            n = row['n']; matrix = [[i, (73 * i + 17) % n] for i in range(n)]; assert row['input'] == matrix
            exclusions = []
            for column in (0, 1):
                order = sorted(range(n), key=lambda i: matrix[i][column]); r = n // 40
                exclusions.append(set(order[:r] + order[-r:]))
            kept = [[i for i in range(n) if i not in removed] for removed in exclusions]
            expected_native = [[matrix[a][0], matrix[b][1]] for a, b in zip(*kept)]
            array(row['native_matrix'], expected_native)
            mixed = [{'position': i, 'column0_row_id': a, 'column1_row_id': b}
                     for i, (a, b) in enumerate(zip(*kept)) if a != b]
            assert row['native_mixed_rows'] == mixed
            joint_ids = [i for i in range(n) if i not in exclusions[0] | exclusions[1]]
            assert row['joint'] == {'row_ids': joint_ids, 'values': [matrix[i] for i in joint_ids],
                                    'excluded_ids': sorted(exclusions[0] | exclusions[1])}
            assert row['no_trim_control'] == {'row_ids': list(range(n)), 'values': matrix}
        norms = load('normalization.json')
        keys = list(product((2, 5, 20, 40, 80), ('shifted', 'scaled', 'constant', 'alternating'), ('no', 'train', 'combined')))
        assert len(norms) == len(keys) == 60
        for i, (row, (n, pattern, mode)) in enumerate(zip(norms, keys)):
            assert (row['id'], row['n'], row['pattern'], row['mode']) == (i, n, pattern, mode)
            a = list(range(n)); b = [v + 2 for v in a]
            if pattern == 'scaled': b = [2 * v for v in a]
            if pattern == 'constant': a, b = [3] * n, list(range(n))
            if pattern == 'alternating': a = [-1 if v % 2 == 0 else 1 for v in a]; b = [-v for v in a]
            assert row['suspect'] == a and row['validation'] == b and row['native_main_effective_mode'] == 'train'
            ref, left, right = normalization_oracle(a, b, mode)
            assert row['native_direct']['state'] == 'returned'
            array(row['native_direct']['output'], [left, right])
            _, old_left, old_right = normalization_oracle(a, b, 'train')
            array(row['native_main_call']['output'], [old_left, old_right])
            if ref is None:
                assert row['guarded']['state'] == 'exception' and row['guarded']['type'] == 'ValueError'
            else:
                got = row['guarded']['output']; assert row['guarded']['state'] == 'returned'
                assert got['reference']['mode'] == mode and got['reference']['reference_count'] == ref['reference_count']
                near(got['reference']['mean'], ref['mean']); near(got['reference']['std'], ref['std'])
                array(got['suspect'], [v[0] for v in left]); array(got['validation'], [v[0] for v in right])
        fitting = load('fitting.json'); assert len(fitting) == 6
        for row, (mode, shift) in zip(fitting, product(('no', 'train', 'combined'), (0, 100))):
            assert row['mode'] == mode and row['heldout_shift'] == shift
            a, av = list(range(40)), list(range(2, 42)); b, bv = [v + shift for v in a], [v + shift for v in av]
            ref, _, _ = normalization_oracle(a, av, mode)
            near(row['reference']['mean'], ref['mean']); near(row['reference']['std'], ref['std'])
            assert row['reference']['reference_count'] == ref['reference_count'] and row['reference']['mode'] == mode
            array(row['heldout_suspect'], [(D(v) - ref['mean']) / ref['std'] for v in b])
            array(row['heldout_validation'], [(D(v) - ref['mean']) / ref['std'] for v in bv])
            _, full_left, full_right = normalization_oracle(a + b, av + bv, mode)
            array(row['native_full_array'], [full_left, full_right])
        for i in (0, 2, 4): assert fitting[i]['reference'] == fitting[i + 1]['reference']
        mergers = load('mergers.json.gz'); assert len(mergers) == 52766
        grid = list(map(Fraction, ('0', '.001', '.01', '.05', '.1', '.25', '.5', '.9', '1')))
        alpha = list(map(Fraction, ('.01', '.05', '.1')))
        position = 0; stress_failures = []; literal_errors = []; counts = defaultdict(lambda: [0, 0, 0])
        def check(row, ps):
            assert row['id'] == position
            assert len(row['probabilities']) == 10
            for observed, expected in zip(row['probabilities'], ps): near(observed, D(expected.numerator) / expected.denominator, 1e-40, 1e-12)
            expected_scores = probability_oracle(ps)
            assert expected_scores['source_product'] >= expected_scores['maximum_p']
            for name, expected in expected_scores.items():
                near(row['scores'][name], D(expected.numerator) / expected.denominator, 1e-40, 1e-12)
                assert row['rejections'][name] == [expected < a for a in alpha], (row['id'], name, row['scores'][name], expected)
            assert math.isfinite(row['scores']['literal_formula']) and 0 <= row['scores']['literal_formula'] <= 1
            exact_product = D(expected_scores['source_product'].numerator) / expected_scores['source_product'].denominator
            literal_error = abs(D(str(row['scores']['literal_formula'])) - exact_product)
            assert literal_error <= D('1e-14'), (row['id'], 'literal formula exceeds rounding envelope')
            literal_errors.append(literal_error)
            if row['kind'] == 'stress':
                actual = D(str(row['scores']['literal_formula'])); exact = D(expected_scores['source_product'].numerator) / expected_scores['source_product'].denominator
                if abs(actual - exact) > max(D('1e-40'), abs(exact) * D('1e-12')): stress_failures.append(row['id'])
        for indices in combinations_with_replacement(range(9), 10):
            row = mergers[position]; assert row['kind'] == 'grid' and row['indices'] == list(indices)
            check(row, [grid[i] for i in indices]); position += 1
        assert position == 43758
        for family, power, t in product(('comonotone', 'shifted', 'alternating'), (1, 2, 4), range(1000)):
            row = mergers[position]; assert (row['kind'], row['family'], row['power'], row['t']) == ('dependence', family, power, t)
            ps = []
            for i in range(10):
                rank = t if family == 'comonotone' else (t + 100 * i) % 1000 if family == 'shifted' else t if i % 2 == 0 else 999 - t
                ps.append(Fraction(rank + 1, 1000) ** power)
            check(row, ps)
            for name, rejections in row['rejections'].items():
                key = (family, power, name)
                for j, rejected in enumerate(rejections): counts[key][j] += int(rejected)
            position += 1
        for text, pattern in product(('1e-30', '1e-20', '1e-12', '1e-8'), ('equal', 'one_nonzero')):
            row = mergers[position]; assert (row['kind'], row['probability'], row['pattern']) == ('stress', text, pattern)
            ps = [Fraction(text)] * 10 if pattern == 'equal' else [Fraction(text)] + [Fraction(0)] * 9
            check(row, ps); position += 1
        assert position == len(mergers)
        # Under each power1 construction, every marginal rank is discrete uniform.
        for (family, power, name), tally in counts.items():
            if power == 1:
                assert all(Fraction(number, 1000) <= a for number, a in zip(tally, alpha)), (family, name, tally)
    invalid = load('invalid.json'); assert len(invalid['mergers']) == 8 and len(invalid['shape_guards']) == 4
    expected_invalid = [[], [0.1] * 9, [0.1] * 11, [-0.1] + [0.1] * 9, [1.1] + [0.1] * 9,
                        [{'nonfinite': 'nan'}] + [0.1] * 9, [{'nonfinite': '+inf'}] + [0.1] * 9, ['x'] + [0.1] * 9]
    for i, row in enumerate(invalid['mergers']):
        assert row['input'] == expected_invalid[i]
        assert row['id'] == i and row['result']['state'] == 'exception' and row['result']['type'] == 'ValueError'
    for row in invalid['shape_guards']: assert row['state'] == 'exception' and row['type'] == 'ValueError'
    summary = load('summary.json')
    assert summary['scalar_cases'] == 420 and summary['row_identity_cases'] == 5 and summary['normalization_cases'] == 60
    assert summary['fit_reference_cases'] == 6 and summary['merger_multisets'] == 43758 and summary['dependence_vectors'] == 9000 and summary['numerical_stresses'] == 8
    assert summary['scalar_native_outcomes'] == dict(Counter(r['native']['state'] for r in scalar))
    assert summary['scalar_mismatches_where_both_return'] == sum(r['scalar_multiset_matches_guarded'] is False for r in scalar)
    assert summary['scalar_native_exceptions'] == sum(r['native']['state'] == 'exception' for r in scalar)
    assert summary['row_native_mixed'] == [len(r['native_mixed_rows']) for r in rows]
    print(json.dumps({'state': 'passed', 'scalar_cases': 420, 'normalization_cases': 60, 'row_cases': 5,
                      'fit_reference_cases': 6, 'merger_cases': 52766, 'literal_stress_outside_tolerance': stress_failures,
                      'all_literal_formula_values_checked': len(literal_errors),
                      'maximum_literal_absolute_difference': str(max(literal_errors)),
                      'exact_rejection_counts': [{'family': f, 'power': p, 'method': m, 'counts_at_alpha_001_005_01': tally,
                                                  'denominator': 1000} for (f, p, m), tally in counts.items()],
                      'scope': 'Complete authored oracles; no model inference, general calibration or ownership verdict'}, indent=2))


if __name__ == '__main__':
    main()
