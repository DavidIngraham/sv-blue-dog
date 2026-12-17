"""Measure mass discovery and steady-state scalar/batch calls on a prepared tree.

Run before and after the reader change, with no competing tests or builds:
  PYTHONPATH=. .venv/bin/python reviews/mass-native-discovery/measure.py --output build/mass-discovery-after.json
The JSON retains all export schemas/source hashes for an exact comparison.
"""
import argparse
import json
import time
import statistics
from pathlib import Path
import numpy as np
from sysml_python import execution_session
from sysml_python.project import Project
from tools.boat_analysis.model.install import binary_path
from tools.boat_analysis.generated import mass
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', required=True, type=Path)
args = parser.parse_args()
root=Path.cwd()
reference=json.loads((root/'build/analysis/coupled-mass-reference.json').read_text())
contract=json.loads((root/'.tools/coupled-contract.json').read_text())
inputs=dict(design=reference['design'], parameters=reference['parameters'], materials=contract['materialValues'],geometry=np.r_[np.concatenate(list(reference['geometry'].values())),reference['ballastCentroid']])
with execution_session():
 value=mass(**inputs).as_array()
 scalar=[];batch=[]
 for repeat in range(7):
  start=time.perf_counter()
  for i in range(200):mass(**inputs)
  scalar.append((time.perf_counter()-start)/200)
  start=time.perf_counter();rows=mass.batch(shared={k:v for k,v in inputs.items() if k!='geometry'},cases={'geometry':np.tile(inputs['geometry'],(1024,1))}).values
  batch.append((time.perf_counter()-start)/1024)
 np.testing.assert_array_equal(rows,np.tile(value,(1024,1)))
p=Project('pyproject.toml',executable=binary_path())
start=time.perf_counter();schema=p.backend.describe(p.config['exports']['mass']['definition']);discovery=time.perf_counter()-start
service = p.backend._connection.server_info().version if getattr(p.backend, '_connection', None) is not None else None
if hasattr(p.backend,'close'):p.backend.close()
manifest=json.loads((root/'tools/boat_analysis/generated/manifest.json').read_text())
result=dict(schema=schema,nativeServiceVersion=service,discoverySeconds=discovery,scalarSecondsPerCall=scalar,batchSecondsPerRow=batch,scalarMedian=statistics.median(scalar),batchMedian=statistics.median(batch),values=value.tolist(),exports=manifest['exports'],pythonHash=manifest['pythonHash'])
args.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('schema','exports','values')},indent=2))
