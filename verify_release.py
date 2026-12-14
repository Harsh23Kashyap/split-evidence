"""Verify protected evidence, every independent endpoint, fresh execution and UI math."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def main():
    for manifest in ('SCIENTIFIC_SEAL.json', 'WEBSITE_RELEASE.json', 'VALIDATION_SUPPLEMENT.json'):
        for name, digest in json.loads((ROOT / manifest).read_text()).items():
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, (manifest, name)
    for name, item in json.loads((ROOT / 'SOURCE_EXECUTION.json').read_text())['executed_sources'].items():
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256'], name
    for command in ([sys.executable, 'check_results.py'], [sys.executable, 'reproduce_portable.py'],
                    [sys.executable, 'build_site_data.py', '--check'], ['node', 'check_browser_math.mjs']):
        subprocess.run(command, cwd=ROOT, check=True)
    runtime = {str(p.relative_to(ROOT)) for p in (ROOT / 'site').rglob('*') if p.is_file()}
    assert runtime == set(json.loads((ROOT / 'WEBSITE_RELEASE.json').read_text()))
    print('PASS: source provenance, all scientific and website seals, independent complete checks, fresh census and browser arithmetic.')

if __name__ == '__main__':
    main()
