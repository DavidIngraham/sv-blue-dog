"""Run-scoped, verified publication output shared by isolated pytest processes."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from filelock import FileLock

ROOT = Path(__file__).resolve().parents[1]


def hashes(paths, root):
    """Return SHA-256 digests keyed by paths relative to root, ignoring non-files."""
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(paths)
        if path.is_file()
    }


def source_identity(root=ROOT):
    """Fingerprint publication inputs, prepared exports, binaries, and build environment.

    This identity guards reuse within one test run; it is not an acceptance cache
    and does not certify that an earlier run applies to the current checkout."""
    names = (
        subprocess.check_output(
            ["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root
        )
        .decode()
        .split("\0")
    )
    prefixes = ("docs/", "models/", "libraries/", "tools/", "packages/", "evidence/")
    paths = {
        root / name
        for name in names
        if name and (name.startswith(prefixes) or name in ("pyproject.toml", "uv.lock"))
    }
    paths.update((root / "build/analysis").glob("*.json"))
    paths.update((root / ".tools").glob("*.json"))
    generated = root / "tools/boat_analysis/generated"
    manifest = generated / "manifest.json"
    paths.update((manifest, generated / "__init__.py"))
    if manifest.exists():
        for export in json.loads(manifest.read_text())["exports"].values():
            for entry in (export, export.get("checks")):
                if entry:
                    paths.add(generated / entry["source"])
    pin = json.loads((root / "tools/boat_analysis/model/opensysml.json").read_text())
    suffix = ".exe" if os.name == "nt" else ""
    paths.update(
        root / ".tools" / pin["cacheDirectory"] / (command + suffix)
        for command in pin["commands"]
    )
    data = dict(
        files=hashes(paths, root),
        python=sys.version,
        environment={
            key: os.environ.get(key, "")
            for key in ("CC", "CFLAGS", "CPPFLAGS", "LDFLAGS", "PATH")
        },
    )
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def build_site(output, root=ROOT):
    """Build publication output in a child process and retain its combined build log."""
    command = [
        sys.executable,
        "-c",
        "from pathlib import Path; import sys; from tools.publishing.build import build; build(Path(sys.argv[1]), Path(sys.argv[2]),include_archive=True)",
        str(root / "docs"),
        str(output),
    ]
    with (output.parent / "site-build.log").open("w") as log:
        subprocess.run(
            command, cwd=root, stdout=log, stderr=subprocess.STDOUT, check=True
        )


def shared_site(run_directory, *, identity=source_identity, builder=build_site):
    """Build once in this run; refuse changed inputs, damaged outputs or retries.

    Nothing is reused across runs. Mutation tests keep their own source/model
    fixtures. Readers get a complete output only after its inputs are stable.
    """
    run = Path(run_directory)
    run.mkdir(parents=True, exist_ok=True)
    receipt = run / "site.json"
    output = run / "site"
    with FileLock(str(run / "site.lock")):
        current = identity()
        if receipt.exists():
            record = json.loads(receipt.read_text())
            if record["inputs"] != current:
                raise ValueError(
                    "Publication inputs changed during this test run; start a new run"
                )
            if record["status"] != "complete":
                raise ValueError(
                    "Publication build failed earlier in this run; see site-build.log"
                )
            if hashes(output.rglob("*"), output) != record["outputs"]:
                raise ValueError("Shared publication output was modified")
            return output
        started = time.monotonic()
        record = dict(status="building", inputs=current, builds=1)
        receipt.write_text(json.dumps(record, indent=2) + "\n")
        try:
            builder(output)
            if identity() != current:
                raise ValueError("Publication inputs changed while building")
            record.update(status="complete", outputs=hashes(output.rglob("*"), output))
        except BaseException:
            record["status"] = "failed"
            raise
        finally:
            record["seconds"] = round(time.monotonic() - started, 3)
            receipt.write_text(json.dumps(record, indent=2) + "\n")
        return output
