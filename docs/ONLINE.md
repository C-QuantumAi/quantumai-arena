# Playing online

QuantumAI Arena uses the Ikemen GO engine's netplay with rollback netcode: each
game runs on both computers, only the controller inputs travel over the
internet, and a late input is corrected a frame or two later instead of
freezing the match.

## Host or join

1. Both players install the **same version** of the game (the versions must match exactly).
2. The host chooses **Online → Host a Match**. The game waits for a connection.
3. The other player chooses **Online → Join a Match**, then **Add an Address** and
   types the host's address (an IP address such as `203.0.113.7`, or a name).
   Saved addresses are listed in the Join menu after that.
4. Once connected, both players see the online menu:
   - **Online Versus**: one against one; each player picks a fighter.
   - **Online Arcade (Co-op)**: both players fight through Arcade as a team.
   - **Online Survival (Co-op)**: both players as a team against an endless line of opponents.
   - **Leave** ends the session.

## The host's connection

The joining player connects to the host on **port 7500**: TCP for the
connection and UDP for the match itself. Pick one of these:

- **Open the port on the host's router.** Forward TCP and UDP port 7500 to the
  host's computer, and allow `QuantumAI_Arena` through the firewall when Windows
  asks. The joining player uses the host's public IP address (search "what is my IP"
  on the host's computer).
- **Or use a virtual LAN**, with no router changes: both players install the same
  one (Tailscale, ZeroTier or Radmin VPN), join the same network, and the joining
  player uses the host's address on that network.

Players on the same home network can use the host's local address (for example
`192.168.1.20`).

## Settings

In `save/config.ini`, section `[Netplay]`:

| Setting | Default | What it does |
|---|---|---|
| `ListenPort` | 7500 | TCP port to host on / connect to |
| `Rollback.Port` | 7500 | UDP port for the match |
| `Rollback.FrameDelay` | 2 | frames of input delay; raise it to 3 or 4 on a long-distance connection to get fewer rollbacks |
| `RollbackNetcode` | 1 | 0 switches back to delay-based netcode |

## What is different online

- Both fighters wear the **Plain** look (no edition aura), so the two computers
  draw exactly the same thing.
- Online matches don't pay QAI Credits.
- The Brawl Room, Story Tower and Boss Rush are offline only.

If a match ends with a "desync" message, both players should check that they run
the same version and have the same imported fighters and stages.
