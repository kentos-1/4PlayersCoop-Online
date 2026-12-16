# 4PlayersCoop Online

**GTA VI · Windows x64 · Alpha 1**

[Русский](README.md) · [Wiki](wiki/en/Home.md) · [Quick start](wiki/en/Quick-Start.md) · [Download CoopEasy.exe](https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopEasy.exe) · [Release](https://github.com/kentos-1/4PlayersCoop-Online/releases/tag/v0.1.0-online-alpha.1) · [Detailed guide](online/README.md)

One player creates a room and sends the link to three others. Each player runs GTA VI on their own PC, controls their own character and turns the camera freely. No screen streaming, VPN or router port forwarding is needed.

> **What can you test in Alpha 1?** Try meeting on the same street and seeing a friend walk and turn. The mod sends only on-foot character coordinates and heading. Each player has their own world: cars, pedestrians, missions and progress are not synced. Connections from different PCs and character visibility are not confirmed yet.

## Quick start

### Requirements on each PC

- Windows x64 and GTA VI `1.0.2.1`.
- A backup of your saves.
- The normal game and the old `CoopOnline` client closed.
- Vodka `0.7.2` is required on each PC. The new build downloads and installs VISE `0.6.0`, the mod and `cloudflared` automatically. Python is not needed.

### Option 1 — ready CoopEasy.exe (Alpha 1)

Download and run the launcher with one command in Windows PowerShell:

```powershell
Invoke-WebRequest 'https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopEasy.exe' -OutFile "$env:USERPROFILE\Downloads\CoopEasy.exe"
Start-Process "$env:USERPROFILE\Downloads\CoopEasy.exe"
```

1. If the paths are wrong, click **Browse…** and select `game_scarlett_master.exe` and `vodka.exe` (not `vodka-launcher.exe`).
2. **Host:** leave the invitation field empty and click **Create room**. Wait for the **Copy** button and send the link to your friends privately.
3. **Guests:** copy the whole link, including the part after `#`. Click **Paste → Connect**.
4. The game starts automatically. Keep the `CoopEasy` window open.
5. Load story mode, exit the vehicle, stand on flat open ground and close the menu.

When both players send a position, a guest can press **F6** in the game to move to the host. Do not use **F6** in a building or near a cliff.

### Option 2 — one PowerShell block (Alpha 1 console client)

Copy **one block** for your role into Windows PowerShell and press Enter. The block installs the mod and starts the game itself.

- [I am the host — create a room](online/POWERSHELL.md#хост)
- [I am a guest — connect](online/POWERSHELL.md#гость)

These pages are in Russian.

### Option 3 — new build from source

The new local build adds English and Russian UI, automatic installation of VISE, the mod and `cloudflared`, a Vodka `0.7.2` version check, import of its settings, separate host and guest save profiles, and a **Launch game** button. The published `CoopEasy.exe` Alpha 1 does not have these features yet.

Before building, unpack the VISE `0.6.0` sources so that `probe/build/vise/sdk/include/vise_game.hpp` exists. Then run this from the project root:

```powershell
py -3.14 -m venv probe/build/packenv
$py = '.\probe\build\packenv\Scripts\python.exe'
& $py -m pip install -r online/requirements.txt pyinstaller
./online/package.ps1 -Python $py
Invoke-WebRequest 'https://github.com/letilav0/VISE/releases/download/v0.6.0/VISE-Runner-Bundle-0.6.0-windows-x64.zip' -OutFile 'probe/build/vise-runner.zip'
./online/build_easy.ps1 -Python $py
```

The ready `CoopEasy.exe` appears in `probe/build/easy-<id>/CoopEasy.exe`. The script prints the path and SHA-256.

## How to find each other

Load story mode, close the menu and exit the vehicle. The host should stand on flat open ground. When both players send a position, a guest can press **F6** in the game window to move to the host. Do not use F6 in a building or near a cliff: the mod does not check the surface.

Have the host stand still while the guest walks past and turns around. Then swap roles. Check on both screens that you see a moving character, not only a marker.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The room is not created | The host needs access to GitHub and Cloudflare. Check the connection and create the room again. |
| The invitation does not work | Ask for a fresh link from CoopEasy. After the room restarts, the old link does not work. |
| The game does not start | Check both paths. Press `Win + R`, type `%LOCALAPPDATA%\4PlayersCoop\Easy` and open `vodka.log`. |
| "Waiting for plugin" | Wait for compilation and world loading to finish. If the status does not change, check that `coop_online.asi` loads in `vise.log`. |
| "Nearby", but only a marker is visible | This status does not guarantee that the model appeared. Check the game versions, check `vise.log` and read [status details](online/README.md#что-проверять). On `lost replica identity`, restart the game. |

To reconnect without restarting the game, click **Disconnect** and keep the launcher open. If the host disconnects, the room closes for everyone. If you already closed CoopEasy, close the game before starting again.

## Documentation

- [Project wiki](wiki/en/Home.md) — detailed guides and troubleshooting.
- [Quick start](wiki/en/Quick-Start.md) — install and launch commands.
- [Installation](wiki/en/Installation.md) — what the launcher installs and where files are.
- [Saves and profiles](wiki/en/Saves-and-Profiles.md) — host and guest profiles.
- [Vodka settings](wiki/en/Vodka-Settings.md) — version `0.7.2`, settings import and cache.
- [Interface and languages](wiki/en/Interface-and-Languages.md) — buttons and language switch.
- [Troubleshooting](wiki/en/Troubleshooting.md) — logs, statuses and error codes.
- [Limitations](wiki/en/Limitations.md) — what is synced and what is not.
- [Developer guide](wiki/en/Developer-Guide.md) — build and tests.
- [Own relay](wiki/en/Relay.md) — Linux server.
- [Detailed CoopEasy guide](online/README.md) — manual install and checks (Russian).

Online is based on [4PlayersCoop by vyksav](https://github.com/vyksav/4PlayersCoop). The local shared-camera mode is not included in this repository.

[GPL-3.0-or-later](LICENSE) · [Authors and third-party components](THIRD_PARTY_NOTICES.md). Independent project, not affiliated with Rockstar Games or Take-Two Interactive.
