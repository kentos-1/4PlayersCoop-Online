"""Import the Windows Vodka 0.7.2 launch profile without changing its files.

Launch-option semantics follow skuza-oss/vodka v0.7.2:
launcher/src-tauri/src/process/environment.rs and config.rs.
"""
import configparser
import json
import os
from pathlib import Path
import shutil


def load(vodka):
    path = Path(os.environ.get('APPDATA', str(Path.home() / 'AppData/Roaming'))) / 'app.skuza.vodka/launcher-config.json'
    try:
        config = json.loads(path.read_text('utf-8-sig'))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise ValueError(f'Не удалось прочитать настройки Vodka: {path}') from exc
    if not isinstance(config, dict) or not isinstance(config.get('paths'), dict):
        raise ValueError(f'Некорректные настройки Vodka: {path}')
    exe = config['paths'].get('larpExe')
    if not isinstance(exe, str) or not exe or Path(exe).resolve() != vodka.resolve():
        return {}
    if not isinstance(config.get('launch', {}), dict):
        raise ValueError(f'Некорректные параметры запуска Vodka: {path}')
    return config


def directory(vodka, config, name, local):
    value = config.get('paths', {}).get(name + 'Dir')
    if value:
        if not isinstance(value, str) or not Path(value).is_absolute():
            raise ValueError(f'В настройках Vodka нужен абсолютный путь: {name}Dir')
        return Path(value)
    override = os.environ.get('LARP_' + name.upper() + '_DIR')
    if override:
        path = Path(override)
        return path if path.is_absolute() else (vodka.parent / path).resolve()
    portable = vodka.parent / name
    return portable if portable.is_dir() else local / 'larp' / name


def sync_settings(source, destination):
    """Refresh only runtime preferences; existing co-op saves stay in place."""
    for relative in ('settings.ini', '7952987A/settings.ini', '7952987A/menu_style.ini'):
        src, dst = source / relative, destination / relative
        if src.is_file() and src.resolve() != dst.resolve():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def apply(vodka, game, config, data, env):
    """Return CLI options and populate the child environment from saved settings."""
    options = config.get('launch', {})
    paths = config.get('paths', {})
    root = vodka.parent
    args = ['--console', options.get('console', 'series-s')]
    if args[1] not in ('series-s', 'series-x'):
        raise ValueError('Некорректная консоль в настройках Vodka.')
    for key, flag in [('streamBudget', '--stream-budget'), ('cardBudget', '--card-budget')]:
        value = options.get(key)
        if value is not None:
            if type(value) is not int or value <= 0:
                raise ValueError('Некорректный бюджет памяти Vodka: ' + key)
            args.extend((flag, str(value)))

    def runtime(folder, marker):
        return next((p for p in (root / folder, game.parent / 'bin' / folder)
                     if (p / marker).is_file()), root / folder)

    # Clear launcher-owned values, keeping unrelated diagnostic overrides.
    keys = (
        'RESOLUTION DLSS_PRESET DLSS_INT8 DLSS_INT8_DIR RT ULTRAWIDE '
        'SUBRENDER_WORKERS LAZY_PIPELINES PERF_OVERLAY HIDE_PIPELINE_BANNER '
        'GAME_LANGUAGE NO_TEARING VSYNC ASYNC_COMPUTE WEATHER_FIX DS_TRIGGERS '
        'DS_HAPTICS DS_TRIGGER_STRENGTH DS_LIGHTBAR MIP_BIAS KEPT_MIPS_MB '
        'DSTORAGE_CACHE_GB MFG_UNLOCKER XESS_FG OWNED MODS_DIR OVERLAY_THEME '
        'MNK_BINDINGS SHADER_REPLACE DLSS_PATH FSR_PATH XESS_PATH STREAMLINE_DIR'
    ).split()
    for key in keys:
        env.pop('LARP_' + key, None)

    env['LARP_SHADER_REPLACE'] = str(paths.get('shaderReplace') or root / 'shader-replace')
    for key, folder, marker in [
            ('DLSS_PATH', 'dlss', 'nvngx_dlss.dll'),
            ('FSR_PATH', 'fsr', 'amd_fidelityfx_loader_dx12.dll'),
            ('XESS_PATH', 'xess', 'libxess.dll'),
            ('STREAMLINE_DIR', 'streamline', 'sl.interposer.dll')]:
        env['LARP_' + key] = str(runtime(folder, marker))
    bindings = paths.get('bindings')
    choices = ([Path(bindings)] if isinstance(bindings, str) and bindings else [])
    choices += [game.parent / 'bindings.ini', data / 'bindings.ini', root / 'bindings.ini']
    if binding := next((p for p in choices if p.is_file()), None):
        env['LARP_MNK_BINDINGS'] = str(binding)

    # Runtime settings.ini owns all other picture options (DLSS, FPS, effects, etc.).
    for key, target, default in [
            ('resolution', 'RESOLUTION', 'default'),
            ('dlssPreset', 'DLSS_PRESET', 'default'),
            ('gameLanguage', 'GAME_LANGUAGE', 'auto'),
            ('dsLightbar', 'DS_LIGHTBAR', 'dynamic')]:
        value = options.get(key, default)
        if isinstance(value, str) and value and value != default:
            env['LARP_' + target] = value
    env['LARP_RT'] = 'hardware'  # 0.7.2 migrates the old "off" option.
    workers = options.get('subrenderWorkers', 8)
    if type(workers) is not int:
        raise ValueError('Некорректное число потоков Vodka.')
    env['LARP_SUBRENDER_WORKERS'] = str(max(5, min(8, workers)))
    for key, target in [('ultrawide', 'ULTRAWIDE'), ('lazyPipelines', 'LAZY_PIPELINES'),
                        ('perfOverlay', 'PERF_OVERLAY')]:
        env['LARP_' + target] = '1' if options.get(key, False) else '0'
    for key, target, enabled, value in [
            ('hidePipelineBanner', 'HIDE_PIPELINE_BANNER', True, '1'),
            ('allowTearing', 'NO_TEARING', False, '1'),
            ('vsync', 'VSYNC', True, '1'),
            ('asyncCompute', 'ASYNC_COMPUTE', False, '0'),
            ('weatherFix', 'WEATHER_FIX', True, '1'),
            ('gpuCrashDiagnostics', 'D3D12_DRED', True, '1'),
            ('dsTriggers', 'DS_TRIGGERS', False, '0'),
            ('dsHaptics', 'DS_HAPTICS', False, '0')]:
        if options.get(key, not enabled) is enabled:
            env['LARP_' + target] = value
    for key, target in [('mipBias', 'MIP_BIAS'), ('keptMipsMb', 'KEPT_MIPS_MB'),
                        ('dstorageCacheGb', 'DSTORAGE_CACHE_GB')]:
        if options.get(key) is not None:
            env['LARP_' + target] = str(options[key])
    strength = options.get('dsTriggerStrength', 'strong')
    if strength in ('strong', 'medium', 'weak', 'off'):
        env['LARP_DS_TRIGGER_STRENGTH'] = strength
    mode = options.get('dsInput', 'native' if options.get('dsPreferNative') else 'auto')
    if mode in ('native', 'sdl'):
        env['LARP_DUALSENSE'] = 'native' if mode == 'native' else 'auto'
        env['LARP_DS_SDL'] = '0' if mode == 'native' else '1'
    int8 = options.get('dlssInt8', 'off')
    if int8 != 'off':
        env['LARP_DLSS_INT8'] = str(int8)
        env['LARP_DLSS_INT8_DIR'] = str(runtime('dlss-int8', 'dlssg_sm86.dll'))
    owned = [code for key, code in [('ultimateEdition', '9PN4LLBR8RCH'),
                                    ('viceCityPack', '9PLVSSH8849X')] if options.get(key)]
    if owned:
        env['LARP_OWNED'] = ','.join(owned)
    if options.get('disableNativeMods'):
        env['LARP_NO_MODS'] = '1'
    elif paths.get('modsDir') and Path(paths['modsDir']).is_dir():
        env['LARP_MODS_DIR'] = paths['modsDir']

    settings = configparser.ConfigParser(interpolation=None, strict=False)
    settings.read(data / '7952987A/settings.ini', encoding='utf-8-sig')
    picture = settings['picture'] if settings.has_section('picture') else {}
    multiplier = {'2x': '2', '3x': '3', '4x': '4'}.get(picture.get('frame_generation'))
    if picture.get('frame_generator') == 'xess' and multiplier:
        env['LARP_XESS_FG'] = multiplier
    elif options.get('useMfgUnlocker', True):
        mfg = options.get('mfgUnlocker')
        candidates = [Path(mfg)] if mfg else [root / 'mfg/MFGUnlocker.dll',
                                             game.parent / 'bin/mfg/MFGUnlocker.dll']
        if Path(env['LARP_STREAMLINE_DIR'], 'sl.interposer.dll').is_file():
            if mfg and not candidates[0].is_file():
                raise ValueError('Не найден MFG Unlocker из настроек Vodka: ' + mfg)
            if dll := next((p for p in candidates if p.is_file()), None):
                env['LARP_MFG_UNLOCKER'] = str(dll)
    theme = config.get('theme', {})
    if isinstance(theme, dict):
        colors = theme.get('colors', {})
        env['LARP_OVERLAY_THEME'] = ';'.join(
            [str(theme.get('preset', 'ember'))] +
            [f'{k}={v}' for k, v in colors.items()])
    if options.get('skipIntro', True):
        args.extend(('--', '-skipToIIS'))
    return args
