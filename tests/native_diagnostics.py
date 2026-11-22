"""Exact warning baseline for the unchanged eight inputs on the upgraded engine."""
from collections import Counter
from pathlib import Path

from tools.boat_analysis.model.runtime import ROOT

MESSAGE = "Duplicate of inherited member name 'result' from Case"
POSITIONS = ((9201,25),(9214,64),(9215,69),(9216,68),(9217,69),(9218,63),(9219,65))


def assert_model_diagnostics(diagnostics, *, runtime=False, model_path=ROOT/"models/blue-dog.sysml", line_offset=0):
    """Keep all seven reviewed warnings visible and reject any other static diagnostic."""
    diagnostics = diagnostics or []
    model_path=Path(model_path)
    positions=tuple((line+line_offset,column) for line,column in POSITIONS)
    expected = Counter((line, column, 'warning', MESSAGE) for line,column in positions)
    actual = []
    for diagnostic in diagnostics:
        if isinstance(diagnostic, str):
            for line,column in positions:
                suffix = f'{model_path.as_posix()}:{line}:{column}: warning: {MESSAGE}'
                if diagnostic == suffix:
                    actual.append((line,column,'warning',MESSAGE))
                    break
            else:
                raise AssertionError(f'Unexpected native diagnostic: {diagnostic}')
            continue
        if runtime and diagnostic.get('pass') == 'runtime':
            continue
        assert diagnostic.get('code') == 'name-conflict', diagnostic
        assert Path(diagnostic['file']).as_posix() in (model_path.as_posix(),model_path.relative_to(ROOT).as_posix() if model_path.is_relative_to(ROOT) else model_path.as_posix()), diagnostic
        actual.append((diagnostic['line'],diagnostic['column'],diagnostic['severity'],diagnostic['message']))
    assert Counter(actual) == expected, diagnostics
