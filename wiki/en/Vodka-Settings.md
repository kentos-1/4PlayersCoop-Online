# Vodka settings

[Русский](../Vodka-Settings.md) · [Home](Home.md) · [Installation](Installation.md) · [Saves and profiles](Saves-and-Profiles.md)

## Version check

The new `CoopEasy` build requires Vodka `0.7.2`. The version is checked from the selected `vodka.exe`, not from the folder name.

Check manually:

```powershell
& 'C:\path\to\Vodka\vodka.exe' --version
```

The command must print a line like `vodka 0.7.2`. If another version is selected, the launcher shows an error and does not start the game.

## Where settings come from

Before each new game launch, `CoopEasy` reads this file:

```
%APPDATA%\app.skuza.vodka\launcher-config.json
```

Settings apply only if the `paths.larpExe` field in this file matches the selected `vodka.exe`. If the file is missing or belongs to another Vodka, default values are used.

## What is imported

These values are taken from the Vodka settings:

- shader cache path (`cacheDir`);
- data and saves path (`dataDir`);
- console (`series-s` or `series-x`);
- resolution, memory budgets, thread count;
- rendering options: DLSS, FSR, XeSS, Streamline, MFG Unlocker;
- controls and key bindings;
- game language, VSync, weather, DualSense and other toggles;
- mods folder, overlay theme, skip intro.

Shader preparation and Vodka launcher window behavior options do not start separate actions in `CoopEasy`.

## F10 settings

The files `dataDir\7952987A\settings.ini` and `menu_style.ini` are updated in a separate `CoopEasy` profile before launch.

- Original Vodka configs are not changed.
- Existing `CoopEasy` saves are not overwritten.
- F10 changes made in multiplayer stay in the `CoopEasy` profile until the next import from Vodka.

## Shader cache

The cache is shared with the selected Vodka. The path comes from its launcher settings if the same EXE is selected there. Otherwise `LARP_CACHE_DIR`, the `cache` folder next to the original Vodka or `%LOCALAPPDATA%\larp\cache` is used.

Prepared shaders are not copied or deleted. After changing the game version, driver or graphics settings, more compilation may be needed.

## How to apply new settings

1. Close the game.
2. Change settings in Vodka or in `CoopEasy`.
3. Start the game again through `CoopEasy`.

Reconnecting to a room does not change parameters of a running process.

## Errors

| Message | What to do |
| --- | --- |
| `Выбрана Vodka X. Нужна 0.7.2` (Vodka X selected. 0.7.2 needed) | Select `vodka.exe` from Vodka `0.7.2` |
| `Не удалось определить версию Vodka` (Could not determine Vodka version) | Check that you selected `vodka.exe`, not `vodka-launcher.exe` |
| `Не удалось прочитать настройки Vodka` (Could not read Vodka settings) | Check the `launcher-config.json` file or delete it |
| `Некорректные настройки Vodka` (Invalid Vodka settings) | Fix the JSON in `launcher-config.json` |
| `Не найден MFG Unlocker` (MFG Unlocker not found) | Select an existing file in the Vodka settings or disable MFG Unlocker |
