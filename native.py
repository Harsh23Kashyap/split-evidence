"""Execute only the two vetted NumPy functions and one native call statement."""
import ast
import hashlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'vendor/linear_di.py'
SOURCE_SHA256 = '3f7f3cc905eee16419dba4097b0a88a1e36e3d7fe0c5e6350e0bf5f509824ce5'
NAMES = ('remove_outliers', 'normalize_and_stack')


def acquire():
    body = SOURCE.read_bytes()
    assert hashlib.sha256(body).hexdigest() == SOURCE_SHA256
    text = body.decode()
    tree = ast.parse(text)
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in NAMES]
    assert len(selected) == 2 and {node.name for node in selected} == set(NAMES)
    assert all(not node.decorator_list for node in selected)
    namespace = {'np': np}
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(SOURCE), 'exec'), namespace)
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
    calls = [node for node in ast.walk(main)
             if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
             and isinstance(node.value.func, ast.Name) and node.value.func.id == 'normalize_and_stack']
    assert len(calls) == 1
    statement = calls[0]
    assert not statement.value.keywords
    assert [arg.id for arg in statement.value.args] == ['train_metrics', 'val_metrics']
    assert ast.unparse(statement.targets[0]) == '(train_metrics, val_metrics)'
    compiled = compile(ast.Module(body=[statement], type_ignores=[]), str(SOURCE), 'exec')

    def main_normalization(train, validation):
        scope = {'normalize_and_stack': namespace['normalize_and_stack'],
                 'train_metrics': train, 'val_metrics': validation}
        exec(compiled, scope)
        return scope['train_metrics'], scope['val_metrics']

    proof = {'upstream_commit': '6f25d41f133c94b1272341f11224ae6f628c7b5e',
             'whole_file_sha256': SOURCE_SHA256,
             'definitions': {node.name: hashlib.sha256(ast.get_source_segment(text, node).encode()).hexdigest()
                             for node in selected},
             'main_statement': ast.get_source_segment(text, statement),
             'main_statement_sha256': hashlib.sha256(ast.get_source_segment(text, statement).encode()).hexdigest(),
             'scope': 'Two selected definitions plus one call assignment; no module import, model, CLI or notebook execution'}
    return namespace['remove_outliers'], namespace['normalize_and_stack'], main_normalization, proof
