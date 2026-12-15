"""Run from the repository root: python -m unittest discover -s online -v"""

import asyncio
import unittest
from unittest.mock import patch

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

import relay
import transport as net


class Player:
    def __init__(self, url, code, sample):
        self.sample = sample
        self.code = code
        self.slot = None
        self.frame = None
        self.task = asyncio.create_task(net.run(url, code, lambda: self.sample,
                                                self.publish, self.status))

    def publish(self, slot, frame):
        self.slot, self.frame = slot, frame

    def status(self, text):
        if text.startswith("Invitation: "):
            self.code = text.split()[-1]

    async def stop(self):
        self.task.cancel()
        await asyncio.gather(self.task, return_exceptions=True)


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        server = await self.enterAsyncContext(relay.listen(0))
        self.url = f"ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/"
        self.players = []

    async def until(self, condition):
        async with asyncio.timeout(3):
            while not condition():
                for player in self.players:
                    if player.task.done() and not player.task.cancelled():
                        await player.task
                await asyncio.sleep(0.01)

    async def start(self, code, sample):
        player = Player(self.url, code, sample)
        self.players.append(player)
        self.addAsyncCleanup(player.stop)
        await self.until(lambda: player.slot is not None)
        return player

    async def rejected(self, code, message):
        with self.assertRaisesRegex(ConnectionError, message):
            await asyncio.wait_for(net.run(self.url, code, lambda: None,
                                           lambda *_: None, lambda _: None), 2)

    async def test_four_players_and_replacement(self):
        frames = [[float(i), -2.0, 3.25, 1.57] for i in range(4)]
        host = await self.start(None, frames[0])
        self.assertIsNotNone(net.INVITE.fullmatch(host.code))
        for value in frames[1:]:
            await self.start(host.code, value)
        self.assertEqual([p.slot for p in self.players], list(range(4)))
        await self.until(lambda: all(p.frame == frames for p in self.players))
        await self.rejected(host.code, "Room full")
        self.players[2].sample = None
        await self.until(lambda: all(p.frame[2] is None for p in self.players))
        await self.players[1].stop()
        await self.until(lambda: host.frame[1] is None)
        replacement = await self.start(host.code, [11, 12, 13, -1])
        self.assertEqual(replacement.slot, 1)
        await self.until(lambda: self.players[3].frame[1] == replacement.sample)
        await host.stop()
        for player in self.players[2:]:
            with self.assertRaisesRegex(ConnectionError, "Host disconnected"):
                await asyncio.wait_for(player.task, 2)
            self.assertEqual(player.frame, [None] * 4)
        await self.rejected(host.code, "Room not found")

    async def test_invalid_room(self):
        await self.rejected("x" * 22, "Room not found")

    def test_inflight_host_frame_after_pause_and_replacement(self):
        room = relay.Room()
        room.assign(1, object())
        old = [1, 2, 3, 0]
        snapshot = [None, old, None, None]
        rev = room.revision
        room.update(1, rev, old, 10.0)
        room.update(0, rev, snapshot, 10.1)
        self.assertEqual(room.update(1, rev, None, 10.2), [None] * 4)
        room.update(0, rev, snapshot, 10.3)
        self.assertIsNone(room.update(1, rev, old, 10.4)[1])
        rev = room.revision
        room.assign(1, None)
        room.assign(1, object())
        room.update(0, rev, snapshot, 10.5)
        self.assertIsNone(room.update(1, rev, [4, 5, 6, 0], 10.6)[1])

    async def test_only_host_publishes_and_stale_inputs_expire(self):
        async with connect(self.url, proxy=None) as host, connect(self.url, proxy=None) as guest:
            await net.send(host, net.VERSION, None)
            _, _, code = await net.receive(host, 3)
            await net.send(guest, net.VERSION, code)
            await net.receive(guest, 3)
            value = [11, 12, 13, -1]
            await net.send(guest, 0, value)
            revision, snapshot = await net.receive(guest)
            self.assertEqual(snapshot, [None] * 4)
            await net.send(host, revision, [None] * 4)
            _, inputs = await net.receive(host)
            self.assertEqual(inputs[1], value)
            await net.send(guest, revision, value)
            self.assertEqual((await net.receive(guest))[1], [None] * 4)
            await asyncio.sleep(net.FRESH + 0.05)
            await net.send(host, revision, [None] * 4)
            self.assertEqual((await net.receive(host))[1], [None] * 4)

    async def test_bad_version_and_invalid_guest(self):
        host = await self.start(None, None)
        for version, expected in [(net.VERSION + 1, 4001), (net.VERSION, 4000)]:
            async with connect(self.url, proxy=None) as ws:
                await net.send(ws, version, host.code)
                if version == net.VERSION:
                    await net.receive(ws, 3)
                    await net.send(ws, 0, [None] * 4)  # guest can't submit a snapshot
                with self.assertRaises(ConnectionClosed) as error:
                    await ws.recv()
                self.assertEqual(error.exception.rcvd.code, expected)
        self.assertFalse(host.task.done())

    async def test_handshake_timeout(self):
        with patch.object(net, "TIMEOUT", 0.15):
            async with connect(self.url, proxy=None) as ws:
                with self.assertRaises(ConnectionClosed) as error:
                    await asyncio.wait_for(ws.recv(), 2)
                self.assertEqual(error.exception.rcvd.code, 4005)

    def test_validation(self):
        self.assertEqual(net.endpoint("wss://relay.example.org/"), ("relay.example.org", 443))
        for url in ("http://localhost", "ws://relay.example.org", "ws://127.0.0.1.example.org",
                    "wss://user@relay.example.org", "ws://localhost/?code=foo"):
            with self.assertRaises(ValueError):
                net.endpoint(url)
        self.assertEqual(net.pose([16000, -16000, 3000, 6.2832])[1], -16000)
        for value in (True, float("nan"), float("inf"), -16001, "0", [], {}):
            with self.assertRaises(ValueError):
                net.pose([value, 1, 2, 3])


if __name__ == "__main__":
    unittest.main()
