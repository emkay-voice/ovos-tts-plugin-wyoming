"""Against a little Wyoming server of our own: `pytest`."""
import json
import socketserver
import threading
import wave

import pytest

from ovos_tts_plugin_wyoming.client import WyomingError, describe, for_language, models, voices
from ovos_tts_plugin_wyoming import WyomingTTS

INFO = {"asr": [{"name": "faster-whisper", "models": [{"name": "small-int8", "installed": True, "languages": ["da", "en"]}]}],
        "tts": [{"name": "piper", "voices": [{"name": "en_GB-alba-medium", "languages": ["en_GB"]},
                                             {"name": "en_US-lessac-medium", "languages": ["en_US"]},
                                             {"name": "da_DK-talesyntese-medium", "languages": ["da_DK"]}]}]}


class Server(socketserver.StreamRequestHandler):
    def event(self, kind, data=None, payload=b"", inline=False):
        head, body = {"type": kind}, b""
        if data and inline:
            head["data"] = data
        elif data:
            body = json.dumps(data).encode()
            head["data_length"] = len(body)
        if payload:
            head["payload_length"] = len(payload)
        self.wfile.write(json.dumps(head).encode() + b"\n" + body + payload)

    def handle(self):
        heard = b""
        while line := self.rfile.readline():
            head = json.loads(line)
            data = head.get("data") or json.loads(self.rfile.read(head.get("data_length", 0)) or b"{}")
            payload = self.rfile.read(head.get("payload_length", 0))
            self.server.seen.append((head["type"], data))
            if head["type"] == "describe":
                self.event("info", INFO)
            elif head["type"] == "audio-chunk":
                heard += payload
            elif head["type"] == "audio-stop":
                self.event("transcript-start")
                self.event("transcript", {"text": f" {len(heard)} bytes æøå "}, inline=True)
            elif head["type"] == "synthesize" and data["text"] == "fail":
                self.event("error", {"text": "no such voice"})
            elif head["type"] == "synthesize":
                fmt = {"rate": 22050, "width": 2, "channels": 1}
                self.event("audio-start", fmt)
                self.event("audio-chunk", fmt, b"\1\0" * 100)
                self.event("audio-chunk", fmt, b"\2\0" * 50)
                self.event("audio-stop")


@pytest.fixture
def server():
    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), Server) as s:
        s.daemon_threads, s.seen = True, []
        threading.Thread(target=s.serve_forever, daemon=True).start()
        yield s
        s.shutdown()


def at(server, **more):
    return {"host": "127.0.0.1", "port": server.server_address[1], "lang": "da-DK", **more}


def test_what_a_server_has(server):
    info = describe("127.0.0.1", server.server_address[1])
    assert [m["name"] for m in models(info)] == ["small-int8"]
    assert [v["name"] for v in for_language(voices(info), "en-us")] == ["en_US-lessac-medium", "en_GB-alba-medium"]
    assert for_language(voices(info), "de-DE") == []


@pytest.mark.parametrize("config,asked,voice", [
    ({}, {}, "da_DK-talesyntese-medium"),
    ({"voice": "da_DK-other"}, {}, "da_DK-other"),
    ({"voice": "da_DK-other"}, {"lang": "en-US"}, "en_US-lessac-medium"),
    ({"voice": "da_DK-other"}, {"voice": "da_DK-third"}, "da_DK-third"),
    ({}, {"lang": "de-DE"}, None),
])
def test_it_speaks(server, tmp_path, config, asked, voice):
    wav = tmp_path / "said.wav"
    WyomingTTS(at(server, **config)).get_tts("tænd lyset", str(wav), **asked)
    with wave.open(str(wav)) as w:
        assert (w.getframerate(), w.getnframes()) == (22050, 150)
    said = [d for k, d in server.seen if k == "synthesize"][0]
    assert said == {"text": "tænd lyset", **({"voice": {"name": voice}} if voice else {})}


def test_what_went_wrong_is_said(server, tmp_path):
    with pytest.raises(WyomingError, match="no such voice"):
        WyomingTTS(at(server, voice="x")).get_tts("fail", str(tmp_path / "x.wav"))
    with pytest.raises(WyomingError, match="no Wyoming server"):
        describe("127.0.0.1", 9)


def test_openvoiceos_finds_it():
    from ovos_plugin_manager.tts import find_tts_plugins
    assert find_tts_plugins()["ovos-tts-plugin-wyoming"] is WyomingTTS
