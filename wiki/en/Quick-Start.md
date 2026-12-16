# Quick start

[Русский](../Quick-Start.md) · [Home](Home.md) · [Installation](Installation.md) · [Gameplay](Gameplay.md)

## Requirements on each PC

| Component | Requirement |
| --- | --- |
| System | Windows x64 |
| Game | GTA VI `1.0.2.1` |
| Vodka | `0.7.2`, file `vodka.exe` (not `vodka-launcher.exe`) |
| VISE | `0.6.0` — installed automatically |
| cloudflared | Installed automatically on the host |
| Python | Not needed for `CoopEasy.exe` and the PowerShell block |
| Network | Access to GitHub and Cloudflare on the host |

Before you start, close the normal game and the old `CoopOnline` client. Make a backup of your saves.

## Option 1 — ready CoopEasy.exe (Alpha 1)

Download and run the launcher with one command in Windows PowerShell:

```powershell
Invoke-WebRequest 'https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopEasy.exe' -OutFile "$env:USERPROFILE\Downloads\CoopEasy.exe"
Start-Process "$env:USERPROFILE\Downloads\CoopEasy.exe"
```

1. If the game and Vodka paths are wrong, click **Browse…** and select `game_scarlett_master.exe` and `vodka.exe`.
2. **Host:** leave the invitation field empty and click **Create room**. Wait for the **Copy** button, click it and send the link to your friends privately.
3. **Guests:** copy the whole link, including the part after `#`. Click **Paste → Connect**. If the room was just created, wait a few seconds and try again.
4. The game starts automatically. Keep the `CoopEasy` window open.
5. Load story mode, exit the vehicle, stand on flat open ground and close the menu.

## Option 2 — one PowerShell block (Alpha 1 console client)

Open Windows PowerShell, copy **one block** for your role and press Enter. The block installs the mod and starts the game itself.

- [I am the host — create a room](../../online/POWERSHELL.md#хост)
- [I am a guest — connect](../../online/POWERSHELL.md#гость)

These pages are in Russian. A guest must paste the invitation when PowerShell asks for it. Do not paste the link as a PowerShell command.

## Option 3 — new build from source

The new local build adds:

- English and Russian UI;
- automatic installation of VISE `0.6.0`, the mod and `cloudflared`;
- a Vodka `0.7.2` version check;
- import of settings and cache from Vodka;
- separate host and guest save profiles;
- a **Launch game** button without creating a room.

The published `CoopEasy.exe` Alpha 1 does not have these features yet.

Before building, unpack the VISE `0.6.0` sources so that `probe/build/vise/sdk/include/vise_game.hpp` exists. Then run this from the project root:

```powershell
py -3.14 -m venv probe/build/packenv
$py = '.\probe\build\packenv\Scripts\python.exe'
& $py -m pip install -r online/requirements.txt pyinstaller
./online/package.ps1 -Python $py
Invoke-WebRequest 'https://github.com/letilav0/VISE/releases/download/v0.6.0/VISE-Runner-Bundle-0.6.0-windows-x64.zip' -OutFile 'probe/build/vise-runner.zip'
./online/build_easy.ps1 -Python $py
```

The ready file appears in `probe/build/easy-<id>/CoopEasy.exe`. The script prints the path and SHA-256. More details: [Developer guide](Developer-Guide.md).

## After launch

- The host stands on flat open ground.
- When both players send a position, the guest presses **F6** in the game window to move to the host.
- Do not use **F6** in a building or near a cliff: the mod does not check the surface.
- Walk past each other and turn around. Check that you see a moving character, not only a marker.

## Reconnecting and exiting

- **Reconnect without restarting the game:** click **Disconnect** and keep the launcher open.
- **If you closed the launcher:** close the game before starting again.
- **Exit:** close the launcher and the game. If the host disconnects, the room closes for everyone.
- After the room restarts, you need a new link.

If something does not work: [Troubleshooting](Troubleshooting.md).
