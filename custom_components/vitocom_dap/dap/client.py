"""HTTP client for the Vitocom 100 LAN1 DAP page (``/dap.php`` with ``doh=1``).

Works without any login and without the Viessmann cloud: the module exposes a
DAP client for its LON bus on ``http://<vitocom>/dap.php``.
"""
from __future__ import annotations

import asyncio
import threading
import urllib.parse
import urllib.request
from typing import Any, Iterable, Mapping, Sequence

from . import protocol as P


class DapError(Exception):
    """Communication or protocol error while talking to the module."""


class DapClient:
    """Synchronous client (stdlib only)."""

    def __init__(
        self,
        host: str,
        port: int = 80,
        path: str = "/dap.php",
        participant: int = 1,
        anlage: int = 1,
        timeout: float = 60.0,
        batch: int = 40,
    ) -> None:
        self.host = host
        self.port = port
        self.path = path
        self.participant = participant
        self.anlage = anlage
        self.timeout = timeout
        self.batch = max(1, batch)
        self._lock = threading.Lock()
        self._reqid = 0

    @property
    def url(self) -> str:
        return "http://%s:%d%s" % (self.host, self.port, self.path)

    def _next_reqid(self) -> int:
        self._reqid = (self._reqid + 1) & 0xFFFF or 1
        return self._reqid

    def post_raw(self, hexstr: str) -> str:
        data = urllib.parse.urlencode({"hexstr": hexstr, "doh": "1"}).encode()
        req = urllib.request.Request(self.url, data=data)
        with self._lock:
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return resp.read().decode("utf-8", "replace")
            except Exception as err:  # noqa: BLE001 - re-raised as DapError
                raise DapError("HTTP request to %s failed: %s" % (self.url, err)) from err

    def execute(self, packets: Sequence[Sequence[int]]) -> list[bytes]:
        page = self.post_raw(P.build_request(packets, self._next_reqid()))
        if P.page_is_invalid(page):
            raise DapError("module rejected the DAP over HTTP request")
        resp = P.extract_doh_response(page)
        if not resp:
            raise DapError("no DOH-RESP in the module answer")
        return P.parse_response(resp)

    # -- single point helpers ------------------------------------------------
    def read(self, addr: str, length: int) -> bytes | None:
        pkt = P.rda_read(addr, length, self.participant, self.anlage)
        out = self.execute([pkt])
        if not out:
            return None
        _status, val = P.parse_packet(out[0])
        return val

    def write(self, addr: str, length: int, value: bytes) -> bool:
        pkt = P.rda_write(addr, length, value, self.participant, self.anlage)
        out = self.execute([pkt])
        return bool(out) and P.parse_write_ack(out[0])

    # -- batched reads -------------------------------------------------------
    def read_many(self, points: Iterable[tuple[str, int]]) -> dict[tuple[str, int], bytes]:
        """Read many ``(addr, length)`` points, batching them into few requests."""
        uniq: list[tuple[str, int]] = []
        seen: set[tuple[str, int]] = set()
        for sig in points:
            if sig not in seen:
                seen.add(sig)
                uniq.append(sig)
        result: dict[tuple[str, int], bytes] = {}
        for i in range(0, len(uniq), self.batch):
            chunk = uniq[i : i + self.batch]
            pkts = [P.rda_read(a, l, self.participant, self.anlage) for a, l in chunk]
            out = self.execute(pkts)
            for sig, pkt in zip(chunk, out):
                _status, val = P.parse_packet(pkt)
                if val is not None:
                    result[sig] = val
        return result


class AsyncDapClient:
    """Asyncio client used by the Home Assistant integration (aiohttp)."""

    def __init__(
        self,
        session: Any,
        host: str,
        port: int = 80,
        path: str = "/dap.php",
        participant: int = 1,
        anlage: int = 1,
        timeout: float = 60.0,
        batch: int = 40,
    ) -> None:
        self.session = session
        self.host = host
        self.port = port
        self.path = path
        self.participant = participant
        self.anlage = anlage
        self.timeout = timeout
        self.batch = max(1, batch)
        self._reqid = 0
        self._lock = asyncio.Lock()

    @property
    def url(self) -> str:
        return "http://%s:%d%s" % (self.host, self.port, self.path)

    def _next_reqid(self) -> int:
        self._reqid = (self._reqid + 1) & 0xFFFF or 1
        return self._reqid

    async def post_raw(self, hexstr: str) -> str:
        data = {"hexstr": hexstr, "doh": "1"}
        async with self._lock:
            try:
                async with self.session.post(
                    self.url, data=data, timeout=self.timeout
                ) as resp:
                    resp.raise_for_status()
                    return await resp.text()
            except Exception as err:  # noqa: BLE001
                raise DapError("HTTP request to %s failed: %s" % (self.url, err)) from err

    async def execute(self, packets: Sequence[Sequence[int]]) -> list[bytes]:
        page = await self.post_raw(P.build_request(packets, self._next_reqid()))
        if P.page_is_invalid(page):
            raise DapError("module rejected the DAP over HTTP request")
        resp = P.extract_doh_response(page)
        if not resp:
            raise DapError("no DOH-RESP in the module answer")
        return P.parse_response(resp)

    async def read(self, addr: str, length: int) -> bytes | None:
        pkt = P.rda_read(addr, length, self.participant, self.anlage)
        out = await self.execute([pkt])
        if not out:
            return None
        _status, val = P.parse_packet(out[0])
        return val

    async def write(self, addr: str, length: int, value: bytes) -> bool:
        pkt = P.rda_write(addr, length, value, self.participant, self.anlage)
        out = await self.execute([pkt])
        return bool(out) and P.parse_write_ack(out[0])

    async def read_many(self, points: Iterable[tuple[str, int]]) -> dict[tuple[str, int], bytes]:
        uniq: list[tuple[str, int]] = []
        seen: set[tuple[str, int]] = set()
        for sig in points:
            if sig not in seen:
                seen.add(sig)
                uniq.append(sig)
        result: dict[tuple[str, int], bytes] = {}
        for i in range(0, len(uniq), self.batch):
            chunk = uniq[i : i + self.batch]
            pkts = [P.rda_read(a, l, self.participant, self.anlage) for a, l in chunk]
            out = await self.execute(pkts)
            for sig, pkt in zip(chunk, out):
                _status, val = P.parse_packet(pkt)
                if val is not None:
                    result[sig] = val
        return result


def read_points_sync(
    host: str, points: Mapping[str, Mapping[str, Any]], **kwargs: Any
) -> dict[str, Any]:
    """Convenience helper: read the given point specs and decode them."""
    from .decode import decode_value

    client = DapClient(host, **kwargs)
    sigs = [(s["addr"], s["len"]) for s in points.values() if s.get("addr")]
    raw = client.read_many(sigs)
    out: dict[str, Any] = {}
    for key, spec in points.items():
        if not spec.get("addr"):
            continue
        val = raw.get((spec["addr"], spec["len"]))
        if val is not None:
            out[key] = decode_value(val, spec)
    return out
