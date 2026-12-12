"""Tests for bounded server-log capture."""

from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from zwave_js_server.exceptions import InvalidServerVersion

from zwave_js_ui_mcp import client, server


def _msg(level="info", node_id=None, text="hi"):
    return SimpleNamespace(
        timestamp="t",
        level=level,
        label="CNTRLR",
        direction="  ",
        context=SimpleNamespace(source="driver", node_id=node_id),
        message=[text],
    )


def _log_driver(messages, start=None):
    handlers = []
    unsubbed = []

    def on(name, cb):
        assert name == "logging"
        handlers.append(cb)
        return lambda: unsubbed.append(True)

    async def start_listening():
        for m in messages:
            for cb in handlers:
                cb({"log_message": m})

    c = SimpleNamespace(
        async_start_listening_logs=start or AsyncMock(side_effect=start_listening),
        async_stop_listening_logs=AsyncMock(),
    )
    return SimpleNamespace(on=on, client=c), unsubbed


async def test_capture_returns_entries_and_cleans_up():
    driver, unsubbed = _log_driver([_msg(text="a"), _msg(text="b")])
    out = await client.capture_logs(driver, duration_s=0.05)
    assert out["count"] == 2 and out["limit_reached"] is False
    assert out["entries"][0]["message"] == ["a"]
    driver.client.async_stop_listening_logs.assert_awaited_once()
    assert unsubbed


async def test_capture_respects_max_entries():
    driver, _ = _log_driver([_msg(text=str(i)) for i in range(10)])
    out = await client.capture_logs(driver, duration_s=5, max_entries=3)
    assert [e["message"] for e in out["entries"]] == [["0"], ["1"], ["2"]]
    assert out["count"] == 3 and out["limit_reached"] is True


async def test_capture_filters_node_and_level():
    driver, _ = _log_driver(
        [_msg("error", 5), _msg("debug", 5), _msg("warn", 6), _msg("warn", 5)]
    )
    out = await client.capture_logs(driver, duration_s=0.05, node_id=5, level="warn")
    assert [e["level"] for e in out["entries"]] == ["error", "warn"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"duration_s": 0},
        {"duration_s": 61},
        {"max_entries": 0},
        {"max_entries": 1001},
        {"level": "loud"},
    ],
)
async def test_capture_rejects_bad_arguments(kwargs):
    driver, _ = _log_driver([])
    with pytest.raises(ValueError):
        await client.capture_logs(driver, **kwargs)


async def test_capture_old_server_gives_clear_error():
    start = AsyncMock(
        side_effect=InvalidServerVersion(
            SimpleNamespace(server_version="1", max_schema_version=30), 31, "too old"
        )
    )
    driver, unsubbed = _log_driver([], start=start)
    with pytest.raises(RuntimeError, match="cannot provide logs"):
        await client.capture_logs(driver, duration_s=0.05)
    assert unsubbed


async def test_tool_is_read_only_and_survives_lockdown(monkeypatch):
    assert "zwave_capture_logs" not in server._MUTATING_TOOLS
    monkeypatch.setenv("ZWAVE_JS_READ_ONLY", "1")
    names = {t.name for t in await server.mcp.list_tools()}
    assert "zwave_capture_logs" in names


async def test_tool_delegates(monkeypatch):
    driver = object()

    @asynccontextmanager
    async def fake():
        yield driver

    monkeypatch.setattr(server.client, "connected_driver", fake)
    cap = AsyncMock(return_value={"count": 0})
    monkeypatch.setattr(server.client, "capture_logs", cap)
    assert await server.zwave_capture_logs(node_id=3, level="warn") == {"count": 0}
    cap.assert_awaited_once_with(driver, 10.0, 200, 3, "warn")
