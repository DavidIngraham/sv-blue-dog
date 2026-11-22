# Native validation comparison

Run the same eight model files, in sorted order, through independently supplied
native compilers. The harness refuses a changed file set or source digest relative
to `reviews/standalone-gorge-challenge/validation-summary.json`.

```sh
python3 reviews/opensysml-ab/run.py \
  --binary pinned=.tools/develop-23ca2e2f0/sysml \
  --binary upstream=/path/to/v0.12.1/sysml \
  --runs 3 --timeout 180 --output build/opensysml-ab
```

The output directory must be new. Each invocation retains stdout, stderr, exit
code, timeout state, elapsed time, child maximum RSS and native JSON. The summary
records binary and source digests, version strings, command arguments and relevant
Go runtime settings. Runs alternate binaries; times include compiler startup and
validation, with no claim about cold filesystem caches. Linux RSS is KiB and is
measured in a fresh helper process for each compiler invocation. Diagnostic parity
compares complete diagnostic objects and exits without discarding fields. A
timeout or invalid JSON cannot establish parity. A single supplied binary can
establish a repeatable baseline but does not establish an upstream speedup.

Validation parity alone does not establish Python client/dataclass generation,
MCP, failure-analysis, native view or numerical compatibility. Keep the existing
pin until those independent gates pass. This harness does not run an optimizer
or change study inputs.
