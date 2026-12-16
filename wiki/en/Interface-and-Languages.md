# Interface and languages

[Русский](../Interface-and-Languages.md) · [Home](Home.md) · [Quick start](Quick-Start.md) · [Troubleshooting](Troubleshooting.md)

This description applies to the new `CoopEasy` build. The published `CoopEasy.exe` Alpha 1 has the old interface without language selection and without the **Launch game** button.

## Main window

| Element | What it does |
| --- | --- |
| **Settings** | Opens the window for paths and language |
| **Launch game →** | Starts the game in the host profile without creating a room |
| **Create room** | Creates a room, starts the game and prepares the invitation |
| **Connect** | Connects by invitation, downloads the host saves and starts the game |
| **Paste** | Pastes the invitation from the clipboard |
| **Copy** | Copies the ready invitation |
| **Disconnect** | Closes the connection but keeps the game open |
| **Session status** | Shows the current state and player positions |

## Settings window

1. Click **Settings** in the top right corner.
2. Select the UI language: **English** or **Русский**.
3. Select the files:
   - **Game file:** `game_scarlett_master.exe`;
   - **Vodka · main EXE:** `vodka.exe`, not `vodka-launcher.exe`.
4. Click **Save**.

The **Cancel** button keeps the previous paths and language. If the game is already running, paths cannot be changed: close the game first.

## File selection

In the file selection window you can:

- paste a path into the field and click **Open**;
- select a drive in the list on the right;
- go up one level with the **Up one level** button;
- open a folder with a double click or the Enter key;
- select a file and click **Select file**.

Only folders and the file with the needed name are shown.

## Languages

- The default UI language is English.
- The selected language is saved in `%LOCALAPPDATA%\4PlayersCoop\Easy\ui.json`.
- The language applies immediately after selection in the settings window.
- After the launcher restarts, the last selected language is kept.
- Technical paths, file names and game messages are not translated.

## Exiting the launcher

If the game is running, closing the window shows the question **Exit the launcher?**. The connection closes and the game stays open. To reconnect without restarting the game, use **Disconnect**.

## Settings files

| File | Contents |
| --- | --- |
| `%LOCALAPPDATA%\4PlayersCoop\Easy\paths.json` | Paths to the game and Vodka |
| `%LOCALAPPDATA%\4PlayersCoop\Easy\ui.json` | UI language |
