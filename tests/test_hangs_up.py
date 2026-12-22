"""A server that takes the connection and drops it – as one that is still starting – is "not there"."""
import socket
import struct
import threading

import pytest

from ovos_tts_plugin_wyoming.client import WyomingError, describe


def test_reset():
    srv = socket.create_server(("127.0.0.1", 0))

    def drop():
        c, _ = srv.accept()
        c.recv(1)
        c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))  # RST, not FIN
        c.close()
    threading.Thread(target=drop, daemon=True).start()
    with pytest.raises(WyomingError):
        describe("127.0.0.1", srv.getsockname()[1])
