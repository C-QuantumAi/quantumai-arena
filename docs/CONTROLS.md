# Controls — QuantumAI Arena

Every button can be rebound, for keyboard and for controllers, by every player.
You can do it from the title screen or in the middle of a match, and the changes
are saved to `save/config.ini`.

## Where to change them

| From | Path | Saved |
|---|---|---|
| Title screen | **Controls** | when you leave the screen |
| During a match | **Esc** (or the Pause Menu button) → **Controls** → Keyboard / Controllers | when you leave the key screen |
| Options | Options → Controls | on "Save and Return" (stock engine behaviour) |

The **Controls** screen contains:

| Row | What it does |
|---|---|
| Setup and Tutorial | the first-start screen again: what is plugged in, what every key does, and the tutorial |
| Keyboard | rebind keys for Players 1–4 (Tab = next pair of players) |
| Controllers | rebind controller buttons for Players 1–4 |
| Stick + D-pad | **On**: the analog stick and the D-pad both move you, whichever one a direction is bound to. **Off**: only the bound input works (stock engine behaviour) |
| Button Assist | a one-frame input buffer that makes two-button presses (like the backup throw) easier |
| Left+Right Held | what happens when opposite directions are held at once: Cancel out (default, tournament standard), Last pressed, First pressed, Fwd/Up wins, Both count |
| Stick Sensitivity | how far the stick has to move before it registers (10–95 %, default 50 %) |
| Trigger Sensitivity | how far LT/RT have to be pressed (10–95 %, default 50 %) |
| Reset to Arena Layout | restores everything on this page to the tables below |

### Rebinding a key

1. Highlight the action (for example "Light Punch") and press Enter or a confirm button.
2. Press the new key or button.
3. To clear a binding, press **Backspace** while waiting for input. The action is then shown as "Not used".

**Set All** (F1 for Player 1, F2 for Player 2) walks you through every action in order.

If two actions share a key, both are shown in red. Keyboard and controller bindings are independent of each other and work at the same time, so a player can use either.

## Default layout

### Keyboard

| Action | Player 1 | Player 2 |
|---|---|---|
| Up / Down / Left / Right | W / S / A / D | Arrow keys |
| Light / Medium / Heavy Punch | U / I / O | Numpad 7 / 8 / 9 |
| Light / Medium / Heavy Kick | J / K / L | Numpad 4 / 5 / 6 |
| Throw | Space | Numpad 0 |
| Special (Modern) | P | Numpad + |
| Start | Enter | Numpad Enter |
| Pause Menu | Esc (fixed) | Esc (fixed) |

**Picking a fighter:** Enter picks, and so does any punch or kick key. When one person is choosing (Arcade, Story Tower, Training, Survival), the arrow keys and WASD both move.

**Your keyboard:** the letters in this table are the ones on a US keyboard. On other keyboards the game uses the keys in the same place: on a French one, for example, movement is Z Q S D. It finds this out by itself.

### Two people, one computer

In Versus, Co-op and the Brawl Room the game gives each player a device and says so under the fighters:

| Plugged in | Player 1 | Player 2 |
|---|---|---|
| Two controllers | first controller | second controller |
| One controller | the controller | the keyboard (Player 1 keys above) |
| Keyboard with a number pad | W A S D side | arrows and number pad |
| Keyboard without a number pad | left half (below) | right half (below) |

**Tab** on the fighter select swaps the two. This is only for that match: your own key settings are put back afterwards. Keys you change in the pause menu during such a match are kept for next time.

| Keyboard without a number pad | Left half | Right half |
|---|---|---|
| Move | W A S D | arrow keys |
| Light / Medium / Heavy Punch | R / T / Y | U / I / O |
| Light / Medium / Heavy Kick | F / G / H | J / K / L |
| Throw | V | N |
| Special (Modern) | B | M |
| Pick / Pause | F / 1 | Enter |

The game takes a keyboard for one without a number pad until a key on it is pressed for the first time (on the setup screen, or at any time).

**In the pause menu,** Enter chooses the highlighted row. Esc, or Options / Start on a controller, closes the menu.

Players 3 and 4 have no keyboard keys by default and are expected to use controllers.

### Controllers — detected automatically

**In menus:** only **A / Cross** (or Start) confirms, including picking a fighter, and **B / Circle goes back**; X / Square and Y / Triangle no longer select anything in menus (leave a menu, deselect a fighter or option). The View / Share / Create button also goes back. On the keyboard, Esc goes back as before.

Plug in or pair a controller (USB or Bluetooth) and the game works out what it is, sets it up for that player, and shows a notice at the bottom of the screen, e.g. *"P1: DualSense (Bluetooth) connected · PlayStation layout set"*. It works on the title screen, in menus and mid-match.

The layout is by **button position**, so it feels the same on every pad. Only the names change:

| Action | Xbox | PlayStation | Nintendo Switch |
|---|---|---|---|
| Move | D-pad **and** left stick | D-pad **and** left stick | D-pad **and** left stick |
| Light / Medium / Heavy Punch | X / Y / RB | Square / Triangle / R1 | Y / X / R |
| Light / Medium / Heavy Kick | A / B / RT | Cross / Circle / R2 | B / A / ZR |
| Throw | LB | L1 | L |
| Special (Modern) | LT | L2 | ZL |
| Start | Menu | Options | Plus |
| Pause Menu | Menu (Start) or View | Options or Create (PS5) / Options or Share (PS4) | Plus or Minus |

What each type gets when it's detected:

| Detected as | Examples | Set up |
|---|---|---|
| **Xbox** | Xbox Series X\|S, Xbox One, Xbox 360, Elite | Xbox button names; rumble on; player number on the Xbox 360 ring |
| **PlayStation** | DualSense, DualSense Edge, DualShock 4, DualShock 3 | PlayStation button names; rumble on, including over Bluetooth; **light bar in the player's colour** (P1 blue, P2 gold, P3 green, P4 purple); player-number LEDs on DualSense |
| **Nintendo** | Switch Pro Controller, Joy-Con pair | Nintendo button names, laid out by position; rumble on; player LEDs |
| **Arcade stick / hitbox** | Hori, Qanba, Victrix, Razer Panthera/Kitsune, Snack Box … | the host pad's names; rumble off (sticks have no motors); Stick + D-pad on, so the LS/DP/RS switch doesn't matter |
| **Generic** | other pads in SDL_GameControllerDB | readable generic names; rumble on if the pad has it |

**Your own bindings are kept.** A player's layout is only replaced when a *different type* of controller shows up for them (e.g. P1 switches from an Xbox pad to a DualSense). Re-connecting the same type, or a Bluetooth pad waking from sleep, keeps any custom rebinding. The detected type per player is remembered in `save/arena-controllers.lua`.

**Controls → Connected Controllers** lists what is plugged in for each player: model, USB or Bluetooth, battery level and the layout in use. **Auto-detect Type** turns the automatic setup off, if you would rather manage every binding yourself.

**Button Names** (Auto / PlayStation / Xbox / Nintendo) sets which names the Controllers screen shows. **Auto** uses each player's detected controller; a player with no controller of their own gets the names of the controller that is connected. Pick a family to force its names, for example when a tool presents your pad as a different kind of controller.

When only one controller is connected and it landed on another player's slot (this happens when it connects after another device), it is moved to Player 1 automatically.

Controller *n* (in the order they were connected) is Player *n*.

#### Connecting

| | Windows 10/11 | macOS 13+ |
|---|---|---|
| Xbox Series / One (USB or Bluetooth) | ✓ | ✓ |
| Xbox 360 wired | ✓ | needs a third-party driver |
| Xbox 360 wireless | ✓ with the Xbox wireless receiver | — |
| DualSense / DualShock 4 (USB or Bluetooth) | ✓ | ✓ |
| DualShock 3 | USB ✓; Bluetooth needs the DsHidMini driver | USB only |
| Switch Pro / Joy-Con (USB or Bluetooth) | ✓ | ✓ |

Pair Bluetooth pads in the system's Bluetooth settings first (DualSense/DualShock 4: hold **PS + Create/Share** until the light flashes; Xbox: hold the **pair** button on top; Switch Pro: hold the **sync** button on top), then start the game, or connect them while it is running.

Steam users: if Steam Input is on for the game, Steam presents every pad as an Xbox controller, so you will see Xbox button names. Turn Steam Input off for QuantumAI Arena to get PlayStation or Nintendo names, or set **Button Names** to PlayStation. The same goes for DS4Windows and similar tools, which present a PlayStation pad as an Xbox 360 controller.

Controller recognition uses SDL_GameControllerDB (`external/gamecontrollerdb.txt`, zlib licence), which covers more than 2,000 pads, fight sticks and hitboxes. To add a pad that isn't recognised, append its SDL mapping line to that file.

## Modern controls (one-button specials)

Every fighter can be played two ways at once, with no setting to switch:

| | Classic | Modern (Special button) |
|---|---|---|
| Special 1 | QCF + P | Special |
| Special 2 | QCB + K (grapplers: HCB + K) | Forward + Special |
| Special 3 | QCB + P | Back + Special |
| Super (1 bar) | QCF QCF + P | Down + Special |
| Finisher (3 bars) | QCF QCF + K | Down, Down + Special |

Modern inputs do the same damage as classic ones. Existing `config.ini` files get the Special button added on first start if its key is free.

## Parry, Rage and Rage Art

| | Input | |
|---|---|---|
| Parry | Medium Punch + Medium Kick | Press just before a hit lands (about a quarter second). A successful parry freezes the attacker, flashes white and gives you a third of a bar. Works against high, low and air attacks, not throws. |
| Rage | automatic | When your life drops to a quarter you glow red and hit harder. |
| Rage Art | Heavy Punch + Heavy Kick | Only while in Rage, once per round, no meter needed: a free super with extra damage. |

## Power Charge and Quantum Step

| | Input | |
|---|---|---|
| Power Charge | hold Light Kick + Medium Kick | Your aura flares and the Quantum gauge fills (about one bar every two seconds) for as long as you hold. You can be hit while charging. |
| Quantum Step | Medium Kick + Heavy Kick (hold Back to step back) | A short blink forward (or back) with an afterimage trail. You can't be hit while it lasts, and you can pass through your opponent. |

## Tag team and assists

Pick **Team Versus → Tag** (or start a Tag match) with two or more fighters per side.

| | Input |
|---|---|
| Call assist (partner jumps in, does a special, leaves) | Light Punch + Light Kick (6-second cooldown) |
| Tag partner in | Throw + Special |
| Tag the previous partner in | Back + Throw + Special |

## Brawl Room items

| | Input |
|---|---|
| Pick up an item (stand next to it) | Throw |
| Throw it forward | Throw |
| Lob it upward | hold Up + Throw |
| Spike it down (in the air) | hold Down + Throw |

Med Packs are used as soon as you touch them. Getting hit makes you drop what you're holding. Platforms: jump up through them, and walk off an edge to drop down.

## Throw

Every fighter has a one-button **Throw** (default Space / LB) at close range. The classic input still works too: hold towards or away from the opponent and press Light Punch + Medium Punch together.

## Notes

- **Debug keys are off.** Ikemen's developer hotkeys (Space refills life, F1–F12 and others) are disabled in the shipped `save/config.ini`, so Space can serve as Throw. Developers can re-enable them with `[Debug] AllowDebugKeys = 1` and `AllowDebugMode = 1`.
- **Stick + D-pad** (patch 0001) and **controller detection** (patch 0002) are small engine patches in `patches/`, which the release workflow applies to the pinned Ikemen GO commit. On an unpatched engine those rows show N/A or have no effect, and everything else still works.
- To reset everything, delete `save/config.ini` and copy it from a fresh download. You can also use **Reset to Arena Layout**.

## Training mode overlay

Training mode shows, over the stage: **inputs** (bottom left, numpad notation: 6 = forward, 4 = back, 2 = down, 8 = up, with the buttons held and how many frames), **frame data** for Player 1's last move (contact frame, frames until Player 1 can act, and +/- frame advantage on hit or block), and the **combo** readout (hits, damage, best combo). Press **F9** to cycle: everything, inputs only, frame data only, off.

## Time Attack and rival intros

- **Time Attack** is in the Extras menu next to Survival: clear the ladder as fast as you can (6 matches by default).
- **Rival intros**: some pairs have a stare-down before the round (a "RIVAL MATCH" banner, slow zoom and a tremor) about half the time they meet: Lior vs The Satan, Yosef vs The Sitra Achra, AXIS vs Cipher, Israel vs Super Stuntz, Volt vs Bulwark, Nephilim vs Bulwark, Angel of Death vs Lior, General Theodore vs Nephilim, Shoshana vs The Satan, Archangel Michael vs The Satan, Archangel Gabriel vs Nephilim, Archangel Raphael vs Angel of Death, Archangel Uriel vs The Sitra Achra, Metatron vs The Satan, Lilith vs Archangel Raphael, Cain vs Yosef, Noah vs Nephilim, Pharaoh Ramses vs Israel, General Titus vs Yosef, King Nimrod vs Noah, Moses vs Pharaoh Ramses, King David vs Goliath, Archangel Michael vs Shemyaza, Archangel Raphael vs Azazel, Archangel Uriel vs Kokabiel, Moses vs Samael, Lilith vs Samael, Nephilim vs Shemyaza, Yosef vs Armilus, King David vs Armilus, Queen Makeda vs General Titus, Queen Makeda vs Pharaoh Ramses, Samson vs King Achish, Samson vs Goliath, Samson vs Delilah, King Shaul vs King David, King Shaul vs King Agag, Yehuda Maccabee vs King Antiochus, King Solomon vs Ashmedai, King Solomon vs Queen Makeda, Lot vs King Nimrod, Rossella vs Shoshana, Rossella vs Super Stuntz, and more.

## Pause menu

Esc, Options / Start or Share / View pauses a fight; B / Circle is a fighting button and never opens it. **Continue**, **Restart Round** (this round again), **Restart Match** (the whole
match from round 1), Controls (including **Reset to Arena Layout**), Command List, Character Change and Exit.
**Reset to Arena Layout** is also in the title menu under Settings > Controls. It restores the keyboard and
controller buttons, Stick + D-pad, Button Assist, Left+Right handling and the stick / trigger sensitivity.
