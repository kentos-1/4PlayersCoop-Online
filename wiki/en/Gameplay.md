# Gameplay

[Русский](../Gameplay.md) · [Home](Home.md) · [Quick start](Quick-Start.md) · [Troubleshooting](Troubleshooting.md)

## Preparation in the game

1. Load story mode.
2. Exit the vehicle.
3. Stand on flat open ground. The host should stand still.
4. Close the game menu.
5. Make sure all players loaded the same slot and are on the same map version.

## Create a room · host P1

1. Leave the invitation field empty.
2. Click **Create room**.
3. Wait until the **Copy** button becomes available.
4. Click **Copy** and send the link to your friends in a private message.

On the first launch, the launcher downloads `cloudflared` from GitHub and creates a temporary connection through Cloudflare. Access to GitHub and Cloudflare is needed. Do not publish the link: it is an invitation to your room.

## Join by link · guests P2–P4

1. Copy the whole invitation, including the part after `#`. You do not need to open it in a browser.
2. In `CoopEasy`, click **Paste**, then **Connect**.
3. If the host just created the room, wait a few seconds and try again.

The game starts automatically for everyone. Keep the `CoopEasy` window open until the end of the session.

## How to find each other

- When both players send a position, a guest can press **F6** in the game window to move to the host.
- P2, P3 and P4 have different points one and a half game units from the host.
- Do not use **F6** in a building or near a cliff: the mod does not check the surface.
- Have the host stand still while the guest walks past and turns around. Then swap roles.
- Check on both screens that you see a moving character, not only a marker.

## Launcher statuses

| Status | Meaning |
| --- | --- |
| `waiting for plugin` | No fresh response from the game part. Wait for the world to load or check `vise.log` |
| `waiting for free on-foot mode` | Game ticks are present, but the position is not sent. Exit the vehicle and close the menu |
| `in game` | The client received a local position |
| `Sending position: N/4` | This many slots are sending coordinates now |
| `Nearby: N` | The mod reported a character copy update. This does not guarantee that the model is visible |

The status line in the new build shows the slot, status, number of players sending a position and number of copies nearby.

## Reconnecting

- **Without restarting the game:** click **Disconnect** and keep the launcher open. Then click **Create room** or **Connect** again.
- **If you closed the launcher:** close the game before starting again.
- **If the host disconnected:** the room closes for everyone. A new room and a new link are needed.
- After the room restarts, the old link does not work.

## Exit

1. Click **Disconnect** or close the launcher.
2. Close the game separately.
3. When the host exits, all guests disconnect.

## What to check in Alpha 1

- The host stands still while the guest walks and turns.
- Then swap roles.
- Disconnect the guest and check that the copy disappears.
- Connect the guest again.
- End the room from the host.

More about limits: [Limitations](Limitations.md).
