import asyncio
import sys
import unittest
from unittest.mock import patch, AsyncMock

if sys.platform == 'win32':
    import client
    import smoke


@unittest.skipUnless(sys.platform == 'win32', 'Windows shared memory')
class ClientTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.object(client, 'NAME', client.NAME + '.test'))
        self.game = self.enterContext(client.Game())
        self.output = self.enterContext(patch('builtins.print'))

    def test_local_sample_expires_and_publish_preserves_local(self):
        page = self.game.page
        now = client.k32.GetTickCount64()
        pose = [100., 1., 2., -1.]
        client.PAGE.pack_into(page, 0, now, 0, 1, 0, 0, 0, *pose, *([0]*16))
        self.game.publish(2, [pose, None, pose, None])
        self.assertEqual(self.game.sample(), pose)
        self.assertEqual(client.PAGE.unpack(page)[3:5], (2, 5))
        client.struct.pack_into('<Q', page, 0, now-1500)
        self.assertIsNone(self.game.sample())
        client.struct.pack_into('<I', page, 28, 14)
        self.game.publish(0, [pose] * 4)
        self.assertEqual(self.game.state[2], 0)

    def test_game_menu_uses_local_smoke(self):
        with patch.object(sys, 'argv', ['CoopOnline.exe']), patch('builtins.input', return_value='6'), \
             patch.object(client, 'Game') as game, patch.object(smoke, 'check', new_callable=AsyncMock) as check:
            client.main()
            check.assert_awaited_once_with(game.return_value.__enter__.return_value, timeout=240, guests=3, hold=15)

    async def test_quick_host_without_public_traffic(self):
        # Use a real local WebSocket server; mock only cloudflared's log pipe.
        reader = asyncio.StreamReader()
        reader.feed_data(b'url: https://mock-xyz.trycloudflare.com |\n')
        reader.feed_eof()
        proc = AsyncMock(stdout=reader, returncode=0)
        with patch.object(client.shutil, 'which', return_value='cloudflared.exe'), \
             patch.object(asyncio, 'create_subprocess_exec', return_value=proc):
            with self.assertRaisesRegex(ConnectionError, 'Cloudflare'):
                await asyncio.wait_for(client.quick_host(self.game), timeout=3)
        invitations = [str(c.args[0]) for c in self.output.call_args_list if c.args[0].startswith('wss://')]
        self.assertEqual(len(invitations), 1)
        self.assertRegex(invitations[0], r'^wss://mock-xyz\.trycloudflare\.com/#[\w-]{22}$')

    async def test_three_diagnostic_guests(self):
        async with client.relay.listen(0, limit=1) as server:
            url = f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/'
            invitation = asyncio.get_running_loop().create_future()

            def printed(line, **kwargs):
                if line.startswith('TEST '):
                    invitation.set_result(line)

            self.output.side_effect = printed
            host = asyncio.create_task(client.test_host(url))
            try:
                link = await asyncio.wait_for(invitation, 3)
                with self.assertRaises(ValueError):
                    await client.test_guest(link.removeprefix('TEST '))
                async with asyncio.timeout(10):
                    await asyncio.gather(*(client.test_guest(link) for _ in range(3)))
                lines = [call.args[0] for call in self.output.call_args_list]
                for i in range(2, 5):
                    self.assertEqual(lines.count(f'PASS: P{i} подтвердил пять обменов с P1.'), 1)
                self.assertEqual(sum(line.startswith('PASS: 5') for line in lines), 3)
                self.assertEqual(self.game.page[:], bytes(client.PAGE.size))
            finally:
                host.cancel()
                await asyncio.gather(host, return_exceptions=True)

    async def test_smoke_checks_each_departure(self):
        reports = []

        def publish(slot, poses):
            mask = sum(1 << i for i, pose in enumerate(poses) if pose)
            self.game.state = (slot, mask, mask & ~1)
            if not reports or reports[-1] != mask:
                reports.append(mask)

        self.game.sample = lambda: [10., 20., 5., .25]
        self.game.publish = publish
        await smoke.check(self.game, 6, guests=3, hold=.1)
        self.assertEqual(reports[-5:], [15, 7, 3, 1, 0])

    async def test_smoke_does_not_equate_network_with_rendering(self):
        self.game.sample = lambda: [10., 20., 5., .25]
        with self.assertRaisesRegex(SystemExit, 'replica update'):
            await smoke.check(self.game, 5, guests=1, hold=.1)
