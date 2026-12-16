# Developer guide

[Русский](../Developer-Guide.md) · [Home](Home.md) · [Own relay](Relay.md) · [online/README.md](../../online/README.md)

## Project structure

| Path | What is there |
| --- | --- |
| `online/easy.py` | `CoopEasy` logic: launch, rooms, saves |
| `online/launcher_ui.py` | `CoopEasy` window in Tk |
| `online/i18n.py` | English and Russian UI strings |
| `online/saves.py` | Save snapshot, transfer and profiles |
| `online/vodka_settings.py` | Import of Vodka `0.7.2` settings |
| `online/deps.py` | Automatic download of VISE, the mod and `cloudflared` |
| `online/client.py` | `CoopOnline` console client |
| `online/relay.py` | Local room relay |
| `online/transport.py` | WebSocket protocol |
| `online/vise_plugin.cpp` | `coop_online.asi` plugin |
| `online/test_*.py` | Python tests |
| `probe/` | `coop_online.cpp` and `coop_online.h` bridge between the plugin and the client |

## Build requirements

- Visual Studio with C++ x64 and CMake 3.24+.
- Python 3.14 for packaging.
- VISE `0.6.0` sources unpacked so that `probe/build/vise/sdk/include/vise_game.hpp` exists.

## Build CoopOnline and ASI

From the project root in PowerShell:

```powershell
py -3.14 -m venv probe/build/packenv
$py = '.\probe\build\packenv\Scripts\python.exe'
& $py -m pip install -r online/requirements.txt pyinstaller
./online/package.ps1 -Python $py
```

The script builds the plugin, runs the C++ and Python tests and prints the path and SHA-256 of the `CoopOnline.zip` archive.

WSS check:

```powershell
./online/package.ps1 -Python $py -CheckWss
```

## Build CoopEasy.exe

1. Build the ASI with the command above.
2. Put VISE Runner `0.6.0` in `probe/build/vise-runner.zip`:

```powershell
Invoke-WebRequest 'https://github.com/letilav0/VISE/releases/download/v0.6.0/VISE-Runner-Bundle-0.6.0-windows-x64.zip' -OutFile 'probe/build/vise-runner.zip'
```

3. Build the launcher:

```powershell
./online/build_easy.ps1 -Python $py
```

The script checks the VISE SHA-256, runs the Python tests, builds `CoopEasy.exe` with PyInstaller and checks the window without starting the game. The ready file is in `probe/build/easy-<id>/CoopEasy.exe`.

## Python tests

```powershell
& $py -X utf8 -W error -m unittest discover -s online
```

Covered:

- `test_easy.py` — paths, cache, Vodka version, links, host and guest profiles;
- `test_saves.py` — snapshot, archives, save transfer;
- `test_vodka_settings.py` — Vodka settings import;
- `test_deps.py` — dependency download and checks;
- `test_client.py`, `test_transport.py` — client and protocol.

## Single-game check

After installing the ASI, load story mode and walk out to flat ground. Close other `CoopOnline` windows and run:

```powershell
& $py online/smoke.py --timeout 240
```

For the full set:

```powershell
& $py online/smoke.py --timeout 240 --guests 3 --hold 15
```

The test does not replace a check from another PC.

## Run from source

```powershell
& $py online/client.py
```

Or use `Play-Online.cmd` with dependencies in the system Python.

## Original project

The online version is based on [4PlayersCoop by vyksav](https://github.com/vyksav/4PlayersCoop). The local shared-camera mode is not included in this repository.
