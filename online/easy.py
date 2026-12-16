"""Single-file Windows UI. Only the user's private runtime is modified."""
import asyncio
import ctypes
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from urllib.request import urlopen

import client
import i18n
import transport
import vodka_settings
import saves
import uuid
import launcher_ui

LOCAL = Path(os.environ['LOCALAPPDATA'])
BASE = LOCAL / '4PlayersCoop' / 'Easy'
ASSETS = Path(__file__).parent / 'runtime'
GAME = 'game_scarlett_master.exe'
VODKA = 'vodka.exe'
VODKA_VERSION = '0.7.2'
CF_HASH = 'd0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba'
CF_URL = 'https://github.com/cloudflare/cloudflared/releases/download/2026.12.0/cloudflared-windows-amd64.exe'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def cloudflare(base):
    exe = base / 'cloudflared-2026.12.0.exe'
    if exe.is_file() and digest(exe) == CF_HASH:
        return exe
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        part = Path(tmp) / 'download'
        with urlopen(CF_URL, timeout=25) as response, part.open('wb') as out:
            shutil.copyfileobj(response, out)
        if digest(part) != CF_HASH:
            raise ValueError('Не совпала контрольная сумма cloudflared. Запуск отменён.')
        part.replace(exe)
    return exe


def invitation(text):
    url, _, code = text.strip().partition('#')
    if not re.fullmatch(r'wss://[a-z0-9-]+\.trycloudflare\.com/', url) or not transport.INVITE.fullmatch(code):
        raise ValueError('Вставь всю ссылку от хоста, включая # и код после него.')
    return url, code


def paths():
    desktop = Path.home() / 'Desktop'
    try:
        saved = json.loads((BASE / 'paths.json').read_text('utf-8'))
        if isinstance(saved, list) and len(saved) == 2 and all(isinstance(p, str) for p in saved):
            return saved
    except (OSError, ValueError):
        pass
    choices = [desktop / 'americas' / GAME, desktop / 'vodka-0.7.2' / VODKA,
               *sorted(desktop.glob('vodka*/vodka.exe')), LOCAL / 'VODKA' / VODKA]
    return [next((str(p) for p in choices if p.name.lower() == n and p.is_file()), '') for n in (GAME, VODKA)]


def check_vodka(vodka):
    result = subprocess.run([str(vodka), '--version'], cwd=vodka.parent,
                            capture_output=True, timeout=10,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    output = (result.stdout + result.stderr).decode('utf-8', errors='replace')
    output = re.sub(r'\x1b\[[0-9;]*m', '', output)
    match = re.search(r'(?im)^\s*vodka\s+(\d+\.\d+\.\d+)\s*$', output)
    if result.returncode or not match:
        raise ValueError('Не удалось определить версию Vodka. Выбери vodka.exe из версии ' + VODKA_VERSION)
    if match[1] != VODKA_VERSION:
        raise ValueError(f'Выбрана Vodka {match[1]}. Нужна {VODKA_VERSION}: укажи её vodka.exe.')


def cache_path(vodka):
    """Use the selected installation's launcher cache, including custom paths."""
    return vodka_settings.directory(vodka, vodka_settings.load(vodka), 'cache', LOCAL)


def prepare(vodka, assets, base):
    src = vodka.parent.resolve()
    if src.is_relative_to(base.resolve()) or base.resolve().is_relative_to(src):
        raise ValueError('Выбери исходную папку Vodka, не копию Coop.')
    run = base / ('vodka-' + digest(vodka)[:16] + '-' + digest(assets / 'plugins/coop_online.asi')[:12])
    if not run.exists():
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            stage = Path(tmp) / 'runner'
            shutil.copytree(assets, stage)
            for name in (VODKA, 'SDL3.dll', 'bindings.ini', 'D3D12', 'shader-replace', 'dlss', 'streamline'):
                item = src / name
                if item.is_dir():
                    shutil.copytree(item, stage / name)
                elif item.is_file():
                    shutil.copy2(item, stage / name)
            stage.rename(run)
    return run


def launch(run, game, base, cache, vodka=None, data=None):
    vodka = vodka or run / VODKA
    data = data or base / 'data'
    config = vodka_settings.load(vodka)
    source_data = vodka_settings.directory(vodka, config, 'data', LOCAL)
    vodka_settings.sync_settings(source_data, data)
    cache.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, LARP_GAME_DIR=str(game.parent), LARP_CACHE_DIR=str(cache),
               LARP_DATA_DIR=str(data), PYINSTALLER_RESET_ENVIRONMENT='1')
    options = vodka_settings.apply(vodka, game, config, source_data, env)
    with (base / 'vodka.log').open('wb') as log:
        return subprocess.Popen([str(run / VODKA), 'run', str(game), '--execute',
                                 '--unimplemented', 'zero', *options], cwd=run, env=env,
                                stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)


class App:
    def __init__(self, root):
        self.root = root
        self.proc = None
        self.running_role = None
        self.room_bundle = None
        self.running_files = None
        self.language = i18n.load_language(BASE)
        self.events = queue.SimpleQueue()
        self.stop = threading.Event()
        self.busy = self.closing = False
        root.protocol('WM_DELETE_WINDOW', self.close)
        launcher_ui.build(self, paths(), VODKA_VERSION)
        root.after(100, self.drain)

    def tr(self, text):
        return i18n.translate(text, self.language)

    def show_settings(self):
        launcher_ui.settings_dialog(self, BASE, (GAME, VODKA), VODKA_VERSION)

    def paste(self):
        try:
            self.link.set(self.root.clipboard_get().strip())
        except tk.TclError:
            self.status.set('Сначала скопируй приглашение из сообщения хоста.')

    def copy_link(self):
        self.root.clipboard_clear()
        self.root.clipboard_append(self.link.get())
        self.status.set('Ссылка скопирована. Отправь её друзьям лично.')

    def start(self, host):
        if self.busy or self.closing:
            return
        files = [Path(v.get().strip().strip('"')).resolve() for v in self.fields]
        for path, name in zip(files, (GAME, VODKA)):
            if path.name.lower() != name or not path.is_file():
                self.status.set('Открой настройки и укажи ' + name)
                self.show_settings()
                return
        try:
            join = invitation(self.link.get()) if host is False else None
        except ValueError as exc:
            self.status.set(str(exc))
            return
        if self.proc and self.proc.poll() is None and files != self.running_files:
            self.status.set('Для смены путей сначала закрой запущенную игру.')
            return
        if host is None and self.proc and self.proc.poll() is None:
            self.status.set('Игра уже запущена. Создай комнату или подключись по приглашению.')
            return
        if self.proc and self.proc.poll() is None:
            if host is False and self.running_role != 'guest':
                self.status.set('Для загрузки сохранения хоста закрой игру, затем нажми «Подключиться».')
                return
            if host is True and self.running_role == 'guest':
                self.status.set('Закрой гостевую игру перед созданием своей комнаты.')
                return
        if host:
            self.link.set('')
        self.state.set('')
        self.stop.clear()
        self.busy = True
        for c in self.controls:
            c.configure(state='disabled')
        self.leave.configure(state='normal')
        threading.Thread(target=self.worker, args=(files, join, host is None)).start()

    def worker(self, files, join, launch_only=False):
        try:
            if not self.proc or self.proc.poll() is not None:
                self.events.put(('status', 'Проверка Vodka ' + VODKA_VERSION + '…'))
                check_vodka(files[1])
            with client.Game() as game:
                BASE.mkdir(parents=True, exist_ok=True)
                (BASE / 'paths.json').write_text(json.dumps(list(map(str, files))), 'utf-8')
                self.events.put(('status', 'Подготовка отдельной копии Vodka…'))
                run = prepare(files[1], ASSETS, BASE)
                running = self.proc and self.proc.poll() is None
                if join:
                    self.events.put(('status', 'Получение сохранений хоста…'))
                    bundle = asyncio.run(self.download_save(join))
                    if self.stop.is_set():
                        return
                    if running:
                        if saves.digest(bundle) != saves.digest(self.room_bundle):
                            raise ValueError('У комнаты другое сохранение. Закрой игру и подключись снова.')
                    else:
                        data = BASE / 'guest-profiles' / uuid.uuid4().hex / 'data'
                        saves.install(bundle, data)
                elif not running:
                    config = vodka_settings.load(files[1])
                    source = vodka_settings.directory(files[1], config, 'data', LOCAL)
                    data = saves.host_profile(source, BASE)
                    bundle = saves.snapshot(data)
                exe = None
                if not launch_only and not join and not self.stop.is_set():
                    self.events.put(('status', 'Подготовка Cloudflare для хоста…'))
                    exe = cloudflare(BASE)
                if self.stop.is_set():
                    return
                if not running:
                    cache = cache_path(files[1])
                    self.events.put(('state', 'Кэш Vodka: ' + str(cache)))
                    self.proc = launch(run, files[0], BASE, cache, files[1], data)
                    self.running_files = files
                    self.running_role = 'guest' if join else 'host'
                    self.room_bundle = bundle
                if launch_only:
                    self.events.put(('status', 'Игра запущена в профиле хоста. Загрузи мир и создай комнату.'))
                    return
                asyncio.run(self.connect(game, join, exe))
        except InterruptedError:
            self.events.put(('status', 'Загрузка сохранения отменена.'))
        except Exception as exc:
            self.events.put(('status', 'Ошибка: ' + (str(exc) or type(exc).__name__)))
        else:
            self.events.put(('status', 'Соединение закрыто. Игру можно оставить открытой.'))
        finally:
            self.events.put(('done', None))

    async def download_save(self, join):
        task = asyncio.create_task(saves.download(
            *join, progress=lambda done, total: self.events.put(
                ('status', f'Сохранение хоста: {done * 100 // total}%'))))
        try:
            while not task.done():
                if self.stop.is_set():
                    raise InterruptedError()
                await asyncio.wait({task}, timeout=.1)
            return await task
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def connect(self, game, join, exe):
        self.events.put(('status', 'Подключение…' if join else 'Создание комнаты…'))
        if join:
            coro = transport.run(*join, game.sample, game.publish,
                                 lambda _: self.events.put(('status', 'Подключено. Вернись в игру.')))
        else:
            coro = client.quick_host(game, executable=str(exe),
                                     on_link=lambda s: self.events.put(('link', s)),
                                     save_bundle=self.room_bundle)
        task = asyncio.create_task(coro)
        previous = None
        try:
            while not self.stop.is_set():
                if self.proc.poll() is not None:
                    raise RuntimeError(f'Vodka закрыта. Журнал: {BASE / "vodka.log"}')
                if task.done():
                    return await task
                if game.state and game.state != previous:
                    previous = game.state
                    slot, mask, rendered, state = previous
                    self.events.put(('state', f'P{slot+1} • {state} • передают позицию: {mask.bit_count()}/4 • рядом: {rendered.bit_count()}'))
                await asyncio.sleep(.25)
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    def drain(self):
        while not self.events.empty():
            kind, text = self.events.get()
            if kind == 'link':
                self.link.set(text)
                self.copy.configure(state='normal')
                self.status.set('Комната создана. Скопируй ссылку и отправь друзьям.')
            elif kind == 'done':
                self.busy = False
                self.state.set('')
                for control in self.controls:
                    control.configure(state='normal')
                if self.copy['state'] != 'disabled' and self.link.get() and not self.closing:
                    self.copy.configure(state='disabled')
                self.leave.configure(state='disabled')
            else:
                getattr(self, kind).set(text)
        if self.closing and not self.busy:
            self.root.destroy()
        else:
            self.root.after(100, self.drain)

    def close(self):
        if self.closing:
            return
        if self.proc and self.proc.poll() is None:
            launcher_ui.confirm_exit(self, self.finish)
        else:
            self.finish()

    def finish(self):
        self.closing = True
        self.stop.set()
        self.status.set('Завершаю работу…')


if __name__ == '__main__':
    root = tk.Tk()
    if getattr(sys, 'frozen', False):
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    app = App(root)
    if '--check-ui' in sys.argv:
        root.update()
        ok = all((ASSETS / f).is_file() for f in ('vise_core.dll', 'xinput1_4.dll', 'plugins/coop_online.asi', 'profiles/1.0.2.1.json'))
        root.destroy()
        sys.exit(0 if ok else 1)
    root.mainloop()
