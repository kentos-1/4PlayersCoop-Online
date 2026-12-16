# Troubleshooting

[Русский](../Troubleshooting.md) · [Home](Home.md) · [Gameplay](Gameplay.md) · [Limitations](Limitations.md)

## Common problems

| What you see | What to do |
| --- | --- |
| The room is not created | The host needs access to GitHub and Cloudflare. Check the connection and create the room again |
| The invitation does not work | Ask for a fresh link. After the room restarts, the old link does not work |
| The game does not start | Check the game and Vodka paths. Open `%LOCALAPPDATA%\4PlayersCoop\Easy\vodka.log` |
| `Выбрана Vodka X. Нужна 0.7.2` (Vodka X selected. 0.7.2 needed) | Select `vodka.exe` from Vodka `0.7.2` |
| `Не удалось определить версию Vodka` (Could not determine Vodka version) | `vodka-launcher.exe` or another file is selected. Select `vodka.exe` |
| `Не совпала контрольная сумма VISE 0.6.0` (VISE 0.6.0 checksum mismatch) | The downloaded archive is damaged. Check the internet and start again |
| `Не совпала контрольная сумма мода` (Mod checksum mismatch) | The downloaded archive is damaged. Check the internet and start again |
| `Ожидание плагина` (Waiting for plugin) | Wait for compilation and world loading. Check `vise.log` |
| `Рядом`, but only a marker is visible | The status does not guarantee that the model appears. Check the game versions and check `vise.log` |
| `lost replica identity` in `vise.log` | Restart the game |
| `Комната не найдена` (Room not found) | The host closed the room or the link is outdated. Create a new room |
| `Комната заполнена` (Room is full) | The room already has four players |
| `Хост отключился` (Host disconnected) | The host closed the room. A new room is needed |
| `Ретранслятор занят` (Relay is busy) | Try to connect again in a few seconds |
| `Ретранслятор не отвечает` (Relay does not respond) | Check the internet and try again |
| `У комнаты другое сохранение` (The room has different saves) | Close the game and connect again |
| `Нет сохранений хоста` (No host saves) | The host must save the game in Vodka first |
| `Сохранения меняются` (Saves are changing) | Finish saving and start again |
| `Сохранения превышают 64 МБ` (Saves exceed 64 MB) | Reduce the save size or start with a clean slot |
| `У хоста нет снимка сохранения` (Host has no save snapshot) | Update `CoopEasy` on the host to the new build |

## Where to find logs

| File | Location |
| --- | --- |
| `vodka.log` | `%LOCALAPPDATA%\4PlayersCoop\Easy\vodka.log` |
| `vise.log` | Next to the `vodka.exe` copy in `%LOCALAPPDATA%\4PlayersCoop\Easy\vodka-<hash>-<hash>\vise.log` |
| `vise.log` of the console client | `%LOCALAPPDATA%\4PlayersCoop\ConsoleAlpha1\runner\vise.log` |

In `vise.log`, look for the line `loaded plugin 'coop_online.asi'`. It confirms that the plugin loaded, but not that a player appeared.

## Mod statuses

| Line in `vise.log` | Meaning |
| --- | --- |
| `waiting for gameplay camera` | Waiting for the gameplay camera |
| `waiting to exit vehicle` | You need to exit the vehicle |
| `on foot, pose ready` | Coordinates are ready, but this does not mean there is a server connection |
| `vehicle check unavailable` | VISE could not check the vehicle; position sending is paused |

## Connection close codes

| Code | Meaning |
| --- | --- |
| `4000` | Invalid frame |
| `4001` | Incompatible protocol version |
| `4002` | Room not found |
| `4003` | Room is full |
| `4004` | Host disconnected |
| `4005` | Player did not respond in time |
| `4006` | Relay is busy |
| `4007` | Too many updates |
| `4008` | Host has no save snapshot. A new CoopEasy version is needed |

## Check without the game

You can check the connection with a friend before starting the game with the `CoopOnline.exe` console client:

```powershell
.\CoopOnline.exe
```

- Item **4** — host a check through Cloudflare.
- Item **5** — guest check.
- Item **6** — mod check with one running game and three local copies.

More details: [online/README.md](../../online/README.md#проверка-с-другом-до-запуска-игры) (in Russian).

## If nothing helped

Collect this for a report:

- game and Vodka version;
- the last lines of `vodka.log` and `vise.log`;
- the error text from the `CoopEasy` window;
- the steps after which the error appeared.

Do not attach the invitation or personal data.
