"""Compare the isolated portable query with the existing fork's review rows."""
import argparse
import json
import os
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description=__doc__)
for name in ('client-source', 'stock-service', 'fork-service', 'extensions', 'output'):
    parser.add_argument('--' + name, type=Path, required=True)
args = parser.parse_args()
sys.path.insert(0, str(args.client_source.resolve()))
import opensysml

here = Path(__file__).resolve().parent
root = here.parents[1]
args.output.mkdir(parents=True, exist_ok=False)
base = [(str(p.relative_to(root)), p.read_text()) for p in sorted(root.glob('models/**/*.sysml'))]
assert len(base) == 8
records = {}
for label, binary in (('stock', args.stock_service), ('fork', args.fork_service)):
    os.environ['OPENSYSML_BINARY'] = str(binary.resolve())
    sources = list(base)
    if label == 'stock':
        sources += [('FailureAnalysis.sysml', (args.extensions/'libraries/FailureAnalysis.sysml').read_text()),
                    ('review_rows.sysml', (here/'review_rows.sysml').read_text()),
                    ('review_report.sysml', (here/'review_report.sysml').read_text())]
    else:
        sources += [('reference.sysml', (root/'tools/publishing/reference.sysml').read_text())]
    with opensysml.connect(require_capabilities=('document_query',)) as client:
        model = client.parse_sources(sources, strict=True)
        rows = model.run_document_query('BlueDogAvoidanceDocuments::functionalRows')
        records[label] = [{'id': row.element.id, 'cells': row.cells} for row in rows]
assert len(records['stock']) == 17 and records['stock'] == records['fork']
os.environ['OPENSYSML_BINARY'] = str(args.stock_service.resolve())
with opensysml.connect() as client:
    sources = [(name, (here/name).read_text()) for name in ('review_rows.sysml', 'review_subtypes.sysml')]
    sources.append(('FailureAnalysis.sysml', (args.extensions/'libraries/FailureAnalysis.sysml').read_text()))
    model = client.parse_sources(sources, strict=True)
    rows = model.run_document_query('Observatory::Rows')
    subtype_rows = [{'id': row.element.id, 'cells': row.cells} for row in rows]
    assert len(rows) == 2
    assert [row.cells[0][0] for row in rows] == ['P-01', 'P-02']
    assert all(tuple(row.cells[2]) == ('Common power loss',) and
               tuple(row.cells[3]) == ('Both buses unavailable',) for row in rows)
result = {'existingRows': records, 'subtypeRows': subtype_rows,
          'rowAndCellParity': True, 'loadedFaultTreeView': False}
(args.output/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({'rowAndCellParity': True, 'rows': 17, 'subtypeRows': 2}))
