"""Immutable room-start saves, transferred separately from pose traffic."""
import asyncio
import hashlib
import io
from pathlib import Path, PurePosixPath
import re
import tempfile
from urllib.parse import urlsplit, urlunsplit
import zipfile

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

import transport

SAVE_DIR = Path('7952987A/saves')
MAX_BYTES = 64 * 1024 * 1024
MAX_FILES = 4096
CHUNK = 64 * 1024
FORMAT = 'coop-save-1'


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def safe_name(name):
    parts = PurePosixPath(name).parts
    if not parts or '/'.join(parts) != name or len(name) > 400:
        raise ValueError('Некорректный путь в сохранении')
    for part in parts:
        if (not re.fullmatch(r'[A-Za-z0-9_~.-]+', part) or part in ('.', '..')
                or part.endswith('.') or
                re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])', part.split('.')[0])):
            raise ValueError('Некорректный путь в сохранении')
    return parts


def snapshot(data):
    root = data / SAVE_DIR
    files = sorted(p for p in root.rglob('*') if p.is_file())
    if not files:
        raise ValueError('Нет сохранений хоста. Сначала сохрани игру в Vodka.')
    if len(files) > MAX_FILES:
        raise ValueError('Слишком много файлов сохранений')
    before = [(p.stat().st_size, p.stat().st_mtime_ns) for p in files]
    if sum(size for size, _ in before) > MAX_BYTES:
        raise ValueError('Сохранения превышают 64 МБ')
    result = io.BytesIO()
    with zipfile.ZipFile(result, 'w', compression=zipfile.ZIP_STORED) as archive:
        for path, (size, _) in zip(files, before):
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError('Ссылка за пределы папки сохранений')
            name = path.relative_to(root).as_posix()
            safe_name(name)
            with path.open('rb') as file:
                content = file.read(size + 1)
            if len(content) != size:
                raise ValueError('Сохранения меняются. Закончи сохранение и повтори запуск.')
            # Fixed metadata gives identical content the same room-start identity.
            archive.writestr(zipfile.ZipInfo(name), content)
            if result.tell() > MAX_BYTES:
                raise ValueError('Архив сохранений превышает 64 МБ')
    after = [(p.stat().st_size, p.stat().st_mtime_ns) for p in files]
    if before != after or files != sorted(p for p in root.rglob('*') if p.is_file()):
        raise ValueError('Сохранения меняются. Закончи сохранение и повтори запуск.')
    blob = result.getvalue()
    if len(blob) > MAX_BYTES:
        raise ValueError('Архив сохранений превышает 64 МБ')
    return blob


def unpack(blob, destination):
    """Extract into a new staging directory only; never merge with an old save."""
    if not 0 < len(blob) <= MAX_BYTES:
        raise ValueError('Недопустимый размер сохранения')
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        entries = archive.infolist()
        if not 0 < len(entries) <= MAX_FILES:
            raise ValueError('Недопустимое число файлов сохранений')
        seen, total = set(), 0
        for entry in entries:
            if entry.orig_filename != entry.filename:
                raise ValueError('Некорректное имя файла в архиве')
            safe_name(entry.filename)
            key = entry.filename.lower()
            if key in seen or entry.compress_type != zipfile.ZIP_STORED or entry.flag_bits & 1:
                raise ValueError('Недопустимый архив сохранений')
            seen.add(key)
            total += entry.file_size
            if total > MAX_BYTES or entry.file_size != entry.compress_size:
                raise ValueError('Сохранения превышают допустимый размер')
        for entry in entries:
            path = destination.joinpath(*safe_name(entry.filename))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as out:
                out.write(archive.read(entry))


def install(blob, profile):
    """Publish a complete new data profile atomically. Existing profiles are never replaced."""
    profile.parent.mkdir(parents=True, exist_ok=True)
    if profile.exists():
        raise ValueError('Профиль сохранений уже существует')
    with tempfile.TemporaryDirectory(dir=profile.parent) as tmp:
        stage = Path(tmp) / 'data'
        unpack(blob, stage / SAVE_DIR)
        stage.rename(profile)
    return profile


def host_profile(source, base):
    key = hashlib.sha256(str(source.resolve()).lower().encode('utf-8')).hexdigest()[:16]
    profile = base / 'host-profiles' / key / 'data'
    if not profile.exists():
        install(snapshot(source), profile)
    return profile


async def serve(ws, blob):
    await transport.send(ws, 1, {'format': FORMAT, 'size': len(blob), 'sha256': digest(blob)})
    for offset in range(0, len(blob), CHUNK):
        async with asyncio.timeout(10):
            await ws.send(blob[offset:offset + CHUNK])
    await ws.close()


async def download(url, code, progress=lambda *_: None):
    host, port = transport.endpoint(url)
    if not isinstance(code, str) or not transport.INVITE.fullmatch(code):
        raise ValueError('Некорректное приглашение')
    parts = urlsplit(url)
    url = urlunsplit(parts._replace(path=parts.path.rstrip('/') + '/save'))
    options = dict(transport.OPTIONS, max_size=CHUNK, max_queue=2)
    try:
        async with asyncio.timeout(120):
            async with connect(url, host=host, port=port, proxy=None, **options) as ws:
                await transport.send(ws, transport.VERSION, code)
                version, manifest = await transport.receive(ws)
                if version != 1 or not isinstance(manifest, dict) or manifest.get('format') != FORMAT:
                    raise ValueError('Хост не поддерживает передачу сохранений')
                size, expected = manifest.get('size'), manifest.get('sha256')
                if (type(size) is not int or not 0 < size <= MAX_BYTES or
                        not isinstance(expected, str) or not re.fullmatch('[a-f0-9]{64}', expected)):
                    raise ValueError('Некорректное описание сохранения')
                data = bytearray()
                while len(data) < size:
                    async with asyncio.timeout(10):
                        chunk = await ws.recv()
                    if not isinstance(chunk, bytes) or not chunk or len(data) + len(chunk) > size:
                        raise ValueError('Повреждённая передача сохранения')
                    data.extend(chunk)
                    progress(len(data), size)
                blob = bytes(data)
                if digest(blob) != expected:
                    raise ValueError('Контрольная сумма сохранения не совпала')
                return blob
    except ConnectionClosed as exc:
        code = exc.rcvd.code if exc.rcvd else None
        raise ConnectionError(transport.ERRORS.get(code, 'Передача сохранения прервана')) from None
