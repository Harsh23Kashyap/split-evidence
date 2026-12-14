"""Project the complete native fixtures and validated dependence summaries."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def read(name):
    p = ROOT / 'results' / name
    body = p.read_bytes()
    return json.loads(gzip.decompress(body) if name.endswith('.gz') else body)


def main():
    for name in ('independent-check.json', 'independent-check-coverage.json', 'FRESH_REPRODUCTION.json'):
        assert json.loads((ROOT / name).read_text())['state'] == 'passed', name
    for item in read('manifest.json'):
        p = ROOT / 'results' / item['file']; body = p.read_bytes()
        if p.suffix == '.gz': body = gzip.decompress(body)
        assert hashlib.sha256(body).hexdigest() == item['uncompressed_sha256']
    result = {'scalar': read('scalar.json.gz'), 'rows': read('rows.json'),
              'normalization': read('normalization.json'), 'fitting': read('fitting.json'),
              'summary': read('summary.json'), 'isolation': read('source-isolation.json'),
              'calibration': json.loads((ROOT / 'independent-check-coverage.json').read_text())['exact_rejection_counts'],
              'meta': {'state': 'independently_checked', 'original_execution_commit': read('execution.json')['commit'],
                       'source_paper': 'https://arxiv.org/pdf/2406.06443v1',
                       'source_code_commit': '6f25d41f133c94b1272341f11224ae6f628c7b5e',
                       'scope': 'Authored native operator and exact decision diagnostics; no model forward passes, membership verdict or legal ownership test'}}
    assert len(result['scalar']) == 420 and len(result['rows']) == 5 and len(result['normalization']) == 60 and len(result['fitting']) == 6
    body = json.dumps(result, separators=(',', ':'), allow_nan=False) + '\n'
    target = ROOT / 'site/study.json'
    if '--check' in sys.argv: assert target.read_text() == body
    else: target.write_text(body)
    print('PASS: all420scalar/60normalization/5row/6fit fixtures and27exact dependence summaries retained.')


if __name__ == '__main__':
    main()
