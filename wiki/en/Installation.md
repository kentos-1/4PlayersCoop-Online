# Installation

[Русский](../Installation.md) · [Home](Home.md) · [Quick start](Quick-Start.md) · [Troubleshooting](Troubleshooting.md)

## What is installed

Each PC needs its own GTA VI `1.0.2.1` game and Vodka `0.7.2`. The new build of `CoopEasy.exe` downloads and installs VISE `0.6.0`, the `coop_online.asi` plugin and `cloudflared` itself. It does not change the original Vodka folder.

The game and Vodka are not included. Python, Git and VISE do not need to be installed manually.

## Method 1 — CoopEasy.exe

Download `CoopEasy.exe` from the **Assets** section of the release:

```powershell
Invoke-WebRequest 'https://github.com/kentos-1/4PlayersCoop-Online/releases/download/v0.1.0-online-alpha.1/CoopEasy.exe' -OutFile "$env:USERPROFILE\Downloads\CoopEasy.exe"
Start-Process "$env:USERPROFILE\Downloads\CoopEasy.exe"
```

Do not download the **Source code** archive instead of the EXE.

### What the launcher does

- Checks the selected game and Vodka files.
- If the build does not contain VISE or the plugin, downloads VISE Runner `0.6.0` and `CoopOnline.zip`, checks SHA-256 and puts the files in `%LOCALAPPDATA%\4PlayersCoop\Easy\runtime`.
- Creates a separate copy of Vodka in `%LOCALAPPDATA%\4PlayersCoop\Easy\vodka-<hash>-<hash>`.
- Copies VISE, the license and `plugins/coop_online.asi` there.
- Starts the game through this copy of Vodka.
- On the host's first launch, downloads `cloudflared` from GitHub and checks SHA-256.

### Where the files are

| Path | What is there |
| --- | --- |
| `%LOCALAPPDATA%\4PlayersCoop\Easy` | CoopEasy service folder |
| `...\Easy\paths.json` | Saved paths to the game and Vodka |
| `...\Easy\ui.json` | Selected UI language (new build) |
| `...\Easy\vodka.log` | Vodka launch log |
| `...\Easy\host-profiles\<id>\data` | Host save profile (new build) |
| `...\Easy\guest-profiles\<id>\data` | Guest save profile (new build) |
| `...\Easy\runtime` | Automatically installed VISE and plugin (if missing from the build) |
| `...\Easy\vodka-<hash>-<hash>` | Separate copy of Vodka with VISE and the mod |

### Update and removal

- To update, close the game and the launcher and replace `CoopEasy.exe` with the new version.
- To remove, close the game and the launcher and delete the `%LOCALAPPDATA%\4PlayersCoop\Easy` folder. Save the profiles you need before deleting.
- The launcher does not delete the original Vodka or its saves.

## Method 2 — one PowerShell block

The host and guest blocks are in [online/POWERSHELL.md](../../online/POWERSHELL.md) (in Russian). Each block:

- downloads `CoopOnline.zip` from the Alpha 1 release (access to the private repository is needed);
- checks the archive SHA-256 and VISE;
- installs VISE and the mod in `%LOCALAPPDATA%\4PlayersCoop\ConsoleAlpha1`;
- copies `data` from Vodka once;
- starts Vodka and the console client.

If the block already installed a different Vodka version, it continues to use the old copy in `runner`. To select Vodka `0.7.2`, use `CoopEasy`.

## Method 3 — manual CoopOnline installation

1. Download `CoopOnline.zip` from the [Alpha 1 release](https://github.com/kentos-1/4PlayersCoop-Online/releases/tag/v0.1.0-online-alpha.1) or build it from source.
2. Unpack the whole archive. The `_internal` folder must stay next to `CoopOnline.exe`.
3. Prepare a separate copy of Vodka with [VISE 0.6.0](https://github.com/letilav0/VISE/releases).
4. Copy **only** `plugins/coop_online.asi` to the `plugins` folder next to `vodka.exe`.
5. Start this copy of Vodka with the game. `vise.log` must contain the line `loaded plugin 'coop_online.asi'`.
6. Start `CoopOnline.exe` and keep the window open.

Do not enable a second network plugin at the same time.

## Save backup

Before the first launch, copy the Vodka saves folder to a safe place. Usually it is `dataDir\7952987A\saves` inside the Vodka folder or `%LOCALAPPDATA%\larp\data\7952987A\saves`. Check the exact path in the Vodka settings.

More about profiles: [Saves and profiles](Saves-and-Profiles.md).
