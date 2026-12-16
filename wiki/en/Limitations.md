# Limitations

[Русский](../Limitations.md) · [Home](Home.md) · [Gameplay](Gameplay.md) · [Troubleshooting](Troubleshooting.md)

## What is synced

Only **on-foot** character coordinates and heading. P1 collects P2–P4 positions and sends a shared snapshot 20 times per second.

## What is not synced

- appearance and animations;
- vehicles;
- collisions between players;
- NPCs and pedestrians;
- events, items and interactions;
- health;
- missions and story;
- time and weather;
- saves and progress.

Do not expect to play the story together.

## Alpha 1 status

- Connections from different PCs and character visibility are not confirmed yet.
- The mod requests copy creation within 120 game units and removal beyond 150.
- Creation through `VISE::_CREATE_PED` needs a supported VISE build for game `1.0.2.1`.
- If the game does not confirm creation within 15 seconds or the mod loses copy ownership (`lost replica identity`), only a marker remains for that slot until the game restarts.
- The mod does not take control of a character marked as a mission object. If the game gives this status to an already created copy, the mod stops changing and removing it; the model may stay in the world.
- Compatibility with Vodka `0.7.2` still needs a check by running the game.

## Network and security

- The host needs access to GitHub and Cloudflare.
- The room address is temporary; Cloudflare availability is not guaranteed.
- Cloudflare terminates TLS and can see the transferred data. There is no end-to-end encryption between players.
- The invitation gives access to the room and the host's starting saves. Do not publish it.
- There is no identity check, protection against coordinate spoofing or room creation authorization.
- When the host exits, the room closes for everyone.
- The relay keeps up to 128 rooms in memory. A server restart breaks sessions.
- Up to three guests can download saves at the same time.

## Saves

- Only the host's starting save snapshot is sent, up to 64 MB and 4096 files.
- The snapshot is created before the host's game starts. New host saves get into the snapshot after the host's game restarts.
- Forced slot selection inside the game is not implemented. Everyone must load the same slot.
- Guest progress is not merged with host progress.

## Other

- The game and Vodka are not included.
- The project is independent and not affiliated with Rockstar Games or Take-Two Interactive.
- License: GPL-3.0-or-later.
