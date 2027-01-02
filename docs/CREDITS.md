# Credits & third-party notices — QuantumAI Arena

**Engine:** [Ikemen GO](https://github.com/ikemen-engine/Ikemen-GO) — MIT. Built from a pinned commit by the release workflow; the engine's `LICENCE.txt` ships beside the binary as `LICENSE-Ikemen-GO.txt`.

**Lifebars, hit effects, system sounds, movelist glyphs, lifebar fonts:** from the [Ikemen GO Screenpack](https://github.com/ikemen-engine/Ikemen-GO-Screenpack), Creative Commons Attribution 3.0 Unported:
- Lifebar assets and motif sounds — Ohmga Shironeko, SuperFromND
- Lifebar messages, rank backgrounds, action icons — President Devon, Rurouni
- Command-list glyphs, order-select icons — Rurouni
- Dizzy, guard-break, tag-switch effects — Shiyo Kakuge
- Lifebar voice lines — Miguel Young

Files: `data/fight.def`, `data/fight.sff`, `data/fight.snd`, `data/fightfx.air`, `data/fightfx.sff`, `data/gofx/`, `data/common.snd`, `data/system.snd`, `data/glyphs.sff`, `data/arena/fonts/`. In `fightfx` the ground dust and landing rings (60, 61, 62, 120) are our own (`tools/dustforge.py`).

Deliberately **not** used: Elecbyte's Kung Fu Man characters, Elecbyte stages and the MUGEN bitmap fonts (CC BY-NC — non-commercial).


**Music** (`sound/`): most tracks by **Tanner Helland** ([free-music](https://github.com/tannerhelland/free-music)), licensed [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/): Destiny, Dark Knight, Find You (march remix), Syntheticity, Assault on Mist Castle, Defiance, Retribution, King of the Desert, Thugs, Reign of Anarchy, March of the Zargansk, Ominosity, Unknown, Daybreak, The Forest Awakes, Cyaron's Gate, Fate, Crossroads, The Journey (Kroc's Theme), Now or Never, Faith, Deeper, Tiberian National Anthem, Wild Waters. Re-encoded to Ogg Vorbis and loudness-normalised; otherwise unchanged. Six more tracks by **Kevin MacLeod** ([incompetech.com](https://incompetech.com)), licensed [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/): "Magistar", "Arcadia", "Five Armies", "Truth of the Legend", "All This", "Ascending the Vale". Re-encoded to Ogg Vorbis and loudness-normalised; otherwise unchanged. Which track plays where: `tools/music.py`; per-file list: `sound/CREDITS.txt`.

**Announcer** (`data/arena/voice.snd`: "Choose your character", "Prepare yourself", "Arcade mode", "Story mode", "Survival mode" and others): from **Kenney**'s [Voiceover Pack (Fighter)](https://kenney.nl/assets/voiceover-pack-fighter), [Creative Commons CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (no attribution required; credited with thanks). Converted to mono WAV and loudness-matched by `tools/voiceforge.py`; otherwise unchanged.

**RAR unpacking (fighter import):** [rardecode](https://github.com/nwaples/rardecode) by Nicholas Waples, BSD 2-Clause licence (`external/rardecode.LICENSE.txt`); compiled into the game executable.

**Controller mappings:** [SDL_GameControllerDB](https://github.com/mdqinc/SDL_GameControllerDB), zlib licence (`external/gamecontrollerdb.txt`, `external/gamecontrollerdb.LICENSE.txt`).

**Fonts:** Open Sans — Steve Matteson; Cinzel — Natanael Gama (static Bold/Black instances made from the variable font in [google/fonts](https://github.com/google/fonts/tree/main/ofl/cinzel), with overlapping strokes merged by `tools/fontfix.py`). Roboto — Christian Robertson / The Roboto Project Authors (narrow Medium and Bold instances made from the variable font). All SIL Open Font License 1.1 (`font/Open_Sans/LICENSE.txt`, `font/Cinzel/LICENSE.txt`, `font/Roboto/LICENSE.txt`).

**Menu icons** (`art/ui/icons/`, drawn into `data/arena/neon.sff` and `menu.sff`): [Material Design Icons](https://pictogrammers.com/library/mdi/) by Pictogrammers and contributors, Apache License 2.0 (`art/ui/icons/LICENSE`). The joystick of Arcade Mode is our own.

**Key art and icon** (`branding/`): QuantumAI Arena key art supplied by the QuantumAI project.

**Character artwork for all forty-seven fighters** (`art/<id>/`; AXIS, Bulwark, Cipher, Volt, Yosef ben Ephraim, Lior ben Iftah, Israel, Super Stuntz, Shoshana, The Sitra Achra, The Satan, Nephilim, Angel of Death, General Theodore, Archangel Michael, Archangel Gabriel, Archangel Raphael, Archangel Uriel, Metatron, Lilith, Cain, Noah, Pharaoh Ramses, General Titus, King Nimrod, Moses, King David, Goliath The Philistine, Samael, Shemyaza, Kokabiel, Azazel, Armilus, Queen Makeda, Samson, King Jeroboam, King of Cush, King Achish, King Shaul, Yehuda Maccabee, King Antiochus IV Epiphanes, King Solomon, Ashmedai, King Agag, Lot, Delilah, Rossella): supplied by the QuantumAI project; backgrounds removed with [rembg](https://github.com/danielgatis/rembg) (MIT) at build time on the developer's machine. Nothing from rembg ships with the game. The in-fight sprites are cut from the same artwork by `tools/rigforge.py`, which uses [OpenCV](https://opencv.org) (Apache 2.0) and NumPy at build time only.

**Everything else** (the character rigs and move sets; the HD stage paintings in `art/stages-hd/` (supplied by the project owner) and their animation layers (Gates of Gehenna, On the Ledger, Event Horizon, Genesis Eruption, The Temple); the Arena screenpack art (the metal and neon interface); `tools/`) is original QuantumAI work generated by the tools in this repository.

**Wallet link and Arena Shop.** The game's wallet code (engine patch 0004) uses only the Go standard library; its BLAKE2b, Keccak-256, bech32, CBOR and secp256k1 routines follow RFC 7693, FIPS 202 / the original Keccak submission, BIP-173, RFC 8949 and SEC 2, and are written for this project. Holdings are read from the public [Koios](https://koios.rest) API and an Ethereum JSON-RPC endpoint (default: PublicNode); the IPFS gateway default is ipfs.io. The Arena Shop (`tools/arena-shop/`, not shipped with the game) uses [PyCardano](https://github.com/Python-Cardano/pycardano) (MIT), [PyNaCl](https://github.com/pyca/pynacl) (Apache 2.0) and the [Blockfrost](https://blockfrost.io) API. Wallet extensions are the player's own; the game talks to them only through the CIP-30 and EIP-1193 standards.
