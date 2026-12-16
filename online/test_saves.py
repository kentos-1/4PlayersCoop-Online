import asyncio
import io
from pathlib import Path
import tempfile
import unittest
import zipfile

from websockets.asyncio.server import serve

import relay
import saves
import transport


def savedata(root, content=b'story progress'):
    path = root / saves.SAVE_DIR / '0009000000000001/slot~123/v1/0'
    path.parent.mkdir(parents=True)
    path.write_bytes(content)
    return path


class SaveProfiles(unittest.TestCase):
    def test_isolated_host_and_guest_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = savedata(root/'vodka')
            host = saves.host_profile(root/'vodka', root/'coop')
            relative = original.relative_to(root/'vodka')
            self.assertEqual((host/relative).read_bytes(), original.read_bytes())
            (host/relative).write_bytes(b'co-op progress')
            self.assertEqual(saves.host_profile(root/'vodka', root/'coop'), host)
            self.assertEqual((host/relative).read_bytes(), b'co-op progress')
            self.assertEqual(original.read_bytes(), b'story progress')
            blob = saves.snapshot(host)
            self.assertEqual(blob, saves.snapshot(host))
            guest = root/'guest/data'
            saves.install(blob, guest)
            self.assertEqual((guest/relative).read_bytes(), b'co-op progress')
            (guest/relative).write_bytes(b'guest changes')
            with self.assertRaises(ValueError):
                saves.install(blob, guest)
            self.assertEqual((guest/relative).read_bytes(), b'guest changes')
            self.assertEqual((host/relative).read_bytes(), b'co-op progress')

    def test_rejects_bad_archives_without_publishing_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('../outside', '/absolute', 'C:/outside', 'x\\outside',
                         'folder/CON.txt', 'folder/file.', 'a/../b'):
                with self.subTest(name=name):
                    blob = io.BytesIO()
                    with zipfile.ZipFile(blob, 'w') as archive:
                        archive.writestr(name, b'bad')
                    payload = blob.getvalue()
                    if '\\' in name:
                        # ZipFile normalizes separators when writing on Windows.
                        payload = payload.replace(name.replace('\\', '/').encode(), name.encode())
                    with self.assertRaises(ValueError):
                        saves.install(payload, root/'data')
                    self.assertFalse((root/'data').exists())
            for compression, names in [
                    (zipfile.ZIP_DEFLATED, ['file']),
                    (zipfile.ZIP_STORED, ['file', 'FILE'])]:
                blob = io.BytesIO()
                with zipfile.ZipFile(blob, 'w', compression=compression) as archive:
                    for name in names:
                        archive.writestr(name, b'bad')
                with self.assertRaises(ValueError):
                    saves.install(blob.getvalue(), root/'data')
            self.assertEqual(list(root.iterdir()), [])


class SaveTransfer(unittest.IsolatedAsyncioTestCase):
    async def test_three_guests_download_without_taking_pose_slots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            savedata(root)
            blob = saves.snapshot(root)
            async with relay.listen(0, limit=1, save_bundle=blob) as server:
                url = f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/'
                invitation = asyncio.get_running_loop().create_future()
                def status(text):
                    if text.startswith('Invitation: '):
                        invitation.set_result(text.split()[-1])
                host = asyncio.create_task(transport.run(url, None, lambda: None, lambda *_: None, status))
                try:
                    code = await asyncio.wait_for(invitation, 3)
                    results = await asyncio.gather(*(saves.download(url, code) for _ in range(3)))
                    self.assertEqual(results, [blob] * 3)
                    self.assertFalse(host.done())
                    connected = asyncio.Event()
                    guest = asyncio.create_task(transport.run(
                        url, code, lambda: None, lambda *_: connected.set(), lambda _: None))
                    try:
                        await asyncio.wait_for(connected.wait(), 3)
                        self.assertFalse(guest.done())
                    finally:
                        guest.cancel()
                        await asyncio.gather(guest, return_exceptions=True)
                    with self.assertRaisesRegex(ConnectionError, 'Room not found'):
                        await saves.download(url, 'x' * 22)
                finally:
                    host.cancel()
                    await asyncio.gather(host, return_exceptions=True)

    async def test_corrupt_and_truncated_downloads_fail(self):
        for body in (b'bad', None):
            async def handler(ws):
                await transport.receive(ws)
                await transport.send(ws, 1, {
                    'format': saves.FORMAT, 'size': 3, 'sha256': saves.digest(b'yes')})
                if body is not None:
                    await ws.send(body)
                await ws.close()
            async with serve(handler, '127.0.0.1', 0) as server:
                url = f'ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/'
                with self.assertRaises((ValueError, ConnectionError)):
                    await saves.download(url, 'x' * 22)
