"""Compare native failure-review execution using stock and forked OpenSysML."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock', type=Path, required=True)
    parser.add_argument('--fork', type=Path, required=True)
    parser.add_argument('--extensions', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    models = sorted(ROOT.glob('models/**/*.sysml'))
    if len(models) != 8:
        raise ValueError('The comparison requires the eight baseline model inputs')
    libraries = args.extensions.resolve() / 'libraries'
    subject = 'BlueDog::Analyses::Safety::DFMEA::starter'
    records = {}
    for label, binary in (('stock', args.stock), ('fork', args.fork)):
        binary = binary.resolve()
        version = subprocess.check_output([str(binary), '-version'], text=True)
        if label == 'stock' and 'df402e904b2d227aef4718b908adcf3630241706' not in version:
            raise ValueError('The stock control must identify the exact v0.13.0 commit')
        inputs = [str(path.relative_to(ROOT)) for path in models]
        external = [str(libraries/'FailureAnalysis.sysml')] if label == 'stock' else []
        command = [str(binary), *inputs, *external, '-instantiate', subject,
                   '-analysis', 'FailureAnalysis::DesignFailureReview ' + subject, '-json']
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=180)
        (args.output/(label+'.json')).write_text(result.stdout)
        (args.output/(label+'.stderr.txt')).write_text(result.stderr)
        report = json.loads(result.stdout)
        if result.returncode or report.get('status') != 'holds':
            raise RuntimeError(label + ' did not execute the failure review: ' + result.stdout)
        values = report['checks'][0]['values']
        expected = {'modeCount':'15','safetyCriticalCount':'13',
                    'unresolvedCriticalCount':'13','openActionCount':'15','reviewReady':'false'}
        actual = {item['name']:item['value'] for item in values}
        if any(actual.get(name) != value for name,value in expected.items()):
            raise AssertionError((label, actual))
        records[label] = dict(binarySha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                              version=version, command=command, exitCode=result.returncode,
                              values=values, diagnostics=report['diagnostics'])
    if records['stock']['values'] != records['fork']['values']:
        raise AssertionError('Failure-review output or verdict differs')
    rule_check = subprocess.run([str(args.stock.resolve()),
        str(Path(__file__).with_name('rules.sysml')), '-self-check-package', 'AuditRules', '-json'],
        capture_output=True, text=True, timeout=180)
    rule_report = json.loads(rule_check.stdout)
    findings = [row for row in rule_report['checks'] if row['subject'].startswith('AuditRules::')]
    if rule_check.returncode != 1 or len(findings) != 1 or findings[0]['status'] != 'fails':
        raise AssertionError('The external validation rule did not reject the undocumented declaration')
    if findings[0]['subject'] != 'AuditRules::documentationRequired for RuleProbe::MissingDocumentation':
        raise AssertionError(findings)
    (args.output/'self-check.json').write_text(rule_check.stdout)
    result = dict(stockCommit='df402e904b2d227aef4718b908adcf3630241706',
                  modelHashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in models},
                  librarySha256=hashlib.sha256((libraries/'FailureAnalysis.sysml').read_bytes()).hexdigest(),
                  outputParity=True, records=records)
    (args.output/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'outputParity':True,'outputs':expected},indent=2))


if __name__ == '__main__':
    main()
