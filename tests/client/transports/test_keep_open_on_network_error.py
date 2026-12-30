"""StreamableHttpTransport forwards keep_open_on_network_error to the SDK."""

import contextlib
from collections.abc import AsyncGenerator
from typing import Any

import httpx2
import pytest

from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.client.transports import http as http_transport
from fastmcp.client.transports.base import TransportOptions


class _FakeSession:
    def __init__(self, read_stream: Any, write_stream: Any, **kwargs: Any):
        self.read_stream = read_stream
        self.write_stream = write_stream

    async def __aenter__(self) -> "_FakeSession":
        return self

    async def __aexit__(self, *exc: Any) -> None:
        return None


@pytest.mark.parametrize("keep_open", [True, False])
async def test_keep_open_on_network_error_is_forwarded(
    keep_open: bool, monkeypatch: pytest.MonkeyPatch
):
    captured: dict[str, Any] = {}

    @contextlib.asynccontextmanager
    async def fake_streamable_http_client(
        url: str, **kwargs: Any
    ) -> AsyncGenerator[tuple[object, object], None]:
        captured["url"] = url
        captured.update(kwargs)
        yield object(), object()

    monkeypatch.setattr(
        http_transport, "streamable_http_client", fake_streamable_http_client
    )

    transport = StreamableHttpTransport(
        "https://api.example.com/mcp",
        # The SDK client is faked below; keep httpx from reading proxy
        # settings out of the environment for a client that never connects.
        httpx_client_factory=lambda **kwargs: httpx2.AsyncClient(  # ty:ignore[invalid-argument-type]
            trust_env=False, **kwargs
        ),
        keep_open_on_network_error=keep_open,
    )
    options = TransportOptions(session_class=_FakeSession)  # ty:ignore[invalid-argument-type]
    async with transport.connect_session(transport_options=options):
        pass

    assert captured["url"] == "https://api.example.com/mcp"
    assert captured["keep_open_on_network_error"] is keep_open


def test_keep_open_on_network_error_defaults_to_false():
    transport = StreamableHttpTransport("https://api.example.com/mcp")
    assert transport.keep_open_on_network_error is False
