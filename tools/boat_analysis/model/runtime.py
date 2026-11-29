"""One model loader for analysis, validation and publishing."""

import json
import hashlib
import atexit
from fractions import Fraction
from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess
import tempfile
from collections import Counter
from weakref import WeakKeyDictionary

from tools.boat_analysis.model.install import RELEASE, REVISION, binary_path

ROOT = Path(__file__).resolve().parents[3]


def model_files():
    """Return all project SysML files in deterministic path order."""
    return tuple(sorted((ROOT / "models").rglob("*.sysml")))


MODELS = model_files()
_model_snapshots = WeakKeyDictionary()


def source_files(models=None):
    """Add project dependencies to Blue Dog inputs; standalone snapshots carry theirs."""
    files = model_files() if models is None else tuple(dict.fromkeys(models))
    if any(path in model_files() for path in files):
        from tools.failure_analysis.library import files as library_files

        files = tuple(dict.fromkeys((*files, *library_files())))
    return files


def native(*arguments, models=None, commands=None):
    """Run the pinned CLI over explicit sources and return its UTF-8 stdout.

    models defaults to the project input set with versioned dependencies. commands
    optionally supplies REPL input; a failed process raises RuntimeError. Local
    source paths are relative to the fixed working directory to keep whole-site
    model/view batches within Windows command-line length limits."""
    from .external_tools import tool_environment

    files = source_files(models)
    paths = [
        path.relative_to(ROOT) if path.is_relative_to(ROOT) else path for path in files
    ]
    result = subprocess.run(
        [str(binary_path()), *map(str, paths), *map(str, arguments)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=ROOT,
        input=commands,
        env={**os.environ, **tool_environment()},
    )
    if result.returncode:
        raise RuntimeError(
            f"OpenSysML exited {result.returncode}:\n{result.stdout}\n{result.stderr}"
        )
    return result.stdout


def validate(models=None):
    """Return native validation JSON, raising ValueError for error diagnostics."""
    report = json.loads(native("-validate", "-json", models=models))
    errors = [d for d in report.get("diagnostics") or [] if d["severity"] == "error"]
    if errors:
        raise ValueError("Model validation failed: " + json.dumps(errors))
    return report


def native_value(text):
    """Decode the runtime's exact rational values at the numerical boundary."""
    text = re.sub(r"(-?\d+)/(\d+)", lambda m: str(int(m[1]) / int(m[2])), text)
    return json.loads(text)


@lru_cache(maxsize=1)
def connection():
    """Let the upstream client own its private service and typed wire protocol."""
    import opensysml
    from .external_tools import tool_environment

    executable = binary_path("sysml-grpc")
    identity = subprocess.check_output([str(executable), "-version"], text=True)
    if (
        f"commit: {REVISION}" not in identity.splitlines()
        or f"sysml-grpc version {RELEASE}" not in identity.splitlines()
        or opensysml.__version__ != RELEASE.removeprefix("v")
    ):
        raise RuntimeError(
            f"OpenSysML client/service differs from pin {RELEASE} {REVISION}: "
            f"client {opensysml.__version__}; {identity}"
        )
    environment = {**tool_environment(), "OPENSYSML_BINARY": str(executable)}
    previous = {key: os.environ.get(key) for key in environment}
    os.environ.update(environment)
    try:
        client = opensysml.connect(
            version=RELEASE,
            require_capabilities=(
                "parse_sources",
                "case_evaluations",
                "document_query",
            ),
        )
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    atexit.register(client.close)
    return client


def source_snapshots(sources):
    """Include versioned dependencies in a Blue Dog source snapshot."""
    sources = tuple(sources)
    project_names = {str(path) for path in model_files()}
    if any(str(name) in project_names for name, _ in sources):
        from tools.failure_analysis.library import files as library_files

        names = {str(name) for name, _ in sources}
        sources += tuple(
            (str(path), path.read_text(encoding="utf-8"))
            for path in library_files()
            if str(path) not in names
        )
    return sources


def parse_model(sources, **kwargs):
    """Parse a source snapshot with explicit, versioned project dependencies."""
    snapshot = source_snapshots(sources)
    model = connection().parse_sources(snapshot, **kwargs)
    _model_snapshots[model] = snapshot
    return model


@lru_cache(maxsize=4)
def _loaded_model(snapshot):
    model = connection().parse_sources(snapshot, strict=True)
    _model_snapshots[model] = snapshot
    return model


def model_snapshot(model):
    """Return the immutable native parse inputs captured for this model handle."""
    try:
        return _model_snapshots[model]
    except KeyError as error:
        raise ValueError(
            "No source snapshot was recorded for this native model"
        ) from error


def load_model(models=None):
    """Return a strict model cached by complete source snapshots.

    Reading content on each call detects same-size edits and timestamp collisions;
    only unchanged snapshots reuse an existing parsed model."""
    files = source_files(models)
    # Inline source content makes both client and service caches independent of
    # filesystem timestamp granularity and same-size edits.
    snapshot = tuple((str(path), path.read_text(encoding="utf-8")) for path in files)
    return _loaded_model(snapshot)


def numerical_value(value):
    """Convert exact rationals only where boat numerics/JSON require floats."""
    if isinstance(value, Fraction):
        return float(value)
    if isinstance(value, (tuple, list)):
        return [numerical_value(item) for item in value]
    if isinstance(value, dict):
        return {key: numerical_value(item) for key, item in value.items()}
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise TypeError(f"Unsupported numerical boundary value: {type(value).__name__}")


@lru_cache(maxsize=256)
def analysis_input_types(model, name):
    """Read ordinary inputs; the native RPC binds the analysis subject separately."""
    definition = model.find(name)
    subject = definition.property("subjectParameter")
    if not subject.supported:
        raise ValueError("Native analysis subject parameter is unavailable")
    subjects = {element.qualified_name for element in subject.elements}
    return {
        member.name: member.type_facts
        for member in definition.children()
        if member.metadata.get("direction") == "in" and member.id not in subjects
    }


@lru_cache(maxsize=256)
def _parameter_shapes(model, name):
    return tuple(
        (member.name, "multiplicity" not in member.metadata)
        for member in model[name].members(inherited=True)
        if member.metadata.get("direction") in ("in", "out", "inout")
    )


def scalar_outputs(model, name, values):
    """Preserve this application's scalar interface; explicit native ranges stay sequences."""
    outputs = dict(values)
    for field, implicit in _parameter_shapes(model, name):
        if field not in values:
            continue
        value = values[field]
        if implicit and isinstance(value, (list, tuple)):
            if len(value) != 1:
                raise ValueError(
                    f"{name} requires one value for {field}; native returned {len(value)}"
                )
            value = value[0]
        outputs[field] = value
    return outputs


def scalar_calculation(model, name, **arguments):
    """Evaluate a native calculation and require exactly one result value."""
    value = model.calc(name, **arguments).value
    if isinstance(value, (list, tuple)):
        if len(value) != 1:
            raise ValueError(
                f"{name} requires one result; native returned {len(value)}"
            )
        return value[0]
    return value


def action_outputs(model, name, **arguments):
    """Execute a native action and normalize implicit scalar outputs."""
    return scalar_outputs(model, name, model.execute_action(name, **arguments))


def analysis_outputs(model, name, **arguments):
    """Run a native analysis and normalize outputs without interpreting its verdict."""
    return scalar_outputs(model, name, model.run_analysis(name, **arguments).outputs)


def analysis_values(name, models=None):
    """Return numerical analysis outputs only when native objectives hold.

    Convert exact rationals at the Python numerical boundary. A failed analysis
    verdict raises ValueError instead of supplying defaults to downstream solvers."""
    model = load_model(models)
    result = model.run_analysis(name)
    if not result:
        raise ValueError(
            f"Model analysis did not satisfy its objectives: {name}: {result}"
        )
    return numerical_value(scalar_outputs(model, name, result.outputs))


def record_analyses(names, output, models=None):
    """Record selected cases into a standalone native AnalysisRecords snapshot.

    Preserve source documents and failed objective verdicts. Refuse skipped or
    incomplete record batches before replacing output. The companion fingerprints
    the captured inputs and the service used; recording does not accept evidence.
    """
    names = tuple(names)
    output = Path(output).resolve()
    files = source_files(models)
    if output in {Path(path).resolve() for path in files}:
        raise ValueError("Analysis records must not overwrite an input model")
    if not names:
        raise ValueError("Select at least one analysis case")
    output.parent.mkdir(parents=True, exist_ok=True)
    if any(
        not re.fullmatch(r"[A-Za-z_]\w*(?:::[A-Za-z_]\w*)+", name) for name in names
    ):
        raise ValueError("Use qualified analysis case names")
    from opensysml.errors import OpenSysMLError

    # Recording returns changed/new documents, not necessarily a complete model.
    # Retain every original source and overlay native edits by document identity.
    input_snapshot = tuple(
        (str(path), path.read_text(encoding="utf-8")) for path in files
    )
    snapshot = dict(input_snapshot)
    model = connection().parse_sources(input_snapshot, strict=True)
    source_model_hash = model.hash
    records = []
    for name in names:
        try:
            recording = model.record_run(name, into="BlueDogRecordedEvidence")
        except OpenSysMLError as error:
            raise RuntimeError(
                f"Native service did not record {name}: {error}"
            ) from error
        if recording.skipped or not recording.records or not recording.documents:
            raise RuntimeError(
                f"Native service did not record {name}: {recording.reasons}"
            )
        records.extend(recording.records)
        snapshot.update(
            (document.name, document.content) for document in recording.documents
        )
        model = connection().parse_sources(tuple(snapshot.items()), strict=True)
    if len(records) != len(set(records)):
        raise RuntimeError("Native service reused an analysis record identity")
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        staged = Path(directory) / "evidence.sysml"
        staged.write_text("\n".join(snapshot.values()) + "\n", encoding="utf-8")
        reloaded = load_model((staged,))
        recorded = Counter(reloaded.instantiate(record).caseName for record in records)
        if recorded != Counter(names):
            raise RuntimeError(
                f"Native service did not record the requested cases: {dict(recorded)}"
            )
        staged.replace(output)
    # The native AnalysisRecords snapshot remains authoritative for case results.
    # This companion identifies the actual source content and executable, including
    # an uncommitted tree; it is provenance, not another acceptance/result model.
    fingerprint = lambda path: hashlib.sha256(
        Path(path).read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    provenance = dict(
        runtimeRevision=REVISION,
        modelHash=source_model_hash,
        recordedModelSha256=hashlib.sha256(output.read_bytes()).hexdigest(),
        cases=list(names),
        sourceHashes={
            str(
                Path(p).relative_to(ROOT) if Path(p).is_relative_to(ROOT) else Path(p)
            ): hashlib.sha256(text.encode("utf-8")).hexdigest()
            for p, text in input_snapshot
        },
        driverHashes={
            str(p.relative_to(ROOT)): fingerprint(p)
            for p in (
                Path(__file__),
                ROOT / "tools/boat_analysis/model/install.py",
                ROOT / "pyproject.toml",
                ROOT / "uv.lock",
            )
        },
        executableCommand="sysml-grpc",
        executableSha256=hashlib.sha256(
            binary_path("sysml-grpc").read_bytes()
        ).hexdigest(),
        interpretation="Native execution record; applicability, validation and acceptance require separate evidence.",
    )
    companion = output.with_suffix(output.suffix + ".provenance.json")
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=output.parent, delete=False
    ) as stream:
        json.dump(provenance, stream, indent=2)
        stream.write("\n")
        temporary = Path(stream.name)
    temporary.replace(companion)
    return output
