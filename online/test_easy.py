import asyncio
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import easy
import relay
import transport


class Launcher(unittest.TestCase):
    def test_links(self):
        url = 'wss://test-1.trycloudflare.com/'
        code = 'a' * 22
        self.assertEqual(easy.invitation(' '+url+'#'+code+'\n'), (url, code))
        for bad in ['TEST '+url+'#'+code, url, url+'#bad', 'ws://localhost/#'+code]:
            with self.assertRaises(ValueError):
                easy.invitation(bad)

    def test_isolated_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, assets, base = [Path(tmp)/name for name in ('Vodka 1','assets','base')]
            (src/'data').mkdir(parents=True)
            (assets/'plugins').mkdir(parents=True)
            base.mkdir()
            (src/'vodka.exe').write_bytes(b'example')
            (src/'data/save').write_bytes(b'original')
            (assets/'plugins/coop_online.asi').write_bytes(b'mod')
            run = easy.prepare(src/'vodka.exe', assets, base)
            self.assertTrue((run/'plugins/coop_online.asi').is_file())
            self.assertFalse((src/'plugins').exists())
            self.assertEqual((base/'data/save').read_bytes(), b'original')
            (base/'data/save').write_bytes(b'new')
            self.assertEqual(run, easy.prepare(src/'vodka.exe', assets, base))
            self.assertEqual((base/'data/save').read_bytes(), b'new')
            self.assertEqual((src/'data/save').read_bytes(), b'original')

    def test_invalid_download(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(easy, 'urlopen', return_value=io.BytesIO(b'bad')):
            with self.assertRaises(ValueError):
                easy.cloudflare(Path(tmp))
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_guest_reconnect(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory/'source'
            source.mkdir()
            for name in (easy.VODKA, easy.GAME):
                (source/name).write_bytes(b'fake')
            assets = directory/'runtime'
            (assets/'plugins').mkdir(parents=True)
            (assets/'plugins/coop_online.asi').write_bytes(b'mod')
            with patch.object(easy, 'BASE', directory/'easy'), patch.object(easy, 'ASSETS', assets), \
                    patch.object(easy, 'launch', return_value=Mock(poll=lambda:None)) as launch:
                asyncio.run(self.guest_session(source))
                launch.assert_called_once()

    async def guest_session(self, source):
        root = easy.tk.Tk()
        root.withdraw()
        app = easy.App(root)
        app.fields[0].set(str(source/easy.GAME))
        app.fields[1].set(str(source/easy.VODKA))
        async with relay.listen(0, limit=1) as server:
            url = f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/'
            code = asyncio.get_running_loop().create_future()
            def status(line):
                if line.startswith('Invitation: '):
                    code.set_result(line.split()[-1])
            host = asyncio.create_task(transport.run(url, None, lambda:None, lambda *_:None, status))
            try:
                key = await asyncio.wait_for(code, 5)
                parse = easy.invitation
                app.link.set('wss://sample.trycloudflare.com/#'+key)
                with patch.object(easy, 'invitation', lambda s:(url, parse(s)[1])):
                    for _ in range(2):
                        app.start(False)
                        async with asyncio.timeout(8):
                            while app.busy and not app.state.get().startswith('P2'):
                                root.update()
                                await asyncio.sleep(.03)
                            self.assertTrue(app.busy, app.status.get())
                            app.leave.invoke()
                            while app.busy:
                                root.update()
                                await asyncio.sleep(.03)
            finally:
                app.stop.set()
                host.cancel()
                await asyncio.gather(host, return_exceptions=True)
                root.destroy()
