# Saves and profiles

[Русский](../Saves-and-Profiles.md) · [Home](Home.md) · [Vodka settings](Vodka-Settings.md) · [Limitations](Limitations.md)

The new `CoopEasy` build stores host and guest saves in separate profiles. Saves from normal Vodka and previous sessions are not overwritten.

## Host profile

- On the first launch, saves from `dataDir\7952987A\saves` in the selected Vodka are copied to `%LOCALAPPDATA%\4PlayersCoop\Easy\host-profiles\<id>\data`.
- The source is found from the Vodka config, then `LARP_DATA_DIR`, the portable `data` folder or `%LOCALAPPDATA%\larp\data`.
- Later launches use the same co-op profile, including progress saved by the host.
- The old `Easy\data` folder stays on disk, but it is not imported automatically.

## Guest profile

- A guest receives an immutable starting snapshot of the host's saves through the invitation and the same Cloudflare tunnel.
- Each new launch creates `%LOCALAPPDATA%\4PlayersCoop\Easy\guest-profiles\<id>\data`.
- The guest's normal Vodka saves and saves from past sessions are not replaced.
- F10 graphics settings come from the guest's local Vodka.

## Snapshot rules

- The snapshot is created **before the host's game starts**, not from its current memory state.
- Everyone must load the same slot, usually "Continue". Forced slot selection inside the game is not implemented yet.
- New host saves get into the snapshot only after the host's game restarts.
- A guest with the game open must close it if the snapshot is different. The launcher does not replace files of a running game.
- If the transfer fails, the game does not start.
- Only `saves` files are sent: up to 64 MB and 4096 files. SHA-256 is checked, and unpacking goes into a new profile.
- The tunnel and invitation also give access to these saves. Send the invitation only to trusted people.

## What it does not do

- This is shared **starting progress**, not game event sync.
- Co-op missions, vehicles, NPCs and interactions are not implemented yet.
- Guest progress is not merged with host progress.
- New guest saves stay in the guest profile.

## Backup and reset

Before experiments, copy the `%LOCALAPPDATA%\4PlayersCoop\Easy\host-profiles` or `guest-profiles` folder to another place.

To start with a clean host profile, close the game and the launcher, save a copy of the `host-profiles` folder and delete the needed profile. On the next launch it is created again from the selected Vodka saves.

## Compatibility requirements

For automatic save transfer, the new `CoopEasy` build is needed on both the host and the guests. The old `CoopEasy.exe` Alpha 1 and the `CoopOnline.exe` console client do not use this mechanism.
