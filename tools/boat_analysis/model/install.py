"""Build the upstream CLI, Python service and MCP from one verified revision."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PIN = json.loads(Path(__file__).with_name("opensysml.json").read_text())
REVISION = PIN["commit"]
RELEASE = PIN["version"]
SOURCE_SHA256 = PIN["sourceSha256"]
COMMANDS = ("sysml", "sysml-grpc", "sysml-mcp")


def profile_pin(profile=None):
    """Return the default or failure-analysis pin; reject unknown profile names."""
    if profile is None:
        return PIN
    if profile != "failure-analysis":
        raise ValueError(f"Unknown OpenSysML profile: {profile}")
    return json.loads((ROOT / "tools/failure_analysis/opensysml.json").read_text())


def binary_path(command="sysml", profile=None):
    """Resolve a pinned executable's cache path without installing or running it."""
    pin = profile_pin(profile)
    if command not in pin.get("commands", COMMANDS):
        raise ValueError(f"Unknown OpenSysML command: {command}")
    return (
        ROOT
        / ".tools"
        / pin.get("cacheDirectory", RELEASE)
        / (command + (".exe" if platform.system() == "Windows" else ""))
    )


def main(source_checkout=None, profile=None):
    """Install pinned executables and Python client sources from a verified archive.

    source_checkout optionally supplies the exact Git tree; otherwise download and
    verify the upstream archive. Go is required, and mismatched provenance aborts."""
    pin = profile_pin(profile)
    revision = pin["commit"]
    if pin.get("localOnly") and source_checkout is None:
        raise SystemExit(
            "This unpublished review candidate requires --source with the existing compiler checkout"
        )
    go = shutil.which("go")
    if not go:
        raise SystemExit("Install Go 1.27.4 to build the pinned OpenSysML release.")
    destination = binary_path(profile=profile).parent
    destination.mkdir(parents=True, exist_ok=True)
    archive_path = destination / "source.zip"
    if source_checkout is not None:
        checkout = str(Path(source_checkout).resolve())
        tree = subprocess.check_output(
            ["git", "-C", checkout, "rev-parse", f"{revision}^{{tree}}"], text=True
        ).strip()
        if tree != pin["tree"]:
            raise SystemExit(
                "Local OpenSysML revision tree does not match the pinned tree"
            )
        archive_path = destination / "local-source.zip"
        subprocess.run(
            [
                "git",
                "-C",
                checkout,
                "archive",
                "--format=zip",
                f"--prefix=OpenSysML-{revision}/",
                "--output",
                str(archive_path),
                revision,
            ],
            check=True,
        )
    else:
        if not archive_path.exists():
            with urllib.request.urlopen(
                f"https://codeload.github.com/{pin['repository']}/zip/{revision}",
                timeout=120,
            ) as response:
                archive_path.write_bytes(response.read())
        if hashlib.sha256(archive_path.read_bytes()).hexdigest() != pin["sourceSha256"]:
            raise SystemExit("OpenSysML source archive checksum mismatch")
    with tempfile.TemporaryDirectory(prefix="bluedog-opensysml-") as directory:
        source = Path(directory)
        build(go, archive_path, source, profile)
        shutil.copytree(
            source / "client" / "python",
            destination / "source" / "client" / "python",
            dirs_exist_ok=True,
        )


def build(go, archive_path, source, profile=None):
    """Extract a checked archive root and build the profile's tools with pinned Go.

    Reject archive paths that escape source. Outputs go to the profile cache,
    with release and commit identifiers embedded in each executable."""
    pin = profile_pin(profile)
    revision = pin["commit"]
    release = pin.get("version", RELEASE)
    prefix = f"OpenSysML-{revision}/"
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue
            if not member.filename.startswith(prefix):
                raise ValueError("Unexpected upstream archive root")
            relative = Path(member.filename[len(prefix) :])
            target = (source / relative).resolve()
            if not target.is_relative_to(source.resolve()):
                raise ValueError("Unsafe upstream archive path")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(member))
    env = dict(os.environ, CGO_ENABLED="0", GOTOOLCHAIN="go" + pin["goVersion"])
    subprocess.run(
        [go, "generate", "./internal/workspace/libs"], cwd=source, env=env, check=True
    )
    for command in pin.get("commands", COMMANDS):
        print(f"Building upstream {command} at {revision}", flush=True)
        subprocess.run(
            [
                go,
                "build",
                "-buildvcs=false",
                "-trimpath",
                "-ldflags",
                f"-s -w -X main.Version={release} -X main.Commit={revision}",
                "-o",
                str(binary_path(command, profile)),
                f"./cmd/{command}",
            ],
            cwd=source,
            env=env,
            check=True,
        )
        print(
            f"Installed {command} at {revision}: {binary_path(command, profile)}",
            flush=True,
        )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", help="Local Git checkout containing the pinned revision"
    )
    parser.add_argument("--profile", choices=("failure-analysis",))
    args = parser.parse_args()
    main(args.source, args.profile)
