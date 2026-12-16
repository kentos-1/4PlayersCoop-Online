"""Regression tests for the in-launcher path picker (no game installation needed)."""
import json
import os
from pathlib import Path
import sys
import tempfile
from threading import Event
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import launcher_ui as ui

GAME = 'game_scarlett_master.exe'
VODKA = 'vodka.exe'


class PathTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.game = self.base / 'Мои игры' / GAME
        self.game.parent.mkdir()
        self.game.touch()

    def test_folder_and_quoted_executable(self):
        for value in (self.game.parent, f'  "{self.game.parent}"  ', f'"{self.game}"'):
            with self.subTest(value=value):
                self.assertEqual(ui._executable(value, GAME, allow_folder=True), self.game)

    def test_relative_to_displayed_folder(self):
        self.assertEqual(ui._browser_path('..', self.game.parent), self.base)
        self.assertEqual(ui._executable('Мои игры', GAME, allow_folder=True, parent=self.base),
                         self.game)

    def test_no_recursive_search_or_wrong_file(self):
        wrong = self.game.parent / 'other.exe'
        wrong.touch()
        for value in ('', '""', wrong, self.base, self.base / 'missing'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ui._executable(value, GAME, allow_folder=True)

    def test_recheck_file_when_confirming(self):
        self.game.unlink()
        with self.assertRaises(ValueError):
            ui._executable(self.game.parent, GAME, allow_folder=True)
        self.game.mkdir()
        with self.assertRaises(ValueError):
            ui._executable(self.game.parent, GAME, allow_folder=True)

    def test_vodka_still_requires_the_file(self):
        vodka = self.base / VODKA
        vodka.touch()
        self.assertEqual(ui._executable(vodka, VODKA), vodka)
        with self.assertRaises(ValueError):
            ui._executable(self.base, VODKA)

    def test_permission_error_is_not_a_valid_path(self):
        with patch.object(Path, 'resolve', side_effect=PermissionError), self.assertRaises(PermissionError):
            ui._executable(self.game.parent, GAME, allow_folder=True)


def widgets(parent, kind):
    for child in parent.winfo_children():
        if type(child) is kind:
            yield child
        yield from widgets(child, kind)


@unittest.skipIf(sys.platform.startswith('linux') and not os.getenv('DISPLAY'), 'Tk needs a display')
class PickerTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.game = self.base / 'Новая игра' / GAME
        self.game.parent.mkdir()
        self.game.touch()
        self.original = [str(self.base / name) for name in (GAME, VODKA)]
        for path in self.original:
            Path(path).touch()
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = SimpleNamespace(root=self.root, language='ru', busy=False, closing=False,
                                   proc=None, stop=Event(), paste=lambda: None, copy_link=lambda: None)
        self.app.tr = lambda text: ui.translate(text, self.app.language)
        self.app.show_settings = lambda: ui.settings_dialog(self.app, self.base, (GAME, VODKA), '0.7.2')
        ui.build(self.app, self.original, '0.7.2')
        self.root.update_idletasks()
        self.app.controls[0].invoke()  # Settings
        self.settings = self.app.overlays[-1].frame
        self.click('Выбрать…')
        self.picker = self.app.overlays[-1].frame
        self.tree = next(widgets(self.picker, ttk.Treeview))
        self.address = next(widgets(self.picker, ttk.Entry))

    def click(self, label):
        panel = self.app.overlays[-1].frame
        next(b for b in widgets(panel, ttk.Button) if str(b.cget('text')) == label).invoke()
        self.root.update_idletasks()

    def test_selected_folder_stays_in_root_and_only_save_commits(self):
        self.assertIs(self.picker.winfo_toplevel(), self.root)
        self.assertIs(self.root.grab_current(), self.picker)
        row = next(item for item in self.tree.get_children()
                   if self.tree.item(item, 'text') == self.game.parent.name)
        self.tree.selection_set(row)
        self.click('Выбрать папку')
        self.assertIs(self.root.grab_current(), self.settings)
        self.assertEqual(next(widgets(self.settings, ttk.Entry)).get(), str(self.game))
        self.assertEqual([v.get() for v in self.app.fields], self.original)
        saved = self.base / 'paths.json'
        self.assertFalse(saved.exists())
        self.click('Сохранить')
        self.assertEqual(json.loads(saved.read_text('utf-8')), [str(self.game), self.original[1]])

    def test_bad_path_does_not_confirm_a_previous_selection(self):
        self.tree.selection_set(self.tree.get_children()[0])
        self.address.delete(0, 'end')
        self.address.insert(0, str(self.base / 'missing'))
        self.click('Выбрать папку')
        self.assertIs(self.root.grab_current(), self.picker)
        self.click('Открыть')
        self.assertFalse(self.tree.get_children())
        self.assertEqual(ui.modal_key(self.app, SimpleNamespace(keysym='Escape')), 'break')
        self.assertIs(self.root.grab_current(), self.settings)
        self.assertEqual(next(widgets(self.settings, ttk.Entry)).get(), self.original[0])
        self.click('Отмена')
        self.assertFalse(self.app.overlays)
        self.assertFalse((self.base / 'paths.json').exists())
