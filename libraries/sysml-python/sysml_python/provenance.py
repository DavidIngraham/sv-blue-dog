"""Portable identities for prepared models and the runtime that executes them."""
import hashlib
from pathlib import Path
from importlib.util import find_spec


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def runtime_files():
    root = Path(__file__).parent
    sources = {path.relative_to(root).as_posix(): path
               for path in sorted(root.rglob('*.py'))}
    extension = find_spec('opensysml_extensions')
    if extension is not None:
        extension_root = Path(extension.origin).parent
        sources.update({'opensysml_extensions/' + path.relative_to(extension_root).as_posix(): path
                        for path in sorted(extension_root.rglob('*.py'))})
    return sources


def runtime_sources():
    return {name: digest(path) for name, path in runtime_files().items()}


def project_root(manifest, contract):
    if contract.get('schemaVersion') != 2:
        raise ValueError('Unsupported prepared manifest; prepare the project again')
    return (manifest.parent / contract['projectRoot']).resolve()
