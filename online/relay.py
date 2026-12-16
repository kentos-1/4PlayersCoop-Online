"""In-memory room relay. Only Caddy's HTTPS endpoint should be public."""

import argparse
import asyncio
import secrets
from time import monotonic

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from transport import ERRORS, FRESH, INVITE, OPTIONS, VERSION, pose, poses, receive, send
import saves


class Room:
    def __init__(self):
        self.guests = [None] * 4  # slot 0 is reserved for the host
        self.revision = 0
        self.inputs = [None] * 4
        self.updated = [0.0] * 4
        self.snapshot = [None] * 4

    def assign(self, slot, ws):
        self.guests[slot] = ws
        self.inputs[slot] = self.snapshot[slot] = None
        self.updated[slot] = 0.0
        # Don't apply an in-flight host frame to a new owner of the same slot.
        self.revision += 1

    def update(self, slot, revision, value, now):
        if slot == 0:
            frame = poses(value)
            if revision == self.revision:
                self.snapshot = frame
                self.updated[0] = now
            return [p if now - stamp <= FRESH else None
                    for p, stamp in zip(self.inputs, self.updated)]

        value = pose(value)
        if self.inputs[slot] is not None and (value is None or now - self.updated[slot] > FRESH):
            # A pause also invalidates host frames still in transit.
            self.snapshot[slot] = None
            self.revision += 1
        self.inputs[slot] = value
        self.updated[slot] = now
        # Guests only see the last snapshot explicitly supplied by the host.
        if now - self.updated[0] > FRESH:
            return [None] * 4
        return [p if now - stamp <= FRESH else None
                for p, stamp in zip(self.snapshot, self.updated)]


async def close(ws, code):
    await ws.close(code, ERRORS[code])


class Relay:
    def __init__(self, limit=128, save_bundle=None):
        self.rooms = {}
        self.limit = limit
        self.save_bundle = save_bundle
        self.downloads = 0

    async def __call__(self, ws):
        slot = None
        try:
            version, code = await receive(ws)
            if version != VERSION:
                return await close(ws, 4001)
            if ws.request.path == '/save':
                if not isinstance(code, str) or not INVITE.fullmatch(code):
                    return await close(ws, 4000)
                if code not in self.rooms:
                    return await close(ws, 4002)
                if self.save_bundle is None:
                    return await close(ws, 4008)
                if self.downloads >= 3:
                    return await close(ws, 4006)
                self.downloads += 1
                try:
                    await saves.serve(ws, self.save_bundle)
                finally:
                    self.downloads -= 1
                return
            if code is None:
                if len(self.rooms) >= self.limit:
                    return await close(ws, 4006)
                code = secrets.token_urlsafe(16)
                while code in self.rooms:
                    code = secrets.token_urlsafe(16)
                self.rooms[code] = room = Room()
                slot = 0
            else:
                if not isinstance(code, str) or not INVITE.fullmatch(code):
                    return await close(ws, 4000)
                room = self.rooms.get(code)
                if room is None:
                    return await close(ws, 4002)
                if None not in room.guests[1:]:
                    return await close(ws, 4003)
                slot = room.guests.index(None, 1)
                room.assign(slot, ws)

            await send(ws, VERSION, slot, code)
            start, count = monotonic(), 0
            while True:
                revision, value = await receive(ws)
                now = monotonic()
                if now - start >= 1:
                    start, count = now, 0
                count += 1
                if count > 60:
                    return await close(ws, 4007)
                reply = room.update(slot, revision, value, now)
                await send(ws, room.revision, reply)
        except ConnectionClosed:
            pass
        except (ValueError, RecursionError):
            await close(ws, 4000)
        except TimeoutError:
            await close(ws, 4005)
        finally:
            if slot == 0:
                del self.rooms[code]
                await asyncio.gather(*(close(peer, 4004) for peer in room.guests if peer))
            elif slot is not None:
                room.assign(slot, None)


def listen(port=8765, limit=128, save_bundle=None):
    return serve(Relay(limit, save_bundle), "127.0.0.1", port, origins=[None], **OPTIONS)


async def main(port):
    async with listen(port) as server:
        print(f"Relay listening on 127.0.0.1:{port}", flush=True)
        await server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    try:
        asyncio.run(main(parser.parse_args().port))
    except KeyboardInterrupt:
        pass
