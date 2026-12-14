"""First frozen authored preprocessing and dependent-test census."""
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import time
import traceback
import warnings

import numpy as np

import cohort
from native import acquire
from operators import preprocess, joint_remove, normalize, fit_reference, apply_reference, merge

ROOT = Path(__file__).resolve().parent
METHODS = ('source_product', 'maximum_p', 'bonferroni_minimum')


def clean(value):
    if isinstance(value, np.ndarray):
        return clean(value.tolist())
    if isinstance(value, np.generic):
        return clean(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return {'nonfinite': 'nan' if math.isnan(value) else '+inf' if value > 0 else '-inf'}
    if isinstance(value, (list, tuple)):
        return [clean(x) for x in value]
    if isinstance(value, dict):
        return {key: clean(x) for key, x in value.items()}
    return value


def capture(action):
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always')
        try:
            output = clean(action())
            result = {'state': 'returned', 'output': output}
        except (ValueError, IndexError) as error:
            result = {'state': 'exception', 'type': type(error).__name__, 'message': str(error)}
        result['warnings'] = [{'type': x.category.__name__, 'message': str(x.message)} for x in seen]
        return result


def decisions(scores):
    return {name: [scores[name] < float(alpha) for alpha in cohort.ALPHAS] for name in METHODS}


def main():
    out = ROOT / 'results'
    if out.exists():
        raise SystemExit('First results already exist; refusing overwrite.')
    out.mkdir()
    start = time.monotonic()
    try:
        remove, native_normalize, main_call, source = acquire()
        scalar = []
        for n in cohort.LENGTHS:
            for pattern in cohort.PATTERNS:
                values = cohort.scalar(n, pattern)
                for mode in cohort.MODES:
                    native = capture(lambda: remove(np.asarray(values, dtype=np.float64), outliers=mode))
                    guarded = capture(lambda: preprocess(values, mode))
                    comparable = n > 0 and native['state'] == guarded['state'] == 'returned'
                    matches = sorted(native['output']) == sorted(guarded['output']['values']) if comparable else None
                    scalar.append({'id': len(scalar), 'n': n, 'pattern': pattern, 'mode': mode,
                                   'input': values, 'native': native, 'guarded': guarded,
                                   'scalar_multiset_matches_guarded': matches})
        assert len(scalar) == 420
        row_cases = []
        for n in (40, 41, 80, 100, 1000):
            matrix = [[i, (73 * i + 17) % n] for i in range(n)]
            columns = [remove(np.asarray(column, dtype=np.float64), outliers='randomize') for column in zip(*matrix)]
            native_matrix = np.stack(columns, axis=1).tolist()
            inverse = pow(73, -1, n)
            mixed = []
            for position, row in enumerate(native_matrix):
                left = int(row[0]); right = (inverse * (int(row[1]) - 17)) % n
                assert row[0] == left and matrix[right][1] == row[1]
                if left != right:
                    mixed.append({'position': position, 'column0_row_id': left, 'column1_row_id': right})
            row_cases.append({'n': n, 'input': matrix, 'native_matrix': native_matrix, 'native_mixed_rows': mixed,
                              'joint': joint_remove(matrix), 'no_trim_control': {'row_ids': list(range(n)), 'values': matrix}})
        normalization = []
        for n in (2, 5, 20, 40, 80):
            for pattern in ('shifted', 'scaled', 'constant', 'alternating'):
                a, b = cohort.normalization(n, pattern)
                for mode in cohort.NORMALIZATIONS:
                    def arguments():
                        return [np.asarray(a, dtype=np.float64)], [np.asarray(b, dtype=np.float64)]
                    normalization.append({'id': len(normalization), 'n': n, 'pattern': pattern, 'mode': mode,
                                          'suspect': a, 'validation': b,
                                          'native_direct': capture(lambda: native_normalize(*arguments(), normalize=mode)),
                                          'native_main_call': capture(lambda: main_call(*arguments())),
                                          'native_main_effective_mode': 'train',
                                          'guarded': capture(lambda: normalize(a, b, mode))})
        assert len(normalization) == 60
        fitting = []
        a, av = list(range(40)), list(range(2, 42))
        for mode in cohort.NORMALIZATIONS:
            reference = fit_reference(a, av, mode)
            for shift in (0, 100):
                b, bv = [i + shift for i in a], [i + shift for i in av]
                full_a, full_v = a + b, av + bv
                direct = native_normalize([np.asarray(full_a, dtype=np.float64)], [np.asarray(full_v, dtype=np.float64)], normalize=mode)
                fitting.append({'mode': mode, 'heldout_shift': shift, 'reference': reference.copy(),
                                'heldout_suspect': apply_reference(b, reference), 'heldout_validation': apply_reference(bv, reference),
                                'native_full_array': clean(direct)})
        merger_cases = []
        for indices, probabilities in cohort.merger_grid():
            scores = merge(probabilities)
            merger_cases.append({'id': len(merger_cases), 'kind': 'grid', 'indices': indices,
                                 'probabilities': probabilities, 'scores': scores, 'rejections': decisions(scores)})
        assert len(merger_cases) == 43758
        for family in ('comonotone', 'shifted', 'alternating'):
            for power in (1, 2, 4):
                for t in range(1000):
                    probabilities = cohort.dependent_probabilities(family, power, t)
                    scores = merge(probabilities)
                    merger_cases.append({'id': len(merger_cases), 'kind': 'dependence', 'family': family,
                                         'power': power, 't': t, 'probabilities': probabilities,
                                         'scores': scores, 'rejections': decisions(scores)})
        for text in ('1e-30', '1e-20', '1e-12', '1e-8'):
            for pattern in ('equal', 'one_nonzero'):
                probabilities = [float(text)] * 10 if pattern == 'equal' else [float(text)] + [0.0] * 9
                scores = merge(probabilities)
                merger_cases.append({'id': len(merger_cases), 'kind': 'stress', 'probability': text,
                                     'pattern': pattern, 'probabilities': probabilities,
                                     'scores': scores, 'rejections': decisions(scores)})
        assert len(merger_cases) == 52766
        invalid_inputs = [[], [0.1] * 9, [0.1] * 11, [-0.1] + [0.1] * 9, [1.1] + [0.1] * 9,
                          [float('nan')] + [0.1] * 9, [float('inf')] + [0.1] * 9, ['x'] + [0.1] * 9]
        invalid = [{'id': i, 'input': clean(x), 'result': capture(lambda x=x: merge(x))} for i, x in enumerate(invalid_inputs)]
        shape_guards = [capture(lambda: normalize([], [1], 'train')),
                        capture(lambda: normalize([float('nan'), 1], [1, 2], 'train')),
                        capture(lambda: joint_remove([[1, 2], [3]])),
                        capture(lambda: joint_remove([[1, 2], [3, 'x']]))]
        summary = {'scalar_cases': 420, 'row_identity_cases': 5, 'normalization_cases': 60, 'fit_reference_cases': 6,
                   'merger_multisets': 43758, 'dependence_vectors': 9000, 'numerical_stresses': 8,
                   'invalid_merger_guards': 8, 'invalid_shape_guards': 4,
                   'scalar_native_outcomes': dict(Counter(r['native']['state'] for r in scalar)),
                   'scalar_mismatches_where_both_return': sum(r['scalar_multiset_matches_guarded'] is False for r in scalar),
                   'scalar_native_exceptions': sum(r['native']['state'] == 'exception' for r in scalar),
                   'row_native_mixed': [len(r['native_mixed_rows']) for r in row_cases],
                   'scope': 'Authored native preprocessing and exact decision diagnostics; no LLM inference or legal/membership verdict'}
        manifest = []
        outputs = {'scalar.json.gz': scalar, 'rows.json': row_cases, 'normalization.json': normalization,
                   'fitting.json': fitting, 'mergers.json.gz': merger_cases,
                   'invalid.json': {'mergers': invalid, 'shape_guards': shape_guards},
                   'source-isolation.json': source, 'summary.json': summary}
        for name, value in outputs.items():
            body = (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
            (out / name).write_bytes(gzip.compress(body) if name.endswith('.gz') else body)
            manifest.append({'file': name, 'uncompressed_sha256': hashlib.sha256(body).hexdigest()})
        (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        names = ['study.py', 'cohort.py', 'operators.py', 'native.py', 'check_results.py', 'PROTOCOL.md', 'vendor/linear_di.py']
        assert 'torch' not in sys.modules and 'transformers' not in sys.modules
        execution = {'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                     'source_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names},
                     'python': sys.version, 'numpy': np.__version__, 'platform': platform.platform(),
                     'native_numeric_dtype': 'float64', 'no_model_or_gpu_execution': True}
        (out / 'execution.json').write_text(json.dumps(execution, indent=2) + '\n')
        terminal = {'state': 'completed', 'elapsed_seconds': time.monotonic() - start}
        (out / 'terminal.json').write_text(json.dumps(terminal, indent=2) + '\n')
        print('Completed frozen authored cohorts; independent validation still required.')
    except BaseException:
        (out / 'FIRST_FAILURE.txt').write_text(traceback.format_exc())
        raise


if __name__ == '__main__':
    main()
