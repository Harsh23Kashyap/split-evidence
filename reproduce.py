"""Run an isolated fresh census, validate it, and compare all scientific bodies."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
INPUTS = ('study.py', 'cohort.py', 'operators.py', 'native.py', 'check_results.py', 'PROTOCOL.md', 'vendor/linear_di.py')


def main():
    names = [item['file'] for item in json.loads((ROOT / 'results/manifest.json').read_text())] + ['manifest.json']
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
        proof = []
        for name in names:
            original = (ROOT / 'results' / name).read_bytes()
            fresh = (target / 'results' / name).read_bytes()
            if name.endswith('.gz'):
                original, fresh = gzip.decompress(original), gzip.decompress(fresh)
            assert original == fresh, ('Scientific body differs; preserve originals and review platform drift', name)
            proof.append({'file': name, 'uncompressed_sha256': hashlib.sha256(original).hexdigest(),
                          'scientific_body_byte_identical': True})
        print(json.dumps({'state': 'passed', 'files': proof, 'fresh_independent_check_passed': True,
                          'execution_metadata_timing_and_gzip_containers_excluded': True,
                          'scope': 'Fresh execution on this recorded runtime; not an untested cross-platform bit-identity claim'}, indent=2))


if __name__ == '__main__':
    main()
