#!/usr/bin/env python3
"""Compare native validation on the exact standalone Gorge reference inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / 'reviews/standalone-gorge-challenge/validation-summary.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(binary, output, timeout, sources):
    """Use a fresh process so child max RSS belongs to this invocation alone."""
    started = time.monotonic()
    with output.with_suffix('.stdout').open('wb') as stdout, output.with_suffix('.stderr').open('wb') as stderr:
        try:
            result = subprocess.run([binary, *sources, '-validate', '-json'], cwd=ROOT,
                                    stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                    timeout=timeout, check=False)
            status = {'exitCode': result.returncode, 'timedOut': False}
        except subprocess.TimeoutExpired:
            status = {'exitCode': None, 'timedOut': True}
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    # Linux reports KiB; macOS reports bytes. Preserve the platform explicitly.
    status.update(seconds=time.monotonic() - started, maxRss=usage.ru_maxrss,
                  maxRssUnit='bytes' if sys.platform == 'darwin' else 'KiB',
                  userSeconds=usage.ru_utime, systemSeconds=usage.ru_stime)
    output.write_text(json.dumps(status, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', action='append', required=True, metavar='LABEL=PATH')
    parser.add_argument('--output', type=Path, required=True, help='New evidence directory; never overwritten')
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--timeout', type=float, default=180)
    args = parser.parse_args()
    if args.runs < 1 or args.timeout <= 0:
        parser.error('runs and timeout must be positive')
    binaries = {}
    for entry in args.binary:
        label, separator, path = entry.partition('=')
        if not separator or not label or not all(c.isalnum() or c in '-_' for c in label) or label in binaries:
            parser.error('binary labels must be unique letters, digits, hyphens or underscores')
        binary = Path(path).expanduser().resolve()
        if not binary.is_file() or not os.access(binary, os.X_OK):
            parser.error(f'not an executable: {binary}')
        binaries[label] = binary
    hashes = json.loads(REFERENCE.read_text())['native']['sourceHashes']
    sources = sorted(hashes)
    actual_sources = sorted(str(p.relative_to(ROOT)) for p in (ROOT / 'models').rglob('*.sysml'))
    if len(sources) != 8 or actual_sources != sources or any(digest(ROOT / p) != hashes[p] for p in sources):
        parser.error('model input set or bytes differ from the eight standalone Gorge reference inputs')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    evidence = {
        'schemaVersion': 'bluedog.native-validation-ab.v1',
        'baseCommit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'sourceHashes': hashes, 'referenceSha256': digest(REFERENCE), 'harnessSha256': digest(Path(__file__)),
        'platform': sys.platform, 'flags': ['-validate', '-json'],
        'runtimeEnvironment': {k: os.environ.get(k) for k in ('GOGC', 'GOMEMLIMIT', 'GOMAXPROCS', 'XDG_CACHE_HOME')},
        'timeoutSeconds': args.timeout, 'binaries': {}, 'runs': [],
    }
    for label, binary in binaries.items():
        version = subprocess.run([str(binary), '-version'], capture_output=True, text=True, timeout=30)
        evidence['binaries'][label] = {'path': str(binary), 'sha256': digest(binary),
                                     'version': version.stdout, 'versionStderr': version.stderr,
                                     'versionExitCode': version.returncode}
    signatures = []
    for iteration in range(1, args.runs + 1):
        for label, binary in binaries.items():
            path = output / f'{label}-{iteration}.json'
            subprocess.run([sys.executable, str(Path(__file__).resolve()), '--measure', str(binary),
                            str(path), str(args.timeout), *sources], check=True)
            record = json.loads(path.read_text())
            record.update(label=label, iteration=iteration,
                          command=[str(binary), *sources, '-validate', '-json'],
                          stdoutSha256=digest(path.with_suffix('.stdout')),
                          stderrSha256=digest(path.with_suffix('.stderr')))
            try:
                report = json.loads(path.with_suffix('.stdout').read_text())
                diagnostics = report.get('diagnostics') or []
                record['diagnostics'] = diagnostics
                record['report'] = report
                record['validJson'] = isinstance(report, dict) and isinstance(diagnostics, list)
            except (ValueError, AttributeError) as error:
                record.update(validJson=False, jsonError=str(error))
            record['completed'] = not record['timedOut'] and record['validJson']
            signatures.append((record['exitCode'], json.dumps(record.get('diagnostics'), sort_keys=True)))
            evidence['runs'].append(record)
            (output / 'summary.json').write_text(json.dumps(evidence, indent=2) + '\n')
            print(label, iteration, record['exitCode'], round(record['seconds'], 3), 'seconds', flush=True)
    evidence['inputsUnchanged'] = all(digest(ROOT / p) == hashes[p] for p in sources)
    evidence['repeatableByBinary'] = {
        label: all(r['completed'] for r in evidence['runs'] if r['label'] == label)
        and len({(r['exitCode'], json.dumps(r.get('diagnostics'), sort_keys=True))
                 for r in evidence['runs'] if r['label'] == label}) == 1
        for label in binaries
    }
    evidence['diagnosticAndExitParity'] = (all(r['completed'] for r in evidence['runs'])
                                           and len(set(signatures)) == 1 and evidence['inputsUnchanged'])
    evidence['successfulValidation'] = all(r['completed'] and r['exitCode'] == 0
        and not any(d.get('severity') == 'error' for d in r['diagnostics']) for r in evidence['runs'])
    evidence['mediansSeconds'] = {label: statistics.median(r['seconds'] for r in evidence['runs']
        if r['label'] == label) for label in binaries}
    (output / 'summary.json').write_text(json.dumps(evidence, indent=2) + '\n')
    return 0 if evidence['diagnosticAndExitParity'] and evidence['successfulValidation'] else 1


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--measure':
        measure(sys.argv[2], Path(sys.argv[3]), float(sys.argv[4]), sys.argv[5:])
    else:
        raise SystemExit(main())
