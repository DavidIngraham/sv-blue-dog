"""Python host for the shared fault-tree presentation module.

Only public native SDK facts cross the bridge. The same graph validator and
Mermaid renderer run in Node for publishing and in the browser for SysPresent.
"""

from dataclasses import dataclass
import json
from pathlib import Path
from queue import Empty, Queue
import shutil
import subprocess
import tempfile
import time
from threading import Thread
from types import SimpleNamespace

from opensysml.element_properties import ElementIdentity
from opensysml.symbol import Symbol


class FaultTreeError(ValueError):
    """Report unavailable native facts, invalid trees, or companion protocol failures."""

    pass


@dataclass
class Drawing:
    """Hold the companion's graph data and its already-rendered Mermaid source."""

    data: dict
    _mermaid: str

    @property
    def nodes(self):
        """Return graph nodes as attribute-accessible records."""
        return tuple(SimpleNamespace(**value) for value in self.data["nodes"])

    @property
    def edges(self):
        """Return graph edges with Python-friendly from_id and to_id aliases."""
        return tuple(
            SimpleNamespace(**value, from_id=value["from"], to_id=value["to"])
            for value in self.data["edges"]
        )

    @property
    def notices(self):
        """Return companion notices without treating them as accepted safeguards."""
        return tuple(self.data["notices"])

    def to_dict(self):
        """Return the underlying drawing dictionary, without copying it."""
        return self.data

    def mermaid(self):
        """Return the Mermaid source produced by the companion renderer."""
        return self._mermaid


def _identity(value):
    if isinstance(value, ElementIdentity):
        return dict(
            id=value.id, qualifiedName=value.qualified_name, metaclass=value.metaclass
        )
    return value


def _provide(model, method, params):
    client = model.connection
    if method == "properties":
        key = "name" if params["byName"] else "id"
        response = client.get_element_properties(
            model.hash, **{key: params["identity"]}, properties=params["properties"]
        )
        return dict(
            element=_identity(response.element),
            excludedDocuments=[
                dict(document=d.document, error=d.error)
                for d in response.excluded_documents
            ],
            properties={
                value.name: dict(
                    supported=value.supported,
                    values=[_identity(item) for item in value.values],
                )
                for value in response
            },
        )
    if method == "symbol":
        native = client.get_symbol(model.hash, id=params["identity"])
        if native is None:
            raise FaultTreeError("Native symbol is unavailable: " + params["identity"])
        symbol = Symbol(native, client, model.hash)
        return dict(
            id=symbol.id,
            types=[value.id for value in symbol.type_facts.types]
            if symbol.type_facts
            else [],
            specializations=[
                value.target_id for value in symbol.specializations if value.target_id
            ],
            members=[
                dict(id=value.id, inherited=value.inherited)
                for value in symbol.members(inherited=True)
            ],
        )
    raise FaultTreeError("Unknown native fact request: " + str(method))


def render(model, view_name, reference_flags, direction="BT"):
    """Render a view through the Node companion using facts from the supplied model.

    reference_flags supplies authored-reference facts from the native LSP; semantic
    reference properties alone are insufficient. Service/protocol failures raise
    FaultTreeError, and the child renderer is stopped before returning."""
    node = shutil.which("node")
    if not node:
        raise FaultTreeError(
            "Node.js 22 or later is required for the shared fault-tree renderer"
        )
    module = Path(__file__).with_name("runner.mjs")
    with tempfile.TemporaryFile(mode="w+t") as errors:
        process = subprocess.Popen(
            [node, str(module)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=errors,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        incoming = Queue()

        def read_lines():
            try:
                for line in process.stdout:
                    incoming.put(line)
            finally:
                incoming.put(None)

        reader = Thread(target=read_lines, daemon=True)
        reader.start()

        def send(value):
            process.stdin.write(json.dumps(value) + "\n")
            process.stdin.flush()

        try:
            send(
                dict(
                    view=view_name, referenceFlags=reference_flags, direction=direction
                )
            )
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                try:
                    line = incoming.get(timeout=1)
                except Empty:
                    if process.poll() is not None:
                        break
                    continue
                if not line:
                    break
                message = json.loads(line)
                if "error" in message:
                    raise FaultTreeError(message["error"]["message"])
                if "result" in message:
                    result = message["result"]
                    process.stdin.close()
                    process.wait(timeout=10)
                    if process.returncode:
                        raise FaultTreeError(
                            "Fault-tree renderer exited unsuccessfully"
                        )
                    return Drawing(result["drawing"], result["mermaid"])
                if set(message) != {"id", "method", "params"}:
                    raise FaultTreeError("Invalid native-fact protocol request")
                try:
                    result = _provide(model, message["method"], message["params"])
                    send(dict(id=message["id"], result=result))
                except Exception as error:
                    send(dict(id=message["id"], error=str(error)))
            errors.seek(0)
            raise FaultTreeError(
                "Fault-tree renderer closed or timed out: " + errors.read()[-2000:]
            )
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            if not process.stdin.closed:
                process.stdin.close()
            reader.join(timeout=5)
            process.stdout.close()
