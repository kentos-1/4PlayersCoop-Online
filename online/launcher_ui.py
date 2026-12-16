"""CoopEasy's violet/pink desktop UI, using the bundled Tk toolkit."""
from functools import partial
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import os

from i18n import LocalizedVar, translate

BG = '#100d1c'
CARD = '#1c162b'
RAISED = '#271e39'
TEXT = '#f7f0ff'
MUTED = '#b7a7ca'
PINK = '#f48acb'
PURPLE = '#9360ef'


def theme(root):
    root.configure(background=BG)
    root.option_add('*Font', ('Segoe UI', 10))
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('.', background=BG, foreground=TEXT, font=('Segoe UI', 10))
    style.configure('TFrame', background=BG)
    style.configure('Card.TFrame', background=CARD)
    style.configure('TLabel', background=BG, foreground=TEXT)
    style.configure('Muted.TLabel', foreground=MUTED)
    style.configure('Card.TLabel', background=CARD)
    style.configure('CardMuted.TLabel', background=CARD, foreground=MUTED)
    style.configure('Heading.TLabel', font=('Segoe UI Semibold', 14), background=CARD)
    style.configure('TEntry', fieldbackground=BG, foreground=TEXT, insertcolor=PINK,
                    bordercolor='#48345f', lightcolor='#48345f', darkcolor='#48345f', padding=10)
    style.map('TEntry', bordercolor=[('focus', PINK)],
              fieldbackground=[('disabled', RAISED)], foreground=[('disabled', MUTED)])
    style.configure('TCombobox', fieldbackground=BG, foreground=TEXT, padding=8)
    style.map('TCombobox', fieldbackground=[('readonly', BG)], foreground=[('readonly', TEXT)])
    style.configure('Treeview', background=BG, fieldbackground=BG, foreground=TEXT,
                    borderwidth=0, rowheight=30)
    style.map('Treeview', background=[('selected', '#603d88')], foreground=[('selected', TEXT)])
    style.configure('Treeview.Heading', background=RAISED, foreground=TEXT, padding=8)
    for name, background, foreground, hover in [
            ('TButton', RAISED, TEXT, '#3c2a53'),
            ('Pink.TButton', PINK, '#281334', '#ffaddf'),
            ('Purple.TButton', PURPLE, '#ffffff', '#aa7bff')]:
        style.configure(name, background=background, foreground=foreground,
                        borderwidth=0, focusthickness=2, focuscolor=foreground,
                        padding=(18, 12), font=('Segoe UI Semibold', 10))
        style.map(name, background=[('disabled', '#30263f'), ('pressed', '#634481'),
                                    ('active', hover)],
                  foreground=[('disabled', '#8e7c9f')])
    return style


def card(parent, **kwargs):
    frame = ttk.Frame(parent, style='Card.TFrame', padding=16)
    frame.pack(fill='x', **kwargs)
    return frame


def refresh_language(app):
    def visit(widget):
        try:
            if 'text' in widget.keys() and not widget.cget('textvariable'):
                if not hasattr(widget, '_source_text'):
                    widget._source_text = widget.cget('text')
                widget.configure(text=translate(widget._source_text, app.language))
        except tk.TclError:
            pass
        if hasattr(widget, 'localized_var'):
            widget.localized_var.refresh()
        for child in widget.winfo_children():
            visit(child)
    visit(app.root)
    app.status.refresh()
    app.state.refresh()
    app.hero.event_generate('<Configure>', width=app.hero.winfo_width())


class Overlay:
    """A modal layer inside the root, never a native top-level window."""
    def __init__(self, app):
        self.app = app
        self.previous_focus = app.root.focus_get()
        self.frame = tk.Frame(app.root, background=BG)
        self.frame.place(x=0, y=0, relwidth=1, relheight=1)
        self.frame.lift()
        self.border = tk.Frame(self.frame, background='#634481', padx=1, pady=1)
        self.border.place(relx=.5, rely=.5, anchor='center', relwidth=.92)
        self.panel = ttk.Frame(self.border, padding=24)
        self.panel.pack(fill='both', expand=True)
        self.on_cancel = self.close
        app.overlays.append(self)
        self.frame.grab_set()
        self.frame.focus_set()

    def close(self):
        if self not in self.app.overlays:
            return
        while self.app.overlays[-1] is not self:
            self.app.overlays[-1].on_cancel()
        self.app.overlays.pop()
        self.frame.grab_release()
        self.frame.destroy()
        if self.app.overlays:
            self.app.overlays[-1].frame.grab_set()
        if self.previous_focus and self.previous_focus.winfo_exists():
            self.previous_focus.focus_set()


def modal_key(app, event):
    if not app.overlays:
        return
    modal = app.overlays[-1]
    if event.keysym == 'Escape':
        modal.on_cancel()
        return 'break'
    if event.keysym in ('Tab', 'ISO_Left_Tab'):
        controls = []
        def find(parent):
            for widget in parent.winfo_children():
                if isinstance(widget, (ttk.Button, ttk.Entry, ttk.Combobox, ttk.Treeview)):
                    if not widget.instate(['disabled']):
                        controls.append(widget)
                find(widget)
        find(modal.frame)
        if controls:
            current = app.root.focus_get()
            step = -1 if event.state & 1 else 1
            index = controls.index(current) if current in controls else (-1 if step == 1 else 0)
            controls[(index + step) % len(controls)].focus_set()
        return 'break'


def build(app, values, version):
    root = app.root
    app.style = theme(root)
    root.title('4Players Coop')
    root.geometry('820x770')
    root.minsize(760, 770)
    root.resizable(True, True)
    app.settings_window = None
    app.overlays = []
    root.bind('<KeyPress>', lambda event: modal_key(app, event))
    app.fields = [tk.StringVar(value=value) for value in values]
    app.controls = []

    panel = ttk.Frame(root, padding=(28, 14))
    panel.pack(fill='both', expand=True)
    header = ttk.Frame(panel)
    header.pack(fill='x', pady=(0, 14))
    ttk.Label(header, text='4P', font=('Segoe UI Black', 22), foreground=PINK).pack(side='left')
    title = ttk.Frame(header, padding=(12, 0))
    title.pack(side='left')
    ttk.Label(title, text='COOP / ONLINE', font=('Segoe UI Semibold', 12)).pack(anchor='w')
    ttk.Label(title, text='До четырёх игроков. Одна компания.', style='Muted.TLabel',
              font=('Segoe UI', 9)).pack(anchor='w')
    settings = ttk.Button(header, text='Настройки', command=app.show_settings)
    settings.pack(side='right')
    app.controls.append(settings)

    hero = tk.Canvas(panel, height=120, background='#34204c', highlightthickness=0)
    app.hero = hero
    hero.pack(fill='x', pady=(0, 16))

    def paint(event):
        hero.delete('all')
        width = event.width
        left, right = (57, 30, 82), (104, 39, 101)
        for x in range(0, width, 3):
            ratio = x / max(width, 1)
            color = '#%02x%02x%02x' % tuple(int(a + (b - a) * ratio) for a, b in zip(left, right))
            hero.create_rectangle(x, 0, x + 3, 153, fill=color, outline='')
        for shift in range(0, 210, 28):
            hero.create_line(width - 230 + shift, 152, width - 80 + shift, 0,
                             fill='#86426f', width=1)
        hero.create_oval(width - 190, -65, width + 5, 130, outline='#b660a0', width=2)
        hero.create_oval(width - 150, -25, width - 35, 90, outline='#d783bc', width=1)
        hero.create_text(24, 26, anchor='w', text='MULTIPLAYER  /  ALPHA',
                         fill='#f1b6e0', font=('Segoe UI Semibold', 9))
        hero.create_text(24, 62, anchor='w', text=app.tr('Вместе — интереснее.'),
                         fill=TEXT, font=('Segoe UI Semibold', 27))
        hero.create_text(24, 102, anchor='w', text=app.tr('Создай комнату. Пригласи друзей. Встретьтесь в игре.'),
                         fill='#e7cee9', font=('Segoe UI', 11))

    hero.bind('<Configure>', paint)

    launch = card(panel, pady=(0, 12))
    text = ttk.Frame(launch, style='Card.TFrame')
    text.pack(side='left', fill='x', expand=True)
    ttk.Label(text, text='Твоя игра', style='Heading.TLabel').pack(anchor='w')
    ttk.Label(text, text='Отдельный кооп-профиль · Vodka ' + version,
              style='CardMuted.TLabel').pack(anchor='w', pady=(4, 0))
    app.play = ttk.Button(launch, text='Запустить игру  →', style='Pink.TButton',
                          command=lambda: app.start(None))
    app.play.pack(side='right', padx=(12, 0))
    app.controls.append(app.play)

    room = card(panel, pady=(0, 12))
    ttk.Label(room, text='Твоя компания', style='Heading.TLabel').pack(anchor='w')
    ttk.Label(room, text='Хост создаёт комнату. Гость подключается до запуска игры.',
              style='CardMuted.TLabel').pack(anchor='w', pady=(4, 14))
    actions = ttk.Frame(room, style='Card.TFrame')
    actions.pack(fill='x')
    for column, (label, host) in enumerate([('Создать комнату', True), ('Подключиться', False)]):
        button = ttk.Button(actions, text=label, style='Purple.TButton' if host else 'TButton',
                            command=lambda h=host: app.start(h))
        button.grid(row=0, column=column, sticky='ew', padx=(0, 8) if host else (0, 0))
        actions.columnconfigure(column, weight=1, uniform='actions')
        app.controls.append(button)
    ttk.Label(room, text='ПРИГЛАШЕНИЕ В КОМНАТУ', style='CardMuted.TLabel',
              font=('Segoe UI Semibold', 9)).pack(anchor='w', pady=(18, 7))
    app.link = tk.StringVar()
    link = ttk.Frame(room, style='Card.TFrame')
    link.pack(fill='x')
    app.entry = ttk.Entry(link, textvariable=app.link)
    app.entry.pack(side='left', fill='x', expand=True)
    paste = ttk.Button(link, text='Вставить', command=app.paste)
    paste.pack(side='left', padx=(8, 6))
    app.copy = ttk.Button(link, text='Скопировать', command=app.copy_link, state='disabled')
    app.copy.pack(side='left')
    app.controls.extend((app.entry, paste))
    ttk.Label(room, text='Гостю: вставь ссылку от хоста. Хосту: оставь поле пустым.',
              style='CardMuted.TLabel', font=('Segoe UI', 9)).pack(anchor='w', pady=(8, 0))

    status = card(panel, pady=(0, 12))
    line = ttk.Frame(status, style='Card.TFrame')
    line.pack(fill='x')
    ttk.Label(line, text='●  СТАТУС СЕАНСА', style='Card.TLabel', foreground=PINK,
              font=('Segoe UI Semibold', 9)).pack(side='left')
    app.leave = ttk.Button(line, text='Отключиться', command=app.stop.set, state='disabled')
    app.leave.pack(side='right')
    app.status = LocalizedVar(app, value='Готовы к игре. Пути к игре и Vodka можно изменить в настройках.')
    app.state = LocalizedVar(app)
    for var, style in [(app.status, 'Card.TLabel'), (app.state, 'CardMuted.TLabel')]:
        label = ttk.Label(status, textvariable=var, style=style, wraplength=670)
        label.pack(anchor='w', fill='x', pady=(8, 0))
        status.bind('<Configure>', lambda event, widget=label:
                    widget.configure(wraplength=max(200, event.width - 40)), add='+')
    ttk.Label(panel, text='ALPHA  •  Синхронизация пешком   /   Приглашения через Cloudflare',
              style='Muted.TLabel', font=('Segoe UI', 9)).pack(anchor='w')
    ttk.Label(panel, text='Оставь лаунчер открытым во время игры. Отправляй ссылку только друзьям.',
              style='Muted.TLabel', font=('Segoe UI', 9)).pack(anchor='w', pady=(4, 0))
    refresh_language(app)


def _browser_path(value, parent=None):
    text = str(value).strip().strip('"')
    if not text:
        raise ValueError('Укажи путь.')
    path = Path(text).expanduser()
    if parent is not None:
        path = parent / path
    return path.resolve(strict=True)


def _executable(value, filename, *, allow_folder=False, parent=None):
    """Keep the saved paths as EXEs. Never search subfolders or run a file."""
    try:
        path = _browser_path(value, parent)
        if allow_folder and path.is_dir():
            path = (path / filename).resolve(strict=True)
        if path.name.lower() == filename.lower() and path.is_file():
            return path
    except (FileNotFoundError, NotADirectoryError):
        pass
    raise ValueError(('Выбери папку с файлом ' if allow_folder else 'Выбери файл ') + filename)


def settings_dialog(app, base, filenames, version):
    if app.busy or app.closing:
        return
    if app.settings_window:
        return
    modal = Overlay(app)
    app.settings_window = modal.frame
    panel = modal.panel
    original_language = app.language
    ttk.Label(panel, text='Всё готово к запуску', font=('Segoe UI Semibold', 20),
              foreground=PINK).pack(anchor='w')
    ttk.Label(panel, text='Укажи игру и Vodka ' + version + '. Мы запомним твой выбор.',
              style='Muted.TLabel').pack(anchor='w', pady=(5, 20))
    language_row = ttk.Frame(panel)
    language_row.pack(fill='x', pady=(0, 18))
    ttk.Label(language_row, text='Язык интерфейса').pack(side='left')
    language = ttk.Combobox(language_row, state='readonly', values=('English', 'Русский'), width=16)
    language.current(0 if app.language == 'en' else 1)
    language.pack(side='right')
    def switch(_):
        app.language = 'en' if language.current() == 0 else 'ru'
        refresh_language(app)
    language.bind('<<ComboboxSelected>>', switch)
    draft = [tk.StringVar(value=var.get()) for var in app.fields]
    fields = (('Папка или файл игры', True), ('Vodka · основной EXE', False))
    for (title, allow_folder), name, var in zip(fields, filenames, draft):
        ttk.Label(panel, text=title, font=('Segoe UI Semibold', 11)).pack(anchor='w', pady=(0, 6))
        row = ttk.Frame(panel)
        row.pack(fill='x', pady=(0, 6))
        entry = ttk.Entry(row, textvariable=var, width=54)
        entry.pack(side='left', fill='x', expand=True, padx=(0, 8))
        browse = partial(file_browser, app, var, name, allow_folder=allow_folder)
        ttk.Button(row, text='Выбрать…', command=browse).pack(side='right')
        ttk.Label(panel, text=name, style='Muted.TLabel', font=('Segoe UI', 9)).pack(
            anchor='w', pady=(0, 16))
    ttk.Label(panel, text='Кэш шейдеров и графические настройки автоматически берутся из Vodka.',
              style='Muted.TLabel', wraplength=590).pack(anchor='w')
    error = LocalizedVar(app)
    error_label = ttk.Label(panel, textvariable=error, foreground=PINK, wraplength=590)
    error_label.localized_var = error
    error_label.pack(anchor='w', pady=(12, 8))

    def close(cancel=True):
        if cancel:
            app.language = original_language
        modal.close()
        app.settings_window = None
        refresh_language(app)
    modal.on_cancel = close

    def save():
        changed = [var.get() for var in draft] != [var.get() for var in app.fields]
        if changed:
            try:
                selected = [_executable(var.get(), name, allow_folder=allow)
                            for (_, allow), name, var in zip(fields, filenames, draft)]
            except ValueError as exc:
                error.set(str(exc))
                return
            except (OSError, RuntimeError) as exc:
                error.set('Не удалось прочитать папку: ' + str(exc))
                return
            if app.proc and app.proc.poll() is None and selected != app.running_files:
                error.set('Закрой игру перед сменой путей.')
                return
        try:
            base.mkdir(parents=True, exist_ok=True)
            if changed:
                pending = base / 'paths.json.tmp'
                pending.write_text(json.dumps(list(map(str, selected))), 'utf-8')
                pending.replace(base / 'paths.json')
            pending = base / 'ui.json.tmp'
            pending.write_text(json.dumps({'language': app.language}), 'utf-8')
            pending.replace(base / 'ui.json')
        except OSError as exc:
            error.set('Не удалось сохранить настройки: ' + str(exc))
            return
        if changed:
            for var, path in zip(app.fields, selected):
                var.set(str(path))
        app.status.set('Настройки сохранены. Можно запускать игру или подключаться к комнате.')
        close(cancel=False)

    actions = ttk.Frame(panel)
    actions.pack(fill='x', pady=(5, 0))
    ttk.Button(actions, text='Сохранить', style='Pink.TButton', command=save).pack(side='right')
    ttk.Button(actions, text='Отмена', command=close).pack(side='right', padx=(0, 8))
    refresh_language(app)
    language.focus_set()


def file_browser(app, var, filename, *, allow_folder=False):
    modal = Overlay(app)
    modal.border.place_configure(relheight=.92)
    panel = modal.panel
    title = 'Папка игры' if allow_folder else 'Выбрать файл'
    ttk.Label(panel, text=title, font=('Segoe UI Semibold', 20),
              foreground=PINK).pack(anchor='w')
    ttk.Label(panel, text=filename, style='Muted.TLabel').pack(anchor='w', pady=(4, 14))
    navigation = ttk.Frame(panel)
    navigation.pack(fill='x')
    current = Path.home()
    initial = var.get().strip().strip('"')
    if initial:
        try:
            path = Path(initial).expanduser().absolute()
            if path.is_file() or (path.name.lower() == filename and not path.is_dir()):
                path = path.parent
            current = path
        except (OSError, RuntimeError, ValueError):
            pass
    folder = tk.StringVar(value=str(current))
    address = ttk.Entry(navigation, textvariable=folder)
    address.pack(side='left', fill='x', expand=True, padx=(0, 8))
    ttk.Button(navigation, text='Открыть', command=lambda: show(folder.get())).pack(side='right')
    shortcuts = ttk.Frame(panel)
    shortcuts.pack(fill='x', pady=8)
    ttk.Button(shortcuts, text='На уровень выше', command=lambda: show(current.parent)).pack(side='left')
    # Python 3.12+ on Windows lists drives without probing disconnected shares.
    try:
        if hasattr(os, 'listdrives'):
            drives = os.listdrives()
        else:
            drives = [f'{letter}:\\' for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
                      if os.name == 'nt' and os.path.isdir(f'{letter}:\\')]
    except OSError:
        drives = []
    drive = ttk.Combobox(shortcuts, values=drives, state='readonly', width=8)
    drive.pack(side='right')
    drive.bind('<<ComboboxSelected>>', lambda _: show(drive.get()))
    hint = ('Выдели папку или подтверди текущую. Двойной щелчок открывает папку.'
            if allow_folder else 'Вставь путь к папке или выбери диск.')
    ttk.Label(panel, text=hint, style='Muted.TLabel', wraplength=590).pack(anchor='w')
    listing = ttk.Frame(panel)
    tree = ttk.Treeview(listing, columns=('kind',), show='tree headings', height=10, selectmode='browse')
    tree.heading('#0', text=app.tr('Имя'))
    tree.heading('kind', text=app.tr('Тип'))
    tree.column('#0', width=430)
    tree.column('kind', width=90, stretch=False)
    scroll = ttk.Scrollbar(listing, command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right', fill='y')
    tree.pack(side='left', fill='both', expand=True)
    error = LocalizedVar(app)
    message = ttk.Label(panel, textvariable=error, foreground=PINK, wraplength=590)
    message.localized_var = error
    items = {}
    unreadable = None

    def accept(value):
        try:
            path = _executable(value, filename, allow_folder=allow_folder, parent=current)
        except ValueError as exc:
            error.set(str(exc))
            return
        except (OSError, RuntimeError) as exc:
            error.set('Не удалось прочитать папку: ' + str(exc))
            return
        var.set(str(path))
        modal.close()

    def show(value):
        nonlocal current, unreadable
        # A failed navigation must not leave the previous listing selectable.
        tree.delete(*tree.get_children())
        items.clear()
        folder.set(str(value))
        try:
            path = _browser_path(value, current)
            if path.is_file():
                accept(path)
                return
            entries = []
            for entry in path.iterdir():
                try:
                    is_dir = entry.is_dir()
                    if is_dir or (entry.name.lower() == filename.lower() and entry.is_file()):
                        entries.append((entry, is_dir))
                except OSError:
                    continue  # An unreadable child must not hide its siblings.
        except (OSError, RuntimeError, ValueError) as exc:
            unreadable = str(value)
            error.set('Не удалось прочитать папку: ' + str(exc))
            return
        unreadable = None
        current = path
        folder.set(str(path))
        drive.set(path.anchor if path.anchor in drives else '')
        for entry, is_dir in sorted(entries, key=lambda pair: (not pair[1], pair[0].name.lower())):
            item = tree.insert('', 'end', text=entry.name,
                               values=(app.tr('Папка' if is_dir else 'Файл'),))
            items[item] = entry
        error.set('' if entries else 'Нет подходящих файлов в этой папке.')

    def confirm_folder():
        if folder.get() == unreadable:
            show(folder.get())  # Retry failed navigation before allowing confirmation.
            return
        selected = tree.selection()
        # A pasted path takes precedence over an old tree selection.
        if selected and folder.get() == str(current):
            accept(items[selected[0]])
        else:
            accept(folder.get())

    def choose(_=None):
        selected = tree.selection()
        if selected:
            show(items[selected[0]])
        elif allow_folder:
            confirm_folder()
        else:
            error.set('Выбери файл ' + filename)
        return 'break'

    def open_row(event):
        row = tree.identify_row(event.y)
        if row in items:
            show(items[row])
        return 'break'

    tree.bind('<Double-1>', open_row)
    tree.bind('<Return>', choose)
    address.bind('<Return>', lambda _: (show(folder.get()), 'break')[1])
    # Reserve room for the controls first; let the listing shrink on high DPI.
    actions = ttk.Frame(panel)
    actions.pack(side='bottom', fill='x')
    message.pack(side='bottom', anchor='w', pady=10)
    listing.pack(fill='both', expand=True, pady=(8, 0))
    ttk.Button(actions, text='Выбрать папку' if allow_folder else 'Выбрать файл',
               style='Pink.TButton', command=confirm_folder if allow_folder else choose).pack(side='right')
    ttk.Button(actions, text='Отмена', command=modal.close).pack(side='right', padx=(0, 8))
    show(current)
    refresh_language(app)
    address.focus_set()


def confirm_exit(app, callback):
    modal = Overlay(app)
    panel = modal.panel
    ttk.Label(panel, text='Выйти из лаунчера?', foreground=PINK,
              font=('Segoe UI Semibold', 20)).pack(anchor='w')
    ttk.Label(panel, text='Связь закроется, игра останется открыта. Для повторного подключения без перезапуска игры используй «Отключиться».',
              wraplength=590).pack(anchor='w', pady=18)
    row = ttk.Frame(panel)
    row.pack(fill='x')
    def confirm():
        modal.close()
        callback()
    ttk.Button(row, text='Выйти', style='Pink.TButton', command=confirm).pack(side='right')
    cancel = ttk.Button(row, text='Отмена', command=modal.close)
    cancel.pack(side='right', padx=(0, 8))
    refresh_language(app)
    cancel.focus_set()
