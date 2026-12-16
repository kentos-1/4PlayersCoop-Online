"""English-first launcher strings; technical paths and filenames are left intact."""
import json
import re
import tkinter as tk

TEXT = {
    'До четырёх игроков. Одна компания.': 'Up to four players. One crew.',
    'Настройки': 'Settings',
    'Вместе — интереснее.': 'Better together.',
    'Создай комнату. Пригласи друзей. Встретьтесь в игре.': 'Create a room. Invite your friends. Meet in game.',
    'Твоя игра': 'Your game',
    'Запустить игру  →': 'Launch game  →',
    'Твоя компания': 'Your crew',
    'Хост создаёт комнату. Гость подключается до запуска игры.': 'Hosts create a room. Guests join before launching the game.',
    'Создать комнату': 'Create room',
    'Подключиться': 'Join room',
    'ПРИГЛАШЕНИЕ В КОМНАТУ': 'ROOM INVITATION',
    'Вставить': 'Paste',
    'Скопировать': 'Copy',
    'Гостю: вставь ссылку от хоста. Хосту: оставь поле пустым.': 'Guests: paste the host’s link. Hosts: leave this field empty.',
    '●  СТАТУС СЕАНСА': '●  SESSION STATUS',
    'Отключиться': 'Disconnect',
    'Готовы к игре. Пути к игре и Vodka можно изменить в настройках.': 'Ready to play. Set your game and Vodka paths in Settings.',
    'ALPHA  •  Синхронизация пешком   /   Приглашения через Cloudflare': 'ALPHA  •  On-foot sync   /   Invitations via Cloudflare',
    'Оставь лаунчер открытым во время игры. Отправляй ссылку только друзьям.': 'Keep the launcher open while playing. Share your link only with friends.',
    'Всё готово к запуску': 'Make yourself at home',
    'Папка или файл игры': 'Game folder or executable',
    'Папка игры': 'Game folder',
    'Выбрать папку': 'Select folder',
    'Укажи путь.': 'Enter a path.',
    'Выдели папку или подтверди текущую. Двойной щелчок открывает папку.':
        'Select a folder or use the current one. Double-click to open a folder.',
    'Vodka · основной EXE': 'Vodka · runtime executable',
    'Выбрать…': 'Browse…',
    'Кэш шейдеров и графические настройки автоматически берутся из Vodka.': 'Shader cache and graphics settings are imported from Vodka automatically.',
    'Сохранить': 'Save',
    'Отмена': 'Cancel',
    'Язык интерфейса': 'Interface language',
    'Закрой игру перед сменой путей.': 'Close the game before changing paths.',
    'Настройки сохранены. Можно запускать игру или подключаться к комнате.': 'Settings saved. Launch the game or join a room.',
    'Сначала скопируй приглашение из сообщения хоста.': 'Copy the invitation from your host first.',
    'Ссылка скопирована. Отправь её друзьям лично.': 'Link copied. Share it privately with your friends.',
    'Для смены путей сначала закрой запущенную игру.': 'Close the running game before changing paths.',
    'Игра уже запущена. Создай комнату или подключись по приглашению.': 'The game is already running. Create a room or join with an invitation.',
    'Для загрузки сохранения хоста закрой игру, затем нажми «Подключиться».': 'Close the game, then select Join room to load the host’s save.',
    'Закрой гостевую игру перед созданием своей комнаты.': 'Close the guest game before creating your own room.',
    'Скачивание VISE 0.6.0…': 'Downloading VISE 0.6.0…',
    'Скачивание мода…': 'Downloading the mod…',
    'VISE и мод установлены автоматически.': 'VISE and the mod installed automatically.',
    'Скачивание cloudflared…': 'Downloading cloudflared…',
    'Не совпала контрольная сумма VISE 0.6.0. Установка отменена.': 'VISE 0.6.0 checksum mismatch. Installation cancelled.',
    'Не совпала контрольная сумма мода. Установка отменена.': 'Mod checksum mismatch. Installation cancelled.',
    'Не найден coop_online.asi в архиве мода': 'coop_online.asi was not found in the mod archive',
    'Некорректный путь в архиве': 'Invalid path in the archive',
    'Подготовка отдельной копии Vodka…': 'Preparing a separate Vodka runtime…',
    'Получение сохранений хоста…': 'Downloading the host’s saves…',
    'У комнаты другое сохранение. Закрой игру и подключись снова.': 'This room uses a different save. Close the game and join again.',
    'Подготовка Cloudflare для хоста…': 'Preparing Cloudflare for the host…',
    'Игра запущена в профиле хоста. Загрузи мир и создай комнату.': 'Game launched in your host profile. Load the world and create a room.',
    'Загрузка сохранения отменена.': 'Save download cancelled.',
    'Соединение закрыто. Игру можно оставить открытой.': 'Disconnected. You can leave the game running.',
    'Подключение…': 'Connecting…',
    'Создание комнаты…': 'Creating room…',
    'Подключено. Вернись в игру.': 'Connected. Return to the game.',
    'Комната создана. Скопируй ссылку и отправь друзьям.': 'Room created. Copy the invitation and share it with friends.',
    'Завершаю работу…': 'Closing…',
    'Выйти из лаунчера?': 'Close the launcher?',
    'Связь закроется, игра останется открыта. Для повторного подключения без перезапуска игры используй «Отключиться».': 'You will disconnect, but the game will stay open. Use Disconnect to rejoin without restarting the game.',
    'Выйти': 'Exit',
    'Папка': 'Folder',
    'Открыть': 'Open',
    'На уровень выше': 'Up one level',
    'Имя': 'Name',
    'Тип': 'Type',
    'Файл': 'File',
    'Выбрать файл': 'Select file',
    'Вставь путь к папке или выбери диск.': 'Enter a folder path or choose a drive.',
    'Нет подходящих файлов в этой папке.': 'No matching files in this folder.',
    'Не совпала контрольная сумма cloudflared. Запуск отменён.': 'cloudflared checksum mismatch. Launch cancelled.',
    'Вставь всю ссылку от хоста, включая # и код после него.': 'Paste the complete invitation, including # and the code after it.',
    'Выбери исходную папку Vodka, не копию Coop.': 'Choose the original Vodka installation, not a Coop copy.',
    'Некорректный путь в сохранении': 'Invalid path in the save archive',
    'Нет сохранений хоста. Сначала сохрани игру в Vodka.': 'No host saves found. Save your game in Vodka first.',
    'Слишком много файлов сохранений': 'Too many save files',
    'Сохранения превышают 64 МБ': 'Saves exceed 64 MB',
    'Ссылка за пределы папки сохранений': 'Link outside the save directory',
    'Сохранения меняются. Закончи сохранение и повтори запуск.': 'Saves are changing. Finish saving and try again.',
    'Архив сохранений превышает 64 МБ': 'Save archive exceeds 64 MB',
    'Недопустимый размер сохранения': 'Invalid save size',
    'Недопустимое число файлов сохранений': 'Invalid number of save files',
    'Некорректное имя файла в архиве': 'Invalid archive filename',
    'Недопустимый архив сохранений': 'Invalid save archive',
    'Сохранения превышают допустимый размер': 'Saves exceed the size limit',
    'Профиль сохранений уже существует': 'Save profile already exists',
    'Некорректное приглашение': 'Invalid invitation',
    'Хост не поддерживает передачу сохранений': 'The host does not support save transfer',
    'Некорректное описание сохранения': 'Invalid save manifest',
    'Повреждённая передача сохранения': 'Corrupt save transfer',
    'Контрольная сумма сохранения не совпала': 'Save checksum mismatch',
    'Передача сохранения прервана': 'Save transfer interrupted',
    'У хоста нет снимка сохранения. Нужна новая версия CoopEasy.': 'The host has no save snapshot. Update CoopEasy on the host.',
    'Нужен cloudflared: winget install --id Cloudflare.cloudflared -e': 'cloudflared is required: winget install --id Cloudflare.cloudflared -e',
    'Туннель Cloudflare закрылся': 'The Cloudflare tunnel closed',
    'Некорректный кадр': 'Invalid frame',
    'Несовместимая версия протокола': 'Protocol version mismatch',
    'Игрок не ответил вовремя': 'Peer timed out',
    'Слишком много обновлений': 'Too many updates',
    'Некорректный формат приглашения': 'Invalid invitation format',
    'Некорректное рукопожатие ретранслятора': 'Invalid relay handshake',
    'Неожиданное обновление ретранслятора': 'Unexpected relay update',
    'Некорректная консоль в настройках Vodka.': 'Invalid console in Vodka settings.',
    'Некорректное число потоков Vodka.': 'Invalid Vodka worker count.',
    'ожидание плагина': 'waiting for plugin',
    'ожидание свободного режима пешком': 'waiting for on-foot free roam',
    'в игре': 'in game',
    'Мод не отвечает: локальный канал занят': 'The mod is not responding: local channel busy',
    'Уже открыто другое окно Online': 'Another Online client is already open',
    'Комната не найдена': 'Room not found',
    'Комната заполнена': 'Room full',
    'Хост отключился': 'Host disconnected',
    'Ретранслятор занят': 'Relay busy',
    'Ретранслятор не отвечает': 'Relay not responding',
    'Соединение с ретранслятором закрыто': 'Relay disconnected',
}
PREFIXES = {
    'Отдельный кооп-профиль · Vodka ': 'Separate co-op profile · Vodka ',
    'Выбери файл ': 'Select the file ',
    'Выбери папку с файлом ': 'Select a folder containing ',
    'Открой настройки и укажи ': 'Open Settings and select ',
    'Не удалось сохранить настройки: ': 'Could not save settings: ',
    'Не удалось прочитать папку: ': 'Could not read folder: ',
    'Не удалось прочитать настройки Vodka: ': 'Could not read Vodka settings: ',
    'Некорректные настройки Vodka: ': 'Invalid Vodka settings: ',
    'Некорректные параметры запуска Vodka: ': 'Invalid Vodka launch options: ',
    'В настройках Vodka нужен абсолютный путь: ': 'Vodka requires an absolute path for: ',
    'Некорректный бюджет памяти Vodka: ': 'Invalid Vodka memory budget: ',
    'Не найден MFG Unlocker из настроек Vodka: ': 'MFG Unlocker from Vodka settings was not found: ',
    'Не удалось определить версию Vodka. Выбери vodka.exe из версии ': 'Could not detect the Vodka version. Select vodka.exe from version ',
    'Проверка Vodka ': 'Checking Vodka ',
    'Кэш Vodka: ': 'Vodka cache: ',
    'Vodka закрыта. Журнал: ': 'Vodka exited. Log: ',
    'Сохранение хоста: ': 'Host save: ',
    'Ошибка: ': 'Error: ',
}


def translate(text, language):
    pairs = TEXT if language == 'en' else {v: k for k, v in TEXT.items()}
    if text in pairs:
        return pairs[text]
    for source, target in PREFIXES.items():
        if language == 'en':
            if text.startswith(source):
                return target + translate(text[len(source):], language)
        else:
            if text.startswith(source):
                return source + translate(text[len(source):], language)
            if text.startswith(target):
                return source + translate(text[len(target):], language)
    if language == 'en':
        match = re.fullmatch(r'Укажи игру и Vodka (.+)\. Мы запомним твой выбор\.', text)
        if match:
            return f'Select your game and Vodka {match[1]}. We’ll remember your choices.'
        match = re.fullmatch(r'Выбрана Vodka (.+)\. Нужна (.+): укажи её vodka.exe\.', text)
        if match:
            return f'Vodka {match[1]} selected. Version {match[2]} is required: choose its vodka.exe.'
        match = re.fullmatch(r'(P\d+) • (.+) • передают позицию: (\d+/4) • рядом: (\d+)', text)
        if match:
            return f'{match[1]} • {translate(match[2], language)} • sending position: {match[3]} • nearby: {match[4]}'
    return text


def load_language(base):
    try:
        value = json.loads((base / 'ui.json').read_text('utf-8')).get('language')
        return value if value in ('en', 'ru') else 'en'
    except (OSError, ValueError, AttributeError):
        return 'en'


class LocalizedVar(tk.StringVar):
    def __init__(self, app, value=''):
        self.app, self.source = app, value
        super().__init__(master=app.root, value=translate(value, app.language))

    def set(self, value):
        self.source = value
        super().set(translate(value, self.app.language))

    def refresh(self):
        self.set(self.source)
