"""Read declaration prefix facts from the stock native LSP's outline and tokens.

Usage::isReference is a semantic property: an ordinary occurrence also answers
true. The legacy failure-tree guard needs the authored ref prefix. Both the
outline and token classifications below come from OpenSysML, not another parser.
"""

from bisect import bisect_left
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import tempfile
import time
from threading import Thread


class SyntaxFactsError(ValueError):
    """Report missing or invalid authored-declaration facts from the native LSP."""

    pass


class _LSP:
    """Exchange framed JSON-RPC messages with one owned native language server."""

    def __init__(self, binary, errors):
        self.process = subprocess.Popen(
            [str(binary)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=errors,
            bufsize=0,
        )
        self.sequence = 0
        self.buffer = bytearray()
        self.incoming = Queue()
        self.reader = Thread(target=self._read_output, daemon=True)
        self.reader.start()

    def _read_output(self):
        # Windows select() accepts sockets, not the native server's stdout pipe.
        # One blocking reader keeps framing and deadlines identical on both OSes.
        try:
            while chunk := os.read(self.process.stdout.fileno(), 65536):
                self.incoming.put(chunk)
        except OSError as error:
            self.incoming.put(error)
        finally:
            self.incoming.put(b"")

    def send(self, method, params, ident=None):
        """Send a notification, or a request when an identifier is supplied."""
        message = dict(jsonrpc="2.0", method=method, params=params)
        if ident is not None:
            message["id"] = ident
        self._write(message)

    def _write(self, message):
        data = json.dumps(message).encode()
        frame = memoryview(
            ("Content-Length: " + str(len(data)) + "\r\n\r\n").encode() + data
        )
        while frame:
            written = self.process.stdin.write(frame)
            if not written:
                raise SyntaxFactsError("Native LSP closed its input")
            frame = frame[written:]

    def call(self, method, params):
        """Wait for this request's response while handling intervening server messages."""
        self.sequence += 1
        expected = self.sequence
        self.send(method, params, expected)
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:

            def receive():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise SyntaxFactsError("Native LSP timed out: " + method)
                try:
                    chunk = self.incoming.get(timeout=remaining)
                except Empty as error:
                    raise SyntaxFactsError("Native LSP timed out: " + method) from error
                if isinstance(chunk, OSError):
                    raise SyntaxFactsError("Native LSP output failed") from chunk
                if not chunk:
                    raise SyntaxFactsError("Native LSP closed its output")
                self.buffer.extend(chunk)

            while b"\r\n\r\n" not in self.buffer:
                if len(self.buffer) > 8192:
                    raise SyntaxFactsError("Oversized native LSP header")
                receive()
            end = self.buffer.index(b"\r\n\r\n")
            lengths = [
                line.split(b":", 1)[1]
                for line in self.buffer[:end].split(b"\r\n")
                if line.lower().startswith(b"content-length:")
            ]
            if len(lengths) != 1:
                raise SyntaxFactsError("Invalid native LSP header")
            length = int(lengths[0])
            if length < 0 or length > 32 * 1024 * 1024:
                raise SyntaxFactsError("Invalid native LSP frame")
            while len(self.buffer) < end + 4 + length:
                receive()
            data = bytes(self.buffer[end + 4 : end + 4 + length])
            del self.buffer[: end + 4 + length]
            message = json.loads(data)
            if "method" in message and "id" in message:
                result = (
                    [None] * len(message.get("params", {}).get("items", []))
                    if message["method"] == "workspace/configuration"
                    else None
                )
                self._write(dict(jsonrpc="2.0", id=message["id"], result=result))
            elif message.get("id") == expected:
                if "error" in message:
                    raise SyntaxFactsError(
                        "Native LSP rejected " + method + ": " + str(message["error"])
                    )
                return message.get("result")
        raise SyntaxFactsError("Native LSP timed out: " + method)

    def close(self):
        """Request orderly shutdown, then terminate a server that does not exit."""
        try:
            if self.process.poll() is None:
                self.call("shutdown", None)
                self.send("exit", None)
        except (SyntaxFactsError, OSError):
            # Preserve an earlier protocol error while still reaping the child.
            pass
        finally:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            self.reader.join(timeout=5)
            self.process.stdout.close()


def _position(value):
    return value["line"], value["character"]


def _inside(position, span):
    return _position(span["start"]) <= position < _position(span["end"])


def declared_references(documents, binary):
    """Return qualified declaration names and their native authored-ref flag.

    Unknown or ambiguous declaration origins are omitted and must be refused by
    the graph reader. Native token positions use UTF-16, as LSP specifies.
    """
    with (
        tempfile.TemporaryDirectory(prefix="failure-syntax-") as directory,
        tempfile.TemporaryFile() as errors,
    ):
        client = _LSP(binary, errors)
        try:
            info = client.call(
                "initialize",
                dict(
                    processId=None,
                    rootUri=Path(directory).as_uri(),
                    capabilities={
                        "textDocument": {
                            "documentSymbol": {
                                "hierarchicalDocumentSymbolSupport": True
                            },
                            "semanticTokens": {
                                "requests": {"full": True},
                                "tokenTypes": [],
                                "tokenModifiers": [],
                                "formats": ["relative"],
                            },
                        }
                    },
                ),
            )
            legend = info["capabilities"]["semanticTokensProvider"]["legend"]
            declaration_bit = 1 << legend["tokenModifiers"].index("declaration")
            client.send("initialized", {})
            output = {}
            for number, (name, content) in enumerate(documents):
                uri = (Path(directory) / f"input-{number}.sysml").as_uri()
                client.send(
                    "textDocument/didOpen",
                    {
                        "textDocument": dict(
                            uri=uri, languageId="sysml", version=1, text=content
                        )
                    },
                )
                symbols = client.call(
                    "textDocument/documentSymbol", {"textDocument": {"uri": uri}}
                )
                encoded = client.call(
                    "textDocument/semanticTokens/full", {"textDocument": {"uri": uri}}
                )["data"]
                if len(encoded) % 5:
                    raise SyntaxFactsError("Invalid native token stream")
                lines = content.splitlines()
                tokens = []
                line = column = 0
                for offset in range(0, len(encoded), 5):
                    delta, start, length, kind, modifiers = encoded[offset : offset + 5]
                    line += delta
                    column = start if delta else column + start
                    text = (
                        lines[line]
                        .encode("utf-16-le")[column * 2 : (column + length) * 2]
                        .decode("utf-16-le")
                    )
                    tokens.append(
                        ((line, column), text, legend["tokenTypes"][kind], modifiers)
                    )
                positions = [token[0] for token in tokens]

                def walk(nodes, owner=()):
                    for node in nodes:
                        name = node["name"]
                        qualified = "::".join((*owner, name))
                        children = node.get("children", [])
                        own = []
                        cursor = _position(node["range"]["start"])
                        for child in sorted(
                            children,
                            key=lambda value: _position(value["range"]["start"]),
                        ):
                            start = _position(child["range"]["start"])
                            own.extend(
                                tokens[
                                    bisect_left(positions, cursor) : bisect_left(
                                        positions, start
                                    )
                                ]
                            )
                            cursor = max(cursor, _position(child["range"]["end"]))
                        own.extend(
                            tokens[
                                bisect_left(positions, cursor) : bisect_left(
                                    positions, _position(node["range"]["end"])
                                )
                            ]
                        )
                        names = [
                            t for t in own if t[1] == name and t[3] & declaration_bit
                        ]
                        if (
                            all(segment.isidentifier() for segment in (*owner, name))
                            and len(names) == 1
                        ):
                            if qualified in output:
                                raise SyntaxFactsError(
                                    "Duplicate native declaration origin: " + qualified
                                )
                            output[qualified] = any(
                                t[1] == "ref"
                                and t[2] == "keyword"
                                and t[0] < names[0][0]
                                for t in own
                            )
                        walk(children, (*owner, name))

                walk(symbols)
                client.send("textDocument/didClose", {"textDocument": {"uri": uri}})
            return output
        finally:
            client.close()
