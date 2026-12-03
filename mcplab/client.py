"""Talk to the keydata MCP server from Python, with the same calls Claude or Cursor make.

MCP over Streamable HTTP is JSON-RPC in an HTTP POST. A client sends a handshake
(`initialize`), then `tools/list` and `tools/call`. This server needs no key and
keeps no session, so that is all a client has to do. The standard library is enough.

Every answer is also saved under `cache/`, keyed by the call. The server keeps only
the newest 30 days, so without the cache these notebooks would stop running about
a month after their day. Set MCPLAB_REFRESH=1 to ask the server again.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
URL = os.environ.get("KEYDATA_MCP_URL", "https://keydata.shop/mcp")
PROTOCOL = "2025-06-18"

# The day studied: the newest one on the server when this was written, and the first with all seven coins.
DAY = "2026-12-02"
START, END = "2026-12-02 00:00:00", "2026-12-03 00:00:00"
COINS = ("btc", "eth", "sol", "xrp", "doge", "bnb", "hype")
RETRY_WAITS = (1, 2, 4, 8, None)  # seconds before each retry; None marks the last attempt


class MCPError(RuntimeError):
    pass


def cache_key(method: str, params: dict) -> str:
    blob = json.dumps([method, params], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:20]


def read_message(body: str, content_type: str, rid: int | None) -> dict | None:
    """The JSON-RPC answer, whether it came as plain JSON or as a server-sent event stream."""
    if not body.strip():
        return None
    if "text/event-stream" not in content_type:
        return json.loads(body)
    messages = [json.loads(line[5:]) for line in body.splitlines() if line.startswith("data:") and line[5:].strip()]
    return next((m for m in messages if m.get("id") == rid), messages[-1] if messages else None)


def frame(result: dict) -> pd.DataFrame:
    """A tool answer with `columns` and `rows` as a DataFrame. Timestamps are UTC."""
    df = pd.DataFrame(result["rows"], columns=result["columns"])
    for col in df.columns:
        if col == "ts" or col.endswith("_ts") or col in ("market_start", "market_end"):
            df[col] = pd.to_datetime(df[col], utc=True)
    return df


class Client:
    def __init__(self, url: str = URL, cache_dir: Path | str = ROOT / "cache", refresh: bool | None = None):
        self.url = url
        self.cache_dir = Path(cache_dir)
        self.refresh = os.environ.get("MCPLAB_REFRESH") == "1" if refresh is None else refresh
        self.version: str | None = None
        self.calls: list[dict] = []
        self._id = 0

    # --- the wire ---------------------------------------------------------

    def _post(self, payload: dict) -> dict | None:
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   "User-Agent": "polymarket-mcp-day/1"}
        if self.version:
            headers["MCP-Protocol-Version"] = self.version
        data = json.dumps(payload).encode()
        for wait in RETRY_WAITS:
            request = urllib.request.Request(self.url, data=data, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=90) as r:
                    return read_message(r.read().decode(), r.headers.get("Content-Type", ""), payload.get("id"))
            except urllib.error.HTTPError as e:
                # 429: the server's per-address limit, usually another open client. It passes.
                if e.code in (429, 502, 503) and wait is not None:
                    time.sleep(wait)
                    continue
                raise MCPError(f"{self.url} answered HTTP {e.code}") from None
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                raise MCPError(f"cannot reach {self.url}: {getattr(e, 'reason', e)}") from None
        return None

    def _rpc(self, method: str, params: dict) -> dict:
        if self.version is None and method != "initialize":
            self.connect()
        self._id += 1
        message = self._post({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})
        if message is None:
            raise MCPError(f"{method}: empty answer")
        if "error" in message:
            raise MCPError(f"{method}: {message['error'].get('message', message['error'])}")
        return message["result"]

    def connect(self) -> dict:
        """The handshake: agree on a protocol version, then say the client is ready."""
        result = self._rpc("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                          "clientInfo": {"name": "polymarket-mcp-day", "version": "1"}})
        self.version = result.get("protocolVersion", PROTOCOL)
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result

    # --- cached calls -----------------------------------------------------

    def _cached(self, method: str, params: dict, fetch) -> dict:
        path = self.cache_dir / f"{cache_key(method, params)}.json"
        if path.exists() and not self.refresh:
            return json.loads(path.read_text())["result"]
        result = fetch()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"method": method, "params": params, "result": result}, indent=1) + "\n")
        return result

    def server_info(self) -> dict:
        """What the server says about itself in the handshake: name, version and its instructions for a model."""
        return self._cached("initialize", {}, self.connect)

    def tools(self) -> list[dict]:
        return self._cached("tools/list", {}, lambda: self._rpc("tools/list", {}))["tools"]

    def call(self, tool: str, **args) -> dict:
        """Call one tool. The answer is the JSON the tool returns; an error from the tool raises MCPError."""
        params = {"name": tool, "arguments": args}
        path = self.cache_dir / f"{cache_key('tools/call', params)}.json"
        cached = path.exists() and not self.refresh
        started = time.perf_counter()
        result = self._cached("tools/call", params, lambda: self._rpc("tools/call", params))
        text = "\n".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
        if result.get("isError"):
            path.unlink(missing_ok=True)  # an error is not an answer worth keeping
            raise MCPError(text or f"{tool} failed")
        answer = json.loads(text)
        answer = json.loads(answer["result"]) if set(answer) == {"result"} and isinstance(answer["result"], str) else answer
        rows = answer.get("rows")
        self.calls.append({"tool": tool, "rows": answer.get("row_count", len(rows) if isinstance(rows, list) else 0),
                           "server_ms": answer.get("elapsed_ms"), "cached": cached,
                           "seconds": round(time.perf_counter() - started, 2)})
        return answer

    def sql(self, query: str, max_rows: int = 1000) -> pd.DataFrame:
        """run_sql as a DataFrame. A cut answer raises: aggregate on the server instead of reading rows."""
        answer = self.call("run_sql", sql=query.strip(), max_rows=max_rows)
        if answer.get("truncated"):
            raise MCPError(f"the answer was cut at {answer['row_count']} rows: group or filter it in SQL")
        return frame(answer)

    def summary(self) -> pd.DataFrame:
        """The calls this client made: one row per tool."""
        calls = pd.DataFrame(self.calls, columns=["tool", "rows", "server_ms", "cached", "seconds"])
        return calls.groupby("tool").agg(calls=("tool", "size"), rows=("rows", "sum"),
                                         server_ms=("server_ms", "sum")).sort_values("calls", ascending=False)
