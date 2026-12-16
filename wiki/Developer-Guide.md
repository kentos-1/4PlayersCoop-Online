# Для разработчиков

[English](en/Developer-Guide.md) · [На главную](Home.md) · [Свой ретранслятор](Relay.md) · [online/README.md](../online/README.md)

## Структура проекта

| Путь | Что там |
| --- | --- |
| `online/easy.py` | Логика `CoopEasy`: запуск, комнаты, сохранения |
| `online/launcher_ui.py` | Окно `CoopEasy` на Tk |
| `online/i18n.py` | Английские и русские строки интерфейса |
| `online/saves.py` | Снимок сохранений, передача и профили |
| `online/vodka_settings.py` | Импорт настроек Vodka `0.7.2` |
| `online/deps.py` | Автоматическая загрузка VISE, мода и `cloudflared` |
| `online/client.py` | Консольный клиент `CoopOnline` |
| `online/relay.py` | Локальный ретранслятор комнат |
| `online/transport.py` | Протокол WebSocket |
| `online/vise_plugin.cpp` | Плагин `coop_online.asi` |
| `online/test_*.py` | Тесты Python |
| `probe/` | Мост `coop_online.cpp` и `coop_online.h` между плагином и клиентом |

## Требования для сборки

- Visual Studio с C++ x64 и CMake 3.24+.
- Python 3.14 для упаковки.
- Исходники VISE `0.6.0`, распакованные так, чтобы существовал файл `probe/build/vise/sdk/include/vise_game.hpp`.

## Сборка CoopOnline и ASI

Из корня проекта в PowerShell:

```powershell
py -3.14 -m venv probe/build/packenv
$py = '.\probe\build\packenv\Scripts\python.exe'
& $py -m pip install -r online/requirements.txt pyinstaller
./online/package.ps1 -Python $py
```

Скрипт собирает плагин, запускает тесты C++ и Python и печатает путь и SHA-256 архива `CoopOnline.zip`.

Проверка WSS:

```powershell
./online/package.ps1 -Python $py -CheckWss
```

## Сборка CoopEasy.exe

1. Соберите ASI командой выше.
2. Положите VISE Runner `0.6.0` в `probe/build/vise-runner.zip`:

```powershell
Invoke-WebRequest 'https://github.com/letilav0/VISE/releases/download/v0.6.0/VISE-Runner-Bundle-0.6.0-windows-x64.zip' -OutFile 'probe/build/vise-runner.zip'
```

3. Соберите лаунчер:

```powershell
./online/build_easy.ps1 -Python $py
```

Скрипт проверяет SHA-256 VISE, запускает тесты Python, собирает `CoopEasy.exe` через PyInstaller и проверяет окно без запуска игры. Готовый файл лежит в `probe/build/easy-<идентификатор>/CoopEasy.exe`.

## Тесты Python

```powershell
& $py -X utf8 -W error -m unittest discover -s online
```

Покрываются:

- `test_easy.py` — пути, кэш, версия Vodka, ссылки, профили хоста и гостя;
- `test_saves.py` — снимок, архивы, передача сохранений;
- `test_vodka_settings.py` — импорт настроек Vodka;
- `test_deps.py` — загрузка и проверка зависимостей;
- `test_client.py`, `test_transport.py` — клиент и протокол.

## Проверка с одной игрой

После установки ASI загрузитесь в сюжетный режим и выйдите пешком на ровную площадку. Закройте другие окна `CoopOnline` и выполните:

```powershell
& $py online/smoke.py --timeout 240
```

Для полного состава:

```powershell
& $py online/smoke.py --timeout 240 --guests 3 --hold 15
```

Тест не заменяет проверку с другого ПК.

## Запуск из исходников

```powershell
& $py online/client.py
```

Или через `Play-Online.cmd` с зависимостями в системном Python.

## Исходный проект

Онлайн-версия основана на [4PlayersCoop от vyksav](https://github.com/vyksav/4PlayersCoop). Локальный режим общей камеры в этот репозиторий не входит.
