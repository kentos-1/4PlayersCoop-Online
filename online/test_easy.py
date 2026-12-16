import asyncio
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import easy
import relay
import transport


class Launcher(unittest.TestCase):
    def test_cache_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vodka = root/'Vodka/vodka.exe'
            portable = vodka.parent/'cache'
            portable.mkdir(parents=True)
            config = root/'app.skuza.vodka/launcher-config.json'
            config.parent.mkdir()
            custom = root/'prepared cache'
            with patch.dict(easy.os.environ, {'APPDATA': str(root), 'LARP_CACHE_DIR': ''}), \
                    patch.object(easy, 'LOCAL', root/'local'):
                self.assertEqual(easy.cache_path(vodka), portable)
                config.write_text(json.dumps({'paths': {
                    'larpExe': str(vodka), 'cacheDir': str(custom)}}), 'utf-8')
                self.assertEqual(easy.cache_path(vodka), custom)
                self.assertEqual(easy.cache_path(root/'other/vodka.exe'), root/'local/larp/cache')
                config.write_text('broken', 'utf-8')
                with self.assertRaises(ValueError):
                    easy.cache_path(vodka)
                config.unlink()
                with patch.dict(easy.os.environ, {'LARP_CACHE_DIR': str(custom)}):
                    self.assertEqual(easy.cache_path(vodka), custom)

    def test_launch_uses_prepared_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cache = base/'prepared cache'
            cache.mkdir()
            (cache/'shader').write_bytes(b'prepared')
            with patch.object(easy.subprocess, 'Popen') as popen:
                easy.launch(base/'runner', base/'game'/easy.GAME, base, cache)
            self.assertEqual(popen.call_args.kwargs['env']['LARP_CACHE_DIR'], str(cache))
            self.assertEqual((cache/'shader').read_bytes(), b'prepared')
            self.assertFalse((base/'cache').exists())

    def test_vodka_version(self):
        vodka = Path('C:/Vodka 0.7.2/vodka.exe')
        for output, code, accepted in [
                (b'log\nvodka 0.7.2\r\n', 0, True),
                (b'\x1b[32mvodka 0.7.2\x1b[0m\n', 0, True),
                (b'vodka 0.7.5\n', 0, False),
                (b'vodka 0.7.20\n', 0, False),
                (b'unknown', 0, False),
                (b'vodka 0.7.2\n', 1, False)]:
            with self.subTest(output=output, code=code), patch.object(
                    easy.subprocess, 'run', return_value=Mock(
                        stdout=output, stderr=b'', returncode=code)):
                if accepted:
                    easy.check_vodka(vodka)
                else:
                    with self.assertRaises(ValueError):
                        easy.check_vodka(vodka)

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
            self.assertFalse((base/'data').exists())
            self.assertEqual(run, easy.prepare(src/'vodka.exe', assets, base))
            self.assertEqual((src/'data/save').read_bytes(), b'original')

    def test_invalid_download(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(easy, 'urlopen', return_value=io.BytesIO(b'bad')):
            with self.assertRaises(ValueError):
                easy.cloudflare(Path(tmp))
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_standalone_host_uses_separate_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source, assets = directory/'source', directory/'runtime'
            saved = source/'data'/easy.saves.SAVE_DIR/'player/slot/0'
            saved.parent.mkdir(parents=True)
            saved.write_bytes(b'original')
            for name in (easy.VODKA, easy.GAME):
                (source/name).write_bytes(b'fake')
            (assets/'plugins').mkdir(parents=True)
            (assets/'plugins/coop_online.asi').write_bytes(b'mod')
            with patch.object(easy, 'BASE', directory/'easy'), patch.object(easy, 'ASSETS', assets), \
                    patch.object(easy, 'check_vodka'), patch.object(easy, 'cloudflare') as cloudflare, \
                    patch.object(easy, 'ensure_assets', return_value=assets), \
                    patch.object(easy, 'launch', return_value=Mock(poll=lambda: None)) as launch:
                (directory/'easy').mkdir()
                (directory/'easy/ui.json').write_text(json.dumps({'language': 'ru'}), 'utf-8')
                root = easy.tk.Tk()
                root.withdraw()
                try:
                    app = easy.App(root)
                    for var, name in zip(app.fields, (easy.GAME, easy.VODKA)):
                        var.set(str(source/name))
                    app.worker([source/easy.GAME, source/easy.VODKA], None, True)
                    app.drain()
                    self.assertIn('профиле хоста', app.status.get())
                    self.assertEqual(app.running_role, 'host')
                    self.assertIn('host-profiles', launch.call_args.args[-1].parts)
                    self.assertEqual(app.room_bundle, easy.saves.snapshot(source/'data'))
                    app.play.invoke()
                    self.assertIn('уже запущена', app.status.get())
                    app.link.set('wss://sample.trycloudflare.com/#'+'a'*22)
                    app.start(False)
                    self.assertIn('закрой игру', app.status.get())
                    cloudflare.assert_not_called()
                    launch.assert_called_once()
                    self.assertEqual(saved.read_bytes(), b'original')
                finally:
                    root.destroy()

    def test_guest_reconnect(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory/'source'
            source.mkdir()
            saved = source/'data'/easy.saves.SAVE_DIR/'player/slot/0'
            saved.parent.mkdir(parents=True)
            saved.write_bytes(b'host save')
            for name in (easy.VODKA, easy.GAME):
                (source/name).write_bytes(b'fake')
            assets = directory/'runtime'
            (assets/'plugins').mkdir(parents=True)
            (assets/'plugins/coop_online.asi').write_bytes(b'mod')
            with patch.object(easy, 'BASE', directory/'easy'), patch.object(easy, 'ASSETS', assets), \
                    patch.object(easy, 'check_vodka') as version, \
                    patch.object(easy, 'cloudflare') as cloudflare, \
                    patch.object(easy, 'ensure_assets', return_value=assets), \
                    patch.object(easy, 'launch', return_value=Mock(poll=lambda:None)) as launch:
                asyncio.run(self.guest_session(source))
                launch.assert_called_once()
                profile = launch.call_args.args[-1]
                self.assertIn('guest-profiles', profile.parts)
                self.assertEqual((profile/easy.saves.SAVE_DIR/'player/slot/0').read_bytes(), b'host save')
                version.assert_called_once()
                cloudflare.assert_not_called()

    async def guest_session(self, source):
        easy.BASE.mkdir(parents=True, exist_ok=True)
        (easy.BASE/'ui.json').write_text(json.dumps({'language': 'ru'}), 'utf-8')
        root = easy.tk.Tk()
        root.withdraw()
        app = easy.App(root)
        app.fields[0].set(str(source/easy.GAME))
        app.fields[1].set(str(source/easy.VODKA))
        bundle = easy.saves.snapshot(source/'data')
        async with relay.listen(0, limit=1, save_bundle=bundle) as server:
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
                    async def changed_save(*args, **kwargs):
                        return bundle + b'changed'
                    with patch.object(easy.saves, 'download', changed_save):
                        app.start(False)
                        async with asyncio.timeout(8):
                            while app.busy:
                                root.update()
                                await asyncio.sleep(.03)
                        self.assertIn('другое сохранение', app.status.get())
            finally:
                app.stop.set()
                host.cancel()
                await asyncio.gather(host, return_exceptions=True)
                root.destroy()
