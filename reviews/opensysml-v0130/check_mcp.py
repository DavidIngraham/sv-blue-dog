"""Check the pinned MCP's catalog, exact model inputs and real failure review."""
import argparse
import json
import os
from pathlib import Path
import select
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
PIN = json.loads((ROOT/'tools/boat_analysis/model/opensysml.json').read_text())
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--baseline-binary', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=False)


def session(binary, label, exercise):
    responses = []
    with (args.output/(label+'.stderr')).open('w') as errors:
        process = subprocess.Popen([str(binary.resolve()), '-root', str(ROOT/'models')],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, text=True,
            env=dict(os.environ, GOMEMLIMIT='2GiB', GOMAXPROCS='2'))
        def call(method, params):
            ident = len(responses)+1
            process.stdin.write(json.dumps(dict(jsonrpc='2.0', id=ident, method=method, params=params))+'\n')
            process.stdin.flush()
            deadline = time.monotonic()+180
            while time.monotonic() < deadline:
                if select.select([process.stdout], [], [], 1)[0]:
                    line = process.stdout.readline()
                    if not line:
                        raise RuntimeError('MCP exited before answering '+method)
                    response = json.loads(line)
                    if response.get('id') == ident:
                        responses.append(response)
                        if 'error' in response:
                            raise RuntimeError(response)
                        return response['result']
            raise TimeoutError(method)
        try:
            info = call('initialize', dict(protocolVersion='2025-03-26', capabilities={},
                        clientInfo=dict(name='v0130-compatibility', version='1')))
            process.stdin.write(json.dumps(dict(jsonrpc='2.0', method='notifications/initialized'))+'\n')
            process.stdin.flush()
            catalog = call('tools/list', {})['tools']
            if exercise:
                assert info['serverInfo']['version'] == 'develop-'+PIN['commit'][:9]
                files = sorted(str(p.relative_to(ROOT/'models')) for p in (ROOT/'models').rglob('*.sysml'))
                assert len(files) == 8
                parsed = call('tools/call', dict(name='parse', arguments=dict(paths=files)))
                assert not parsed.get('isError'), parsed
                diagnostics = parsed['structuredContent'].get('diagnostics', [])
                assert len(diagnostics) == 7 and all(d['severity']=='warning' for d in diagnostics)
                result = call('tools/call', dict(name='run_analysis', arguments=dict(
                    modelHash=parsed['structuredContent']['modelHash'], symbolId='FailureAnalysis::DesignFailureReview',
                    subjectSymbolId='BlueDog::Analyses::Safety::DFMEA::starter')))
                assert not result.get('isError'), result
                text = '\n'.join(c.get('text', '') for c in result.get('content', []))
                for expected in ('modeCount = 15', 'safetyCriticalCount = 13', 'unresolvedCriticalCount = 13',
                                 'openActionCount = 15', 'reviewReady = false'):
                    assert expected in text, (expected, text)
        finally:
            process.stdin.close()
            process.wait(timeout=30)
            (args.output/(label+'.json')).write_text(json.dumps(dict(responses=responses,exitCode=process.returncode),indent=2)+'\n')
        assert process.returncode == 0
    return catalog


def structural(value):
    if isinstance(value, dict):
        return {k:structural(v) for k,v in value.items() if k not in ('description', 'title')}
    if isinstance(value, list):
        return [structural(v) for v in value]
    return value


baseline = session(args.baseline_binary, 'baseline', False)
current = session(ROOT/'.tools'/('develop-'+PIN['commit'][:9])/'sysml-mcp', 'candidate', True)
old = {tool['name']:tool['inputSchema'] for tool in baseline}
new = {tool['name']:tool['inputSchema'] for tool in current}
assert old.keys() <= new.keys()
changes = {name:dict(before=structural(schema), after=structural(new[name]))
           for name,schema in old.items() if structural(schema) != structural(new[name])}
receipt = dict(compilerCommit=PIN['commit'], baselineTools=len(old), candidateTools=len(new),
               baselineNamesRetained=True, schemaChanges=changes, warnings=7, failureReviewPassed=True)
(args.output/'comparison.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({**receipt,'schemaChanges':list(changes)}))
