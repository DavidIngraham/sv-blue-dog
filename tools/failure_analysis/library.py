"""Load the independently versioned FailureAnalysis project without compiler hooks."""

import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / "libraries/failure-analysis"


def files():
    """Verify the pinned library manifest and return its three ordered SysML units.

    Every manifest entry, including the license, must match its exact-byte SHA-256
    digest. Unsupported versions, unsafe paths, or changed files raise ValueError."""
    project = json.loads((LIBRARY / ".project.json").read_text())
    manifest = json.loads((LIBRARY / ".meta.json").read_text())
    if project["version"] != "0.1.0":
        raise ValueError("Unsupported FailureAnalysis library version")
    paths = []
    for name, checksum in manifest["checksum"].items():
        if checksum.get("algorithm") != "SHA256":
            raise ValueError("Unsupported FailureAnalysis checksum algorithm")
        path = LIBRARY / name
        if not path.resolve().is_relative_to(LIBRARY.resolve()) or not path.is_file():
            raise ValueError("Invalid FailureAnalysis library unit: " + name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != checksum["value"]:
            raise ValueError("FailureAnalysis library checksum mismatch: " + name)
        if path.suffix in (".sysml", ".kerml"):
            paths.append(path)
    if len(paths) != 3:
        raise ValueError("Expected the model, independent query and view vocabulary")
    return tuple(sorted(paths))


def archive(output):
    """Write a deterministic KerML project archive from the verified files."""
    files()
    metadata = json.loads((LIBRARY / ".meta.json").read_text())
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as bundle:
        for name in sorted((".project.json", ".meta.json", *metadata["checksum"])):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, (LIBRARY / name).read_bytes())
    return Path(output)


def project_roots(model):
    """Native roots owned by the project, excluding verified dependency documents."""
    dependencies = {path.resolve() for path in files()}
    return tuple(
        root
        for name, root in zip(model.documents, model.roots)
        if Path(name).resolve() not in dependencies
    )
