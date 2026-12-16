import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import easy
import vodka_settings as settings


class VodkaProfile(unittest.TestCase):
    def test_reload_profile_and_settings_without_overwriting_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vodka = root/'Vodka/vodka.exe'
            game = root/'Game/game_scarlett_master.exe'
            source = root/'custom data'
            cache = root/'prepared cache'
            base = root/'coop'
            (source/'7952987A').mkdir(parents=True)
            (base/'data/7952987A/saves').mkdir(parents=True)
            save = base/'data/7952987A/saves/progress'
            save.write_bytes(b'co-op progress')
            ini = source/'7952987A/settings.ini'
            ini.write_text('[picture]\nframe_rate=60\nframe_generation=off\n', 'utf-8')
            config_file = root/'app.skuza.vodka/launcher-config.json'
            config_file.parent.mkdir()
            profile = {'paths': {'larpExe': str(vodka), 'cacheDir': str(cache),
                                 'dataDir': str(source)},
                       'launch': {'console': 'series-x', 'resolution': '2560x1440',
                                  'streamBudget': 2500, 'skipIntro': False,
                                  'lazyPipelines': True, 'dsTriggers': False}}
            config_file.write_text(json.dumps(profile), 'utf-8-sig')
            with patch.dict(os.environ, {'APPDATA': str(root)}), \
                    patch.object(easy.subprocess, 'Popen') as popen:
                easy.launch(root/'runner', game, base, easy.cache_path(vodka), vodka)
                args = popen.call_args.args[0]
                env = popen.call_args.kwargs['env']
                self.assertEqual(args[args.index('--console') + 1], 'series-x')
                self.assertEqual(args[args.index('--stream-budget') + 1], '2500')
                self.assertNotIn('-skipToIIS', args)
                self.assertEqual(env['LARP_CACHE_DIR'], str(cache))
                self.assertEqual(env['LARP_DATA_DIR'], str(base/'data'))
                self.assertEqual(env['LARP_RESOLUTION'], '2560x1440')
                self.assertEqual(env['LARP_LAZY_PIPELINES'], '1')
                self.assertEqual(env['LARP_DS_TRIGGERS'], '0')
                self.assertEqual((base/'data/7952987A/settings.ini').read_bytes(), ini.read_bytes())
                ini.write_text('[picture]\nframe_rate=30\n', 'utf-8')
                profile['launch']['resolution'] = '1920x1080'
                config_file.write_text(json.dumps(profile), 'utf-8')
                easy.launch(root/'runner', game, base, easy.cache_path(vodka), vodka)
                self.assertEqual(popen.call_args.kwargs['env']['LARP_RESOLUTION'], '1920x1080')
                self.assertEqual((base/'data/7952987A/settings.ini').read_bytes(), ini.read_bytes())
                self.assertEqual(save.read_bytes(), b'co-op progress')
                self.assertEqual(json.loads(config_file.read_text('utf-8')), profile)

    def test_uses_original_runtime_libraries_and_bindings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vodka, game = root/'vodka.exe', root/'game/game.exe'
            for name in ('streamline/sl.interposer.dll', 'mfg/MFGUnlocker.dll',
                         'game/bin/fsr/amd_fidelityfx_loader_dx12.dll', 'custom.ini'):
                file = root/name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b'test')
            env = {'LARP_RESOLUTION': 'stale', 'LARP_VSYNC': '1',
                   'LARP_PERF_OVERLAY': '1', 'LARP_CUSTOM_DIAGNOSTIC': 'keep'}
            settings.apply(vodka, game, {'paths': {'bindings': str(root/'custom.ini')}},
                           root/'data', env)
            self.assertNotIn('LARP_RESOLUTION', env)
            self.assertNotIn('LARP_VSYNC', env)
            self.assertEqual(env['LARP_PERF_OVERLAY'], '0')
            self.assertEqual(env['LARP_CUSTOM_DIAGNOSTIC'], 'keep')
            self.assertEqual(env['LARP_MNK_BINDINGS'], str(root/'custom.ini'))
            self.assertEqual(env['LARP_FSR_PATH'], str(root/'game/bin/fsr'))
            self.assertEqual(env['LARP_MFG_UNLOCKER'], str(root/'mfg/MFGUnlocker.dll'))

    def test_foreign_profile_is_not_imported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root/'app.skuza.vodka/launcher-config.json'
            file.parent.mkdir()
            file.write_text(json.dumps({'paths': {'larpExe': str(root/'other/vodka.exe')},
                                        'launch': {'console': 'series-x'}}), 'utf-8')
            with patch.dict(os.environ, {'APPDATA': str(root)}):
                self.assertEqual(settings.load(root/'selected/vodka.exe'), {})
