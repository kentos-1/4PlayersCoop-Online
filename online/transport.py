"""Four-slot pose transport. All callbacks run on the caller's asyncio loop."""

import asyncio
import json
import re
from collections import deque
from urllib.parse import urlsplit

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed


VERSION = 1
TICK = 1 / 20
FRESH = 0.6
TIMEOUT = 4
LIMITS = (16000, 16000, 3000, 6.284)  # heading in radians, allow rounded 2*pi
INVITE = re.compile(r"[A-Za-z0-9_-]{22}")
OPTIONS = dict(compression=None, max_size=1024, max_queue=8, write_limit=4096,
               open_timeout=8, close_timeout=1, ping_interval=5, ping_timeout=5)
ERRORS = {4000: "Invalid frame", 4001: "Protocol version mismatch",
          4002: "Room not found", 4003: "Room full", 4004: "Host disconnected",
          4005: "Peer timed out", 4006: "Relay busy", 4007: "Too many updates",
          4008: "У хоста нет снимка сохранения. Нужна новая версия CoopEasy."}


def endpoint(url):
    parts = urlsplit(url)
    host = parts.hostname
    if not host or parts.username is not None or parts.query or parts.fragment:
        raise ValueError("Use a relay URL without credentials, query or fragment")
    if parts.scheme == "ws" and host in ("127.0.0.1", "::1", "localhost"):
        return ("127.0.0.1" if host == "localhost" else host), parts.port or 80
    if parts.scheme != "wss":
        raise ValueError("Use wss:// (ws:// is for loopback tests only)")
    return host, parts.port or 443


def pose(value):
    if value is None:
        return None
    if (not isinstance(value, list) or len(value) != 4 or
            not all(type(n) in (float, int) and -limit <= n <= limit
                    for n, limit in zip(value, LIMITS))):
        raise ValueError("Invalid pose")
    return [float(n) for n in value]


def poses(values):
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError("Expected four slots")
    return [pose(value) for value in values]


async def receive(ws, size=2):
    async with asyncio.timeout(TIMEOUT):
        raw = await ws.recv()
    if not isinstance(raw, str):
        raise ValueError("Expected a text frame")
    fields = json.loads(raw)
    if (not isinstance(fields, list) or len(fields) != size or
            type(fields[0]) is not int or not 0 <= fields[0] < 2**53):
        raise ValueError("Invalid frame")
    return fields


async def send(ws, *fields):
    async with asyncio.timeout(TIMEOUT):
        await ws.send(json.dumps(fields, allow_nan=False, separators=(",", ":")))


async def _play(ws, slot, sample, publish):
    # Keep sending at 20 Hz even when the round trip is longer than one tick.
    # There is exactly one ordered response per sample. Age it from send time,
    # so a delayed batch of replies cannot resurrect old poses.
    now = asyncio.get_running_loop().time
    pending = deque()
    revision, latest, stamp = 0, [None] * 4, 0.0

    async def read_updates():
        nonlocal revision, latest, stamp
        while True:
            revision, values = await receive(ws)
            if not pending:
                raise ValueError("Unexpected relay update")
            latest, stamp = poses(values), pending.popleft()

    reader = asyncio.create_task(read_updates())
    try:
        while not reader.done():
            start = now()
            if pending and start - pending[0] > TIMEOUT:
                raise TimeoutError("Relay not responding")
            local = pose(sample())
            frame = latest.copy() if start - stamp <= FRESH else [None] * 4
            if slot == 0:
                frame[0] = local
            pending.append(start)
            await send(ws, revision, frame if slot == 0 else local)
            publish(slot, frame)
            await asyncio.wait({reader}, timeout=max(0, TICK - (now() - start)))
        await reader
    finally:
        reader.cancel()
        await asyncio.gather(reader, return_exceptions=True)


async def run(url, invite, sample, publish, status):
    """Create a room with invite=None, or join by code. Cancel to leave."""
    host, port = endpoint(url)
    if invite is not None and (not isinstance(invite, str) or not INVITE.fullmatch(invite)):
        raise ValueError("Invalid invitation format")
    try:
        # Explicit destination also prevents cross-origin WebSocket redirects.
        async with connect(url, host=host, port=port, proxy=None, **OPTIONS) as ws:
            await send(ws, VERSION, invite)
            version, slot, code = await receive(ws, 3)
            if (version != VERSION or type(slot) is not int or slot not in range(4)
                    or (slot == 0) != (invite is None) or not isinstance(code, str)
                    or not INVITE.fullmatch(code) or (slot and code != invite)):
                raise ValueError("Invalid relay handshake")
            try:
                status(f"Connected: P{slot + 1}")
                if slot == 0:
                    status(f"Invitation: {code}")
                await _play(ws, slot, sample, publish)
            finally:
                publish(slot, [None] * 4)
    except ConnectionClosed as exc:
        code = exc.rcvd.code if exc.rcvd else None
        raise ConnectionError(ERRORS.get(code, "Relay disconnected")) from None
    except TimeoutError:
        raise TimeoutError("Relay not responding") from None
