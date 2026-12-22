"""A Wyoming server, asked over a plain socket. Standard library only.

The same file is in ovos-stt-plugin-wyoming.

Wyoming (https://github.com/OHF-Voice/wyoming) is how Home Assistant's speech
apps are talked to: one line of JSON for each event, then its data and its
payload, if the line gives their lengths.
"""
import json
import socket


class WyomingError(OSError):
    """The server isn't there, or answered with something else than it was asked for."""


class Wyoming:
    """One connection: `with Wyoming(host, port) as w: w.send(…); w.wait("transcript")`."""

    def __init__(self, host: str, port: int, timeout: float = 30, connect_timeout: float = 5):
        self.address, self.timeout, self.connect_timeout = (host, int(port)), timeout, connect_timeout

    def __enter__(self):
        try:
            self.sock = socket.create_connection(self.address, self.connect_timeout)
        except OSError as e:
            raise WyomingError(f"no Wyoming server at {self.address[0]}:{self.address[1]}: {e}") from e
        self.sock.settimeout(self.timeout)
        self.file = self.sock.makefile("rb")
        return self

    def __exit__(self, *_):
        self.file.close()
        self.sock.close()

    def send(self, kind: str, data: dict | None = None, payload: bytes = b"") -> None:
        body = json.dumps(data, ensure_ascii=False).encode() if data else b""
        head = {"type": kind}
        if body:
            head["data_length"] = len(body)
        if payload:
            head["payload_length"] = len(payload)
        try:
            self.sock.sendall(json.dumps(head).encode() + b"\n" + body + payload)
        except OSError as e:
            raise WyomingError(f"the Wyoming server hung up: {e}") from e

    def _read(self, n: int) -> bytes:
        got = self.file.read(n)
        if len(got) != n:
            raise WyomingError("the Wyoming server hung up")
        return got

    def receive(self) -> tuple[str, dict, bytes]:
        try:
            line = self.file.readline()
            if not line:
                raise WyomingError("the Wyoming server hung up")
            head = json.loads(line)
            data = dict(head.get("data") or {})
            if head.get("data_length"):
                data.update(json.loads(self._read(head["data_length"])))
            payload = self._read(head["payload_length"]) if head.get("payload_length") else b""
            return head["type"], data, payload
        except (ValueError, KeyError, TypeError) as e:
            raise WyomingError(f"not a Wyoming server: {e}") from e
        except TimeoutError as e:
            raise WyomingError(f"no answer in {self.timeout:g} s") from e
        except WyomingError:
            raise
        except OSError as e:  # reset, as by one that is still starting
            raise WyomingError(f"the Wyoming server hung up: {e}") from e

    def events(self, last: str):
        """The events that come, up to and with the one called `last`."""
        while True:
            kind, data, payload = self.receive()
            if kind == "error":
                raise WyomingError(data.get("text") or "the Wyoming server said there was an error")
            yield kind, data, payload
            if kind == last:
                return

    def wait(self, kind: str) -> dict:
        """The data of the next event of this kind."""
        for _, data, _ in self.events(kind):
            pass
        return data


def describe(host: str, port: int, timeout: float = 5) -> dict:
    """What a server has: {"asr": [{"name", "models": […]}], "tts": [{"name", "voices": […]}], …}"""
    with Wyoming(host, port, timeout, min(timeout, 5)) as w:
        w.send("describe")
        return w.wait("info")


def models(info: dict) -> list[dict]:
    """The speech recognition models that are there: [{"name", "languages", …}]"""
    return [m for a in info.get("asr") or [] for m in a.get("models") or [] if m.get("installed", True)]


def voices(info: dict) -> list[dict]:
    """The voices: [{"name", "languages", …}]. One that isn't installed is fetched the first time it speaks."""
    return [v for t in info.get("tts") or [] for v in t.get("voices") or []]


def tag(lang: str) -> str:
    """da_DK, da-dk and da-DK are the same language."""
    return (lang or "").replace("_", "-").lower()


def for_language(things: list[dict], lang: str) -> list[dict]:
    """The models or voices for a language: its own first, then those for another country with the same one."""
    want, base = tag(lang), tag(lang).split("-")[0]
    exact = [t for t in things if want in map(tag, t.get("languages") or [])]
    near = [t for t in things if t not in exact and base in (tag(x).split("-")[0] for x in t.get("languages") or [])]
    return exact + near
