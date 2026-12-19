# OpenSysML Python extensions

A generic companion to the **unmodified OpenSysML 0.13.0 Python client**. It lives
in Blue Dog for now, but imports no boat models, numerical runtime or project
configuration. It installs as `opensysml_extensions`, leaving `opensysml` intact.

The extension generates frozen standalone dataclasses from native resolved
scalar facts. OpenSysML owns parsing, type/multiplicity resolution and evaluated
instance values. Its public generator collects definitions; native symbol order
preserves declaration order. This package emits detached values, with explicit
type, cardinality and inheritance checks. It supports Real, Integer, Natural,
Boolean, String, Rational and Complex values, optional fields and collections.
Nested records, quantity values, ambiguous inheritance and unresolved types are
rejected. Defaults are obtained from evaluated model instances, never reimplemented.
The generated classes require only the Python standard library.

```python
from opensysml import Connection
from opensysml_extensions import generate_source

with Connection() as connection:
    model = connection.parse_sources(["model.sysml"], strict=True)
    source = generate_source(model, open("model.sysml").read(), selected=["Example::Design"])
```

Or use `python -m opensysml_extensions model.sysml --definition Example::Design
-o records.py`. Add `--check` to fail if the output needs regeneration. Select a
stock service with `OPENSYSML_BINARY` using the upstream client's normal setup.
This package has no compiler patches, monkey patches, model parser or boat-specific
assumptions. Its upstream dependency is pinned to 0.13.0 until another version is
tested. It is not published; install the local package or its built wheel.

Run the package tests with the stock service explicitly selected. The tests cover
standalone values, field order, inheritance, validation, native defaults and CLI
freshness. `NOTICE` identifies the original implementation; `LICENSE` preserves
its Apache-2.0 terms.
