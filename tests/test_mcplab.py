import json

import numpy as np
import pytest

from mcplab.client import Client, MCPError, cache_key, frame, read_message
from mcplab.stats import brier, wilson


class FakeServer:
    """Answers the way the keydata server does, and counts what it was asked."""

    def __init__(self, answer, is_error=False):
        self.answer, self.is_error, self.methods = answer, is_error, []

    def __call__(self, payload):
        self.methods.append(payload["method"])
        if payload["method"] == "initialize":
            return {"jsonrpc": "2.0", "id": payload["id"], "result": {"protocolVersion": "2025-06-18"}}
        if "id" not in payload:
            return None
        text = self.answer if isinstance(self.answer, str) else json.dumps(self.answer)
        return {"jsonrpc": "2.0", "id": payload["id"],
                "result": {"content": [{"type": "text", "text": text}], "isError": self.is_error}}


def client(tmp_path, monkeypatch, server):
    c = Client(url="http://test/mcp", cache_dir=tmp_path, refresh=False)
    monkeypatch.setattr(c, "_post", server)
    return c


ANSWER = {"columns": ["ts", "coin", "x"], "rows": [["2026-12-02 00:00:00", "btc", 1.5]],
          "row_count": 1, "truncated": False, "elapsed_ms": 7}


def test_a_call_shakes_hands_first_and_reads_the_answer(tmp_path, monkeypatch):
    server = FakeServer(ANSWER)
    answer = client(tmp_path, monkeypatch, server).call("run_sql", sql="select 1")
    assert server.methods == ["initialize", "notifications/initialized", "tools/call"]
    assert answer["rows"] == ANSWER["rows"]


def test_a_cached_answer_needs_no_server(tmp_path, monkeypatch):
    client(tmp_path, monkeypatch, FakeServer(ANSWER)).call("run_sql", sql="select 1")
    again = client(tmp_path, monkeypatch, lambda payload: pytest.fail("the server was asked again"))
    assert again.call("run_sql", sql="select 1")["rows"] == ANSWER["rows"]
    assert again.calls[0]["cached"] is True


def test_a_tool_error_raises_and_is_not_cached(tmp_path, monkeypatch):
    c = client(tmp_path, monkeypatch, FakeServer("Error executing tool run_sql: syntax", is_error=True))
    with pytest.raises(MCPError, match="syntax"):
        c.call("run_sql", sql="selec 1")
    assert not list(tmp_path.glob("*.json"))


def test_a_cut_answer_is_refused(tmp_path, monkeypatch):
    cut = dict(ANSWER, row_count=1000, truncated=True)
    with pytest.raises(MCPError, match="cut at 1000"):
        client(tmp_path, monkeypatch, FakeServer(cut)).sql("select * from cex")


def test_the_key_ignores_argument_order():
    assert cache_key("tools/call", {"a": 1, "b": 2}) == cache_key("tools/call", {"b": 2, "a": 1})


def test_an_event_stream_answer_is_read():
    body = 'event: message\ndata: {"jsonrpc": "2.0", "id": 3, "result": {"ok": true}}\n\n'
    assert read_message(body, "text/event-stream", 3) == {"jsonrpc": "2.0", "id": 3, "result": {"ok": True}}


def test_frame_makes_times_utc_and_leaves_prices_alone():
    df = frame({"columns": ["ts", "up_mid_at_start"], "rows": [["2026-12-02 00:00:00", 0.5]]})
    assert str(df["ts"].dt.tz) == "UTC"
    assert df["up_mid_at_start"].dtype == float


def test_brier_and_wilson():
    assert brier([0.5, 0.5], [0, 1]) == 0.25
    lo, hi = wilson(0, 10)
    assert lo == 0 and 0 < hi < 0.35
    lo, hi = wilson(np.array([50]), np.array([100]))
    assert lo[0] < 0.5 < hi[0]
