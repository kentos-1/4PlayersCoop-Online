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
from tkinter import ttk, filedialog, messagebox
from urllib.request import urlopen

import client
import transport

LOCAL = Path(os.environ['LOCALAPPDATA'])
BASE = LOCAL / '4PlayersCoop' / 'Easy'
ASSETS = Path(__file__).parent / 'runtime'
GAME = 'game_scarlett_master.exe'
VODKA = 'vodka.exe'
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
    choices = [desktop / 'americas' / GAME, *sorted(desktop.glob('vodka*/vodka.exe')), LOCAL / 'VODKA' / VODKA]
    return [next((str(p) for p in choices if p.name.lower() == n and p.is_file()), '') for n in (GAME, VODKA)]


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
    data = base / 'data'
    if not data.exists() and (src / 'data').is_dir():
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            copy = Path(tmp) / 'data'
            shutil.copytree(src / 'data', copy)
            copy.rename(data)
    data.mkdir(exist_ok=True)
    (base / 'cache').mkdir(exist_ok=True)
    return run


def launch(run, game, base):
    env = dict(os.environ, LARP_GAME_DIR=str(game.parent), LARP_CACHE_DIR=str(base / 'cache'),
               LARP_DATA_DIR=str(base / 'data'), PYINSTALLER_RESET_ENVIRONMENT='1')
    with (base / 'vodka.log').open('wb') as log:
        return subprocess.Popen([str(run / VODKA), 'run', '--execute', '--console', 'series-s',
                                 '--unimplemented', 'zero', str(game)], cwd=run, env=env,
                                stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)


class App:
    def __init__(self, root):
        self.root = root
        self.proc = None
        self.events = queue.SimpleQueue()
        self.stop = threading.Event()
        self.busy = self.closing = False
        root.title('4Players Coop  •  Экспериментальная версия')
        root.resizable(False, False)
        root.protocol('WM_DELETE_WINDOW', self.close)
        panel = ttk.Frame(root, padding=22)
        panel.pack()
        ttk.Label(panel, text='4Players Coop', font=('Segoe UI', 20, 'bold')).pack(anchor='w')
        ttk.Label(panel, text='Закрой обычную игру. Мы запустим отдельную Vodka и установим мод в копию.').pack(anchor='w', pady=(3, 14))
        self.fields = []
        self.controls = []
        for title, filename, value in zip(('Игра', 'Vodka'), (GAME, VODKA), paths()):
            row = ttk.Frame(panel)
            row.pack(fill='x', pady=3)
            ttk.Label(row, text=title, width=8).pack(side='left')
            var = tk.StringVar(value=value)
            self.fields.append(var)
            entry = ttk.Entry(row, textvariable=var, width=55)
            entry.pack(side='left', expand=True, fill='x', padx=6)
            pick = ttk.Button(row, text='Выбрать…', command=lambda v=var, n=filename: self.browse(v, n))
            pick.pack(side='right')
            self.controls.extend((entry, pick))
        ttk.Label(panel, text='Приглашение • гостю — вставить ссылку, хосту — оставить пустым').pack(anchor='w', pady=(18, 4))
        self.link = tk.StringVar()
        row = ttk.Frame(panel)
        row.pack(fill='x')
        self.entry = ttk.Entry(row, textvariable=self.link)
        self.entry.pack(side='left', fill='x', expand=True)
        paste = ttk.Button(row, text='Вставить', command=self.paste)
        paste.pack(side='left', padx=5)
        self.copy = ttk.Button(row, text='Скопировать', command=self.copy_link, state='disabled')
        self.copy.pack(side='left')
        row = ttk.Frame(panel)
        row.pack(fill='x', pady=14)
        for text, host in [('Создать комнату', True), ('Подключиться', False)]:
            btn = ttk.Button(row, text=text, command=lambda h=host: self.start(h))
            btn.pack(side='left', expand=True, fill='x', padx=(0, 5), ipady=6)
            self.controls.append(btn)
        self.controls.extend((self.entry, paste))
        self.leave = ttk.Button(row, text='Отключиться', command=self.stop.set, state='disabled')
        self.leave.pack(side='left', ipady=6)
        self.status = tk.StringVar(value='При первом запуске копируются сохранения из папки data, если она есть.')
        self.state = tk.StringVar()
        for var in (self.status, self.state):
            ttk.Label(panel, textvariable=var, wraplength=510).pack(anchor='w', pady=2)
        ttk.Label(panel, text='Хост: загрузка cloudflared с GitHub и временная комната через Cloudflare.\nНе публикуй ссылку. В игре выйди пешком на улицу и оставь это окно открытым.', foreground='#545454').pack(anchor='w', pady=(12,0))
        root.after(100, self.drain)

    def browse(self, var, name):
        path = filedialog.askopenfilename(title='Выбери ' + name, filetypes=[(name, name)])
        if path:
            var.set(path)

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
        files = [Path(v.get().strip().strip('"')).resolve() for v in self.fields]
        for path, name in zip(files, (GAME, VODKA)):
            if path.name.lower() != name or not path.is_file():
                self.status.set('Нажми «Выбрать» и укажи ' + name)
                return
        try:
            join = None if host else invitation(self.link.get())
        except ValueError as exc:
            self.status.set(str(exc))
            return
        if self.proc and self.proc.poll() is None and files != self.running_files:
            self.status.set('Для смены путей сначала закрой запущенную игру.')
            return
        if host:
            self.link.set('')
        self.state.set('')
        self.stop.clear()
        self.busy = True
        for c in self.controls:
            c.configure(state='disabled')
        self.leave.configure(state='normal')
        threading.Thread(target=self.worker, args=(files, join)).start()

    def worker(self, files, join):
        try:
            with client.Game() as game:
                BASE.mkdir(parents=True, exist_ok=True)
                (BASE / 'paths.json').write_text(json.dumps(list(map(str, files))), 'utf-8')
                self.events.put(('status', 'Подготовка отдельной копии Vodka…'))
                run = prepare(files[1], ASSETS, BASE)
                exe = None
                if not join and not self.stop.is_set():
                    self.events.put(('status', 'Подготовка Cloudflare для хоста…'))
                    exe = cloudflare(BASE)
                if self.stop.is_set():
                    return
                if not self.proc or self.proc.poll() is not None:
                    self.proc = launch(run, files[0], BASE)
                    self.running_files = files
                asyncio.run(self.connect(game, join, exe))
        except Exception as exc:
            self.events.put(('status', 'Ошибка: ' + (str(exc) or type(exc).__name__)))
        else:
            self.events.put(('status', 'Соединение закрыто. Игру можно оставить открытой.'))
        finally:
            self.events.put(('done', None))

    async def connect(self, game, join, exe):
        self.events.put(('status', 'Подключение…' if join else 'Создание комнаты…'))
        if join:
            coro = transport.run(*join, game.sample, game.publish,
                                 lambda _: self.events.put(('status', 'Подключено. Вернись в игру.')))
        else:
            coro = client.quick_host(game, executable=str(exe), on_link=lambda s: self.events.put(('link', s)))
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
        if self.proc and self.proc.poll() is None and not messagebox.askyesno('Выйти?', 'Связь закроется, игра останется открыта. Для повторного подключения без перезапуска игры используй «Отключиться». Выйти?'):
            return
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
