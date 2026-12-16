import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

import deps


def archive(entries):
    blob = io.BytesIO()
    with zipfile.ZipFile(blob, 'w') as z:
        for name, content in entries.items():
            z.writestr(name, content)
    return blob.getvalue()


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


class Dependencies(unittest.TestCase):
    def test_ensure_assets_downloads_vise_and_mod(self):
        vise = archive({
            'VISE-Runner-Bundle-0.6.0-windows-x64/xinput1_4.dll': b'x',
            'VISE-Runner-Bundle-0.6.0-windows-x64/vise_core.dll': b'c',
            'VISE-Runner-Bundle-0.6.0-windows-x64/vise.ini': b'i',
            'VISE-Runner-Bundle-0.6.0-windows-x64/profiles/1.0.2.1.json': b'p',
            'VISE-Runner-Bundle-0.6.0-windows-x64/profiles/natives.1.0.2.1.json': b'n',
            'VISE-Runner-Bundle-0.6.0-windows-x64/licenses/VISE.txt': b'l',
            'VISE-Runner-Bundle-0.6.0-windows-x64/extra.txt': b'e',
        })
        coop = archive({'CoopOnline/plugins/coop_online.asi': b'asi'})
        responses = {deps.VISE_URL: vise, deps.COOP_URL: coop}
        opener = Mock(side_effect=lambda url, timeout=60: io.BytesIO(responses[url]))
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with patch.object(deps, 'VISE_HASH', sha(vise)), \
                    patch.object(deps, 'COOP_HASH', sha(coop)):
                runtime = deps.ensure_assets(base, base/'missing', opener=opener,
                                             local_asi=base/'missing.asi')
                self.assertEqual(runtime, base/'runtime')
                self.assertTrue(deps.assets_ready(runtime))
                self.assertEqual((runtime/'VISE-LICENSE.txt').read_bytes(), b'l')
                self.assertFalse((runtime/'extra.txt').exists())
                self.assertEqual(opener.call_count, 2)
                self.assertEqual(deps.ensure_assets(base, base/'missing', opener=opener,
                                                   local_asi=base/'missing.asi'), runtime)
                self.assertEqual(opener.call_count, 2)

    def test_ensure_assets_rejects_bad_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with self.assertRaises(ValueError):
                deps.ensure_assets(base, base/'missing', opener=Mock(return_value=io.BytesIO(b'bad')))
            self.assertFalse(deps.assets_ready(base/'runtime'))

    def test_cloudflare_download_and_reuse(self):
        blob = b'cloudflared'
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            opener = Mock(return_value=io.BytesIO(blob))
            with patch.object(deps, 'CF_HASH', sha(blob)):
                exe = deps.cloudflare(base, opener=opener)
                self.assertEqual(exe.read_bytes(), blob)
                self.assertEqual(deps.cloudflare(base, opener=opener), exe)
                self.assertEqual(opener.call_count, 1)

    def test_extract_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'bad.zip'
            path.write_bytes(archive({'../evil': b'bad'}))
            with self.assertRaises(ValueError):
                deps.extract(path, Path(tmp)/'out')
