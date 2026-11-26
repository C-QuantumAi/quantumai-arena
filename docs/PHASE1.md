# Phase 1 status — Arena core

Gate 1 target: a stranger installs it on Windows and on a Mac, plays 10 rounds of
Arcade and 2v2, and nothing crashes.

## Done (verified by running the engine headless under Xvfb with software OpenGL)

- Ikemen GO builds from the pinned commit; our content loads with **zero engine
  warnings** (every required animation present, SFFv2 PNG32 sprites, fonts found).
- 1v1 CPU-vs-CPU match on each stage completes, hits land, round is judged and
  logged (`-log`).
- 2v2 simul (4 fighters) match completes with team lifebars and combo counter.
- Title screen renders the Arena motif (logo, menu, chips, footer) at 1920×1080 (16:9).
- Four fighters: full standard animation set (100 actions each, ~180 sprites),
  6 standing / 2 crouching / 2 air normals, throw, dash, backdash, air jump,
  two specials (archetype-specific: projectile, rising strike, command grab,
  3-hit dash), a one-bar super, win quotes, AI on `AILevel`.
- Three stages with camera bounds and shadows.
- Release workflow: Windows (MSYS2), macOS (Homebrew, deployment target 13),
  Linux; optional Authenticode signing via secrets; SHA-256 per package;
  GitHub release on `v*` tags.

- **Fighting-game systems** (verified in-engine with scripted inputs): Modern
  one-button specials (states 1000/1100/1200/3000/3100 reached from the Special
  button), parry (state 710 against a live opponent in Versus), Rage and Rage Art
  (3050 → 3000, once per round), Tag mode with assists (3 fighters on screen,
  partner swap), a different Finisher cinematic per fighter.
- **Story Tower**: chapter cards, fights with the scripted fighters and stages,
  chapter-clear rewards, return to the title menu on quit or game over.
- **The Vault**: credits awarded after a human-played match (match / win /
  perfect / finisher / parries), skins bought and equipped per fighter, the
  equipped skin worn in Arcade, Training and Story fights, record screen.

- **Brawl Room** (4-player free-for-all, Smash-style): full matches of 4 CPUs
  and of a scripted human with CPUs on Sky Ledger. Covered: damage %, KOs off the
  sides and top and into the pit, respawns, eliminations, the right winner,
  results and credits, platforms (standing, landing, dropping off), the drifting
  top pad, camera zoom, items dropping, CPU and human pick-up and throws
  (ground and air). Regular 1-vs-1 checked unchanged with the patched engine.
  All twelve Brawl stages were run with 4 CPUs at 1920×1080 and the stage-select
  screen checked. Verified from the engine log: the orbiting shards trace their
  circle, Paper Isle's clouds vanish and return, the Block Run lifts move with
  weight, Magma Core's magma rises on schedule and launches fighters standing in
  it, laser and drone hazards appear where expected, and every hazard sits at its
  stage position. The camera zooms in when the fighters bunch up and out as they
  spread.

## Placeholder / not yet done

- **Art.** Sprites are procedural stick-figure placeholders with per-character
  silhouettes and colours. They are functional (boxes follow limbs) but they are
  not the final look. Hand-off: see README "Replacing the placeholder art".
- **Sound.** Characters have no voice/hit sounds of their own; the common
  hit/guard/super sounds from the CC-BY screenpack are used. No music.
- **Arcade intros/endings, storyboards.** None. The Story Tower tells its story
  with text cards, not illustrated storyboards.
- **QAI Credits** are local and can be edited in the save file. A $QAI wallet
  link would need server-side validation and is a Phase 2 item.
- **Resolution.** Everything is 16:9 and drawn for 1920×1080: the motif and stages
  are 427×240 units at 4.5 px per unit; 4K screens get a smooth 2× upscale. The game
  opens at 1920×1080 full screen (change it in Options → Video Settings).
- **Controllers.** Customisable controls are done (see [CONTROLS.md](CONTROLS.md)),
  and controller types are detected automatically. Tested here with a synthetic
  keyboard and simulated Xbox / DualSense / fight-stick reports only. Real pads over
  USB and Bluetooth, light bar / LEDs, rumble, and the two engine patches still
  need a hands-on test on Windows and macOS.
- **Signing.** Builds are unsigned until the certificate secrets are added
  (reuse the Vault's cert or buy one for the game).
- **Movesets.** Full basic set, chains, cancels, launcher air combos, signature combo, 3 specials, super and a 3-bar finisher per fighter. Each fighter was verified in-engine with scripted inputs. Combos are confirmed by the engine's own hit counter, e.g. LP>MP>HP>special = 4 hits, MP>super = 6, chain>finisher = 11.
- **Brawl tuning.** Knockback, blast zones, the CPU recovery and every stage
  hazard (damage, timing, strength of the wind and lifts) are first-pass numbers;
  nobody has played them by hand yet. CPU fighters don't avoid hazards. Items are
  thrown by our eleven fighters only.
- **Balance.** Yosef is deliberately the top fighter in life, attack, defence and speed, with Lior second. Numbers are first-pass and there is no combo damage scaling yet. Nothing has been play-tested by a human.

## Stages and effects

- Five layered, animated original stages plus Third Heights (3D, CC BY 3.0). All render here (software OpenGL) at 60 fps. Third Heights is the heaviest (a 12 MB model), so test it on a low-end laptop.
- Effects: zoom (super/finisher), afterimages, accent sparks, dust. The super and finisher command windows are 30 ticks (Kung Fu Man's standard).

## Imported fighters

- The drop-in importer (patch 0003) was tested here with Kung Fu Man as a stock zip, a copy with broken file-name case and 9,999 life, a stage-only zip and a malicious zip-slip archive. All behaved as designed. RAR unpacking was tested against libarchive's RAR test corpus (RAR 2.9/4/5, solid, split archives, Unicode names; encrypted and corrupt archives are reported, never crash). Whole-build import was tested with a mock MUGEN compilation: a screenpack-specific select.def, grouped, loose and nested fighters, duplicate folder names, files shared from data/ and sound/, root-relative stage paths. A 400-fighter / 60-stage build was imported as a .zip and again as a folder, and survived a simulated game update. Real community characters vary a lot. Some use features the importer can't adjust, and the log will show those.
- Imported fighters don't get Arena's one-button Throw (their own throw inputs still work). On the select screen, Throw cycles slot cells.
- Large imports were tested with 427 packages: all installed with the window responsive, and the game starts in under 6 s here.
- Select strip for big rosters (patch 0008): the layout rules are unit-tested for 1 to 5,000 fighters (strip never above the portrait band, never off screen, shared-cell grouping fits), but the rendered screen has **not** been checked in-engine with a 1,500-fighter import yet. Do that on Windows/macOS before release: all portraits and names visible, cells readable, Throw cycles a shared cell.

## Known cosmetic issues

- Large select portraits of imported fighters (e.g. MUGEN's 120×140 faces at a high localcoord) can run behind the fighter strip or past the top of the screen.


- Lie-down pose is stiff; shadows of lying fighters look wide.
