"""Local regression for request latency injection. No Odoo service required."""

import socket
import time

from tests.helpers.flaky_proxy import FlakyProxy


def test_request_delay_precedes_the_upstream_connection():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(3)
        proxy = FlakyProxy(*listener.getsockname())
        delay = 0.3
        proxy.set_request_delay(delay)
        try:
            with socket.create_connection(("127.0.0.1", proxy.start()), timeout=3) as client:
                start = time.monotonic()
                client.sendall(b"ping")
                upstream, _ = listener.accept()
                with upstream:
                    # A server may close an idle connection before the delay expires.
                    assert time.monotonic() - start >= delay
                    upstream.settimeout(3)
                    with upstream.makefile("rb") as stream:
                        assert stream.read(4) == b"ping"
        finally:
            proxy.stop()
