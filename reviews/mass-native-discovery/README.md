# Native discovery of the mass calculation

The numerical adapter now reads its schema through OpenSysML's native Python
member and metamodel-property APIs. The mass calculation is the measured case;
all existing exports use the same reader. No equations, model files, configured
bindings, generated numerical interfaces, C ABI or scalar/batch execution code
are changed.

This removes the preparation-time whole-model JSON index and library-reference
sidecar, manual traversal of multiplicity literals, and parsing of textual
analysis output. It does not remove the numerical boundary's checks for supported
shapes, named results, overrideable defaults and record field order. Native
service lifecycle and refusal of incomplete property results replace some of
the removed code, so this is a reduction in custom semantic reconstruction,
not a substantial reduction in total Python line count.

One native model is shared by schema discovery, record generation and default
analysis evaluation during preparation, then closed. Only the existing compiler
workaround for exported parameter defaults still exports an API-JSON projection.
The mass calculation does not need that workaround. Standalone dataclass
emission remains a fork feature; schema discovery itself works on stock 0.13.0.

## Comparison

The before measurement used commit `d54b6dfc30544ca29fc4d2b083243769f44559b7`
and the unchanged compiler pin `ab22834a649c7341e9461ceecffc28b0efd01b21`.
`measure.py` records a cold schema read, seven repetitions of 200 scalar calls,
and seven 1,024-row batches within an execution session. It saves the numerical
outputs and every export schema/C-source hash. These are local observations,
not portable speed guarantees or engineering validation.

From the repository root, run preparation first, then measure without competing
tests or builds:

```sh
uv run python -m tools.boat_analysis.cli prepare
PYTHONPATH=. uv run python reviews/mass-native-discovery/measure.py --output build/mass-discovery-after.json
```

Compare the saved before/after JSON; generated Python and every export
schema and C-source hash must match exactly. The prepared manifest's runtime
source hashes intentionally change with this reader implementation.

The [acceptance record](acceptance.json) retains source hashes, exact comparison
results, all timing samples and test totals.

| Local measurement | Before | After |
| --- | ---: | ---: |
| Cold mass schema discovery | 91.15 s | 4.27 s |
| Median scalar mass call | 120.8 microseconds | 122.2 microseconds |
| Median batch mass row | 1.768 microseconds | 1.654 microseconds |

The schema read is much faster in this local observation. The numerical path
is unchanged; the small scalar/batch timing differences are not a solver
performance claim. All 21 export schemas, defaults and C/check-source hashes
match exactly, as does the generated Python hash. All 21 mass outputs and the
1,024-row batch agree exactly with the scalar baseline.

Validation passed: all 1,200 Blue Dog tests in 83 modules, the 40-case package
run, all eight final discovery tests on both stock 0.13.0 and the pinned runtime,
and all four independent thermal-example tests. The final discovery tests add
one typed-default regression after the package run, covering all 41 current
package cases. There were no failures or skips.

The real Blue Dog mass schema, Design/Parameters/MassProperties record field
order and defaults also match the baseline using the stock 0.13.0 service, with
CLI calls disabled. This confirms native discovery support; it does not imply
that standalone dataclass generation has become available in stock.

## Remaining interface work

Mass still takes documented Real vectors, with explicit configuration linking
them to design/parameter records. Native reflection does not invent those domain
relationships. Replacing those bindings requires an explicitly typed model
boundary and a separate check of compiled record support. That modeling change
is outside this preparation-reader change.
