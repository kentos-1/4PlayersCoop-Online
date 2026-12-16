"""Automatic dependency downloads for CoopEasy and CoopOnline."""
import hashlib
from pathlib import Path, PurePosixPath
import shutil
import tempfile
from urllib.request import urlopen
import zipfile

VISE_URL = 'https://github.com/letilav0/VISE/releases/download/v0.6.0/VISE-Runner-Bundle-0.6.0-windows-x64.zip'
VISE_HASH = 'b4ca6e45c62f8eab523cbfc78bdc386831e7e908ee271f745964c14f002515ae'
COOP_URL = 'https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopOnline.zip'
COOP_HASH = 'c8b628f8306f2f199eefa17f9d639aa87e185cfb1da6f336b22774a0c94d8567'
CF_URL = 'https://github.com/cloudflare/cloudflared/releases/download/2026.12.0/cloudflared-windows-amd64.exe'
CF_HASH = 'd0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba'
ASSET_FILES = ('vise_core.dll', 'xinput1_4.dll', 'vise.ini', 'profiles/1.0.2.1.json',
               'profiles/natives.1.0.2.1.json', 'plugins/coop_online.asi')


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def download(url, expected, target, *, opener=urlopen, mismatch='Не совпала контрольная сумма. Установка отменена.'):
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        part = Path(tmp) / 'download'
        with opener(url, timeout=60) as response, part.open('wb') as out:
            shutil.copyfileobj(response, out)
        if digest(part) != expected.lower():
            raise ValueError(mismatch)
        part.replace(target)
    return target


def extract(archive, destination, *, strip=0, only=None):
    destination = Path(destination)
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            parts = PurePosixPath(info.filename).parts
            if (not parts or any(p in ('', '.', '..') for p in parts)
                    or info.filename.startswith('/') or ':' in parts[0]):
                raise ValueError('Некорректный путь в архиве')
            if strip:
                if len(parts) <= strip:
                    continue
                parts = parts[strip:]
            name = '/'.join(parts)
            if only is not None and name not in only:
                continue
            target = destination.joinpath(*parts)
            if not target.resolve().is_relative_to(destination.resolve()):
                raise ValueError('Некорректный путь в архиве')
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, target.open('wb') as dst:
                shutil.copyfileobj(src, dst)


def cloudflare(base, *, opener=urlopen, progress=None):
    exe = Path(base) / 'cloudflared-2026.12.0.exe'
    if exe.is_file() and digest(exe) == CF_HASH:
        return exe
    if progress:
        progress('Скачивание cloudflared…')
    return download(CF_URL, CF_HASH, exe, opener=opener,
                    mismatch='Не совпала контрольная сумма cloudflared. Запуск отменён.')


def assets_ready(folder):
    folder = Path(folder)
    return all((folder / name).is_file() for name in ASSET_FILES)


def ensure_assets(base, assets, *, opener=urlopen, progress=None, local_asi=None):
    base = Path(base)
    if assets_ready(assets):
        return Path(assets)
    runtime = base / 'runtime'
    if assets_ready(runtime):
        return runtime
    runtime.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        if not all((runtime / name).is_file() for name in ASSET_FILES if name != 'plugins/coop_online.asi'):
            if progress:
                progress('Скачивание VISE 0.6.0…')
            archive = Path(tmp) / 'vise.zip'
            download(VISE_URL, VISE_HASH, archive, opener=opener,
                     mismatch='Не совпала контрольная сумма VISE 0.6.0. Установка отменена.')
            stage = Path(tmp) / 'vise'
            extract(archive, stage, strip=1, only={
                'xinput1_4.dll', 'vise_core.dll', 'vise.ini',
                'profiles/1.0.2.1.json', 'profiles/natives.1.0.2.1.json',
                'licenses/VISE.txt'})
            for name in ('xinput1_4.dll', 'vise_core.dll', 'vise.ini',
                         'profiles/1.0.2.1.json', 'profiles/natives.1.0.2.1.json'):
                target = runtime / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(stage / name, target)
            license_file = stage / 'licenses/VISE.txt'
            if license_file.is_file():
                shutil.copy2(license_file, runtime / 'VISE-LICENSE.txt')
        asi = runtime / 'plugins/coop_online.asi'
        if not asi.is_file():
            local = (Path(local_asi) if local_asi else
                     Path(__file__).resolve().parent.parent / 'probe/build/net/Release/coop_online.asi')
            if local.is_file():
                asi.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(local, asi)
            else:
                if progress:
                    progress('Скачивание мода…')
                archive = Path(tmp) / 'coop.zip'
                download(COOP_URL, COOP_HASH, archive, opener=opener,
                         mismatch='Не совпала контрольная сумма мода. Установка отменена.')
                stage = Path(tmp) / 'coop'
                extract(archive, stage, strip=1, only={'plugins/coop_online.asi'})
                if not (stage / 'plugins/coop_online.asi').is_file():
                    raise ValueError('Не найден coop_online.asi в архиве мода')
                asi.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(stage / 'plugins/coop_online.asi', asi)
    if progress:
        progress('VISE и мод установлены автоматически.')
    return runtime
