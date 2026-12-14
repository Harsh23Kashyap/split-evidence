"""Run an isolated fresh census, validate it, and compare all scientific bodies."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import math
import tempfile

ROOT = Path(__file__).resolve().parent
INPUTS = ('study.py', 'cohort.py', 'operators.py', 'native.py', 'check_results.py', 'PROTOCOL.md', 'vendor/linear_di.py')


def main():
    names = [item['file'] for item in json.loads((ROOT / 'results/manifest.json').read_text())]
    with tempfile.TemporaryDirectory(prefix='split-evidence-fresh-') as directory:
        target = Path(directory)
        for name in INPUTS:
            p = target / name
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, p)
        for command in (['git', 'init', '-q'], ['git', 'add', '.'],
                        ['git', '-c', 'user.name=Reproduction', '-c', 'user.email=reproduction@example.invalid',
                         'commit', '-qm', 'Attest copied study inputs']):
            subprocess.run(command, cwd=target, check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, '-u', 'study.py'], cwd=target, check=True, stdout=subprocess.DEVNULL)
        check = subprocess.check_output([sys.executable, 'check_results.py'], cwd=target, text=True)
        assert json.loads(check)['state'] == 'passed'
        retained = ROOT / 'qa/portability-fresh-results'
        assert not retained.exists(), 'Fresh portability evidence already exists; preserve it'
        shutil.copytree(target / 'results', retained)
        proof = []
        changed_order_ids = []
        for name in names:
            original = (ROOT / 'results' / name).read_bytes()
            fresh = (target / 'results' / name).read_bytes()
            if name.endswith('.gz'):
                original, fresh = gzip.decompress(original), gzip.decompress(fresh)
            left, right = json.loads(original), json.loads(fresh)
            count = {'compared_numbers': 0, 'nonidentical_numbers': 0, 'max_absolute_difference': 0.0}
            if name == 'scalar.json.gz':
                for a, b in zip(left, right):
                    if len(set(a['input'])) < len(a['input']) and a['native']['state'] == b['native']['state'] == 'returned':
                        if a['native']['output'] != b['native']['output']:
                            changed_order_ids.append(a['id'])
                        a['native']['output'] = sorted(a['native']['output'])
                        b['native']['output'] = sorted(b['native']['output'])
            def compare(a, b, path=()):
                assert type(a) is type(b), (name, path, 'type differs')
                if isinstance(a, float):
                    assert math.isfinite(a) and math.isfinite(b)
                    delta = abs(a-b)
                    count['compared_numbers'] += 1
                    count['nonidentical_numbers'] += a != b
                    count['max_absolute_difference'] = max(count['max_absolute_difference'], delta)
                    absolute = 1e-40 if name == 'mergers.json.gz' and 'scores' in path and left[path[0]]['kind'] == 'stress' else 1e-12
                    assert math.isclose(a, b, rel_tol=1e-12, abs_tol=absolute), (name, path, a, b)
                elif isinstance(a, dict):
                    assert a.keys() == b.keys(), (name, path, 'keys differ')
                    for key in a: compare(a[key], b[key], path + (key,))
                elif isinstance(a, list):
                    assert len(a) == len(b), (name, path, 'length differs')
                    for i, (x, y) in enumerate(zip(a, b)): compare(x, y, path + (i,))
                else:
                    assert a == b, (name, path, a, b)
            compare(left, right)
            manifest = json.loads((target / 'results/manifest.json').read_text())
            assert next(x['uncompressed_sha256'] for x in manifest if x['file'] == name) == hashlib.sha256(fresh).hexdigest()
            proof.append({'file': name, 'original_uncompressed_sha256': hashlib.sha256(original).hexdigest(),
                          'fresh_uncompressed_sha256': hashlib.sha256(fresh).hexdigest(),
                          'raw_body_byte_identical': original == fresh, 'protocol_comparison_passed': True, **count})
        result = {'state': 'passed', 'files': proof, 'changed_native_tie_order_fixture_ids': changed_order_ids,
                  'fresh_independent_check_passed': True, 'fresh_results_directory': str(retained.relative_to(ROOT)),
                  'scope': 'Protocol-defined comparison; raw byte identity reported separately; original evidence unchanged'}
        (ROOT / 'qa/portability-comparison.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
