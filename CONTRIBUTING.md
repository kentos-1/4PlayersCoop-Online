# Contributing to 4PlayersCoop Online

Use [GitHub Issues](https://github.com/kentos-1/4PlayersCoop-Online/issues) for bug reports and feature proposals.

## Repository layout

- `online/easy.py` — CoopEasy launcher logic: paths, launch, rooms, save profiles.
- `online/launcher_ui.py` — CoopEasy Tk window.
- `online/i18n.py` — English and Russian interface strings.
- `online/saves.py` — host save snapshot, transfer and guest profiles.
- `online/vodka_settings.py` — Vodka 0.7.2 settings import.
- `online/client.py` — console client `CoopOnline`.
- `online/relay.py`, `online/transport.py` — relay and WebSocket protocol.
- `online/vise_plugin.cpp` — `coop_online.asi` plugin.
- `probe/coop_online.cpp`, `probe/coop_online.h` — shared-memory bridge between the plugin and the Python client.
- `online/test_*.py` — Python tests.
- `wiki/` — project documentation.

The original shared-screen mode is not part of this repository. It is available in [vyksav/4PlayersCoop](https://github.com/vyksav/4PlayersCoop).

## Building and testing

Requirements: Visual Studio with C++ x64, CMake 3.24+, Python 3.14, and VISE 0.6.0 sources unpacked so that `probe/build/vise/sdk/include/vise_game.hpp` exists.

```powershell
py -3.14 -m venv probe/build/packenv
$py = '.\probe\build\packenv\Scripts\python.exe'
& $py -m pip install -r online/requirements.txt pyinstaller
./online/package.ps1 -Python $py
```

Run Python tests directly:

```powershell
& $py -X utf8 -W error -m unittest discover -s online
```

For CoopEasy, place VISE Runner 0.6.0 in `probe/build/vise-runner.zip` and run `./online/build_easy.ps1 -Python $py`.

## Pull request guidelines

- Keep code and comments in English. User-facing documentation is in Russian.
- Never commit game assets, saves, build artifacts (`*.obj`, `*.pdb`, `*.exe`, `*.dll`, `*.asi`) or logs (`*.log`).
- Describe the change, checks performed and any untested scenarios. Distinguish in-game observations from offline checks.
- Preserve the [license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).
