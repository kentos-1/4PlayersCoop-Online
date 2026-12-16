# 4PlayersCoop Online — Wiki

[Русский](../Home.md)

Experimental co-op for GTA VI on 2–4 PCs. Each player runs their own game, controls their own character and turns the camera freely. The mod sends only on-foot character coordinates and heading. No screen streaming, VPN or router port forwarding is needed.

> **Alpha 1.** Connections from different PCs and character visibility are not confirmed yet. Cars, pedestrians, missions and progress are not synced.

## Quick start

1. Check the requirements: Windows x64, GTA VI `1.0.2.1` and Vodka `0.7.2`. The new build installs VISE, the mod and `cloudflared` automatically. Make a backup of your saves.
2. Download and run `CoopEasy.exe`:

```powershell
Invoke-WebRequest 'https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopEasy.exe' -OutFile "$env:USERPROFILE\Downloads\CoopEasy.exe"
Start-Process "$env:USERPROFILE\Downloads\CoopEasy.exe"
```

3. Check the game path. In the ready `CoopEasy.exe` Alpha 1, click **Browse…** and select the game and Vodka. In the new build, open **Settings**.
4. Host: **Create room → Copy** and send the link to your friends privately. Guests: **Paste → Connect**.
5. Load story mode, walk out to an open place and close the menu.

Detailed steps and commands: [Quick start](Quick-Start.md).

## Wiki pages

| Page | About |
| --- | --- |
| [Quick start](Quick-Start.md) | Requirements, install and launch commands, host and guests |
| [Installation](Installation.md) | What CoopEasy installs, PowerShell block and manual install |
| [Gameplay](Gameplay.md) | World loading, meeting, F6, statuses, reconnecting |
| [Saves and profiles](Saves-and-Profiles.md) | Host profile, guest profile, save snapshot |
| [Vodka settings](Vodka-Settings.md) | Version 0.7.2 check, settings import, shader cache |
| [Interface and languages](Interface-and-Languages.md) | Launcher buttons, settings, English/Русский |
| [Troubleshooting](Troubleshooting.md) | Logs, statuses, error codes, common causes |
| [Limitations](Limitations.md) | What is synced, security, Alpha 1 limits |
| [Developer guide](Developer-Guide.md) | Build, tests, project structure |
| [Own relay](Relay.md) | Linux server, Caddy, systemd, checks |

## Important

- **Make a backup of your saves.** The launcher runs a separate copy of Vodka, but normal game saves can be affected.
- **Do not publish the invitation.** The link gives access to the room and the host's starting saves.
- **Cloudflare can see the traffic.** There is no end-to-end encryption between players. Play only with trusted people.
- **This is not world sync.** Only on-foot position and heading are sent. Missions, vehicles, NPCs, events and progress are not synced.

The project is based on [4PlayersCoop by vyksav](https://github.com/vyksav/4PlayersCoop). License [GPL-3.0-or-later](../../LICENSE). Independent project, not affiliated with Rockstar Games or Take-Two Interactive.
