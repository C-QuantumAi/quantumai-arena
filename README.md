# QuantumAI Arena

A free-to-play fighting game for the QuantumAI ($QAI) community.
**Inspired by Ikemen GO - QuantumAI Arena.** Windows and macOS downloads; plays
offline; online rooms arrive in Phase 2.

**Mature content, recommended for ages 17 and up:** violence, blood, demonic and occult
themes, suggestive themes. This is our own notice. The game has not been rated by the ESRB
or any other ratings board.

**Phase 1 (this repo):** engine fork + Arena screenpack + six original
fighters with painted HD art + three stages + CI builds. See
[docs/PHASE1.md](docs/PHASE1.md) for what is done and what is placeholder.

## Installing

| Platform | Download | What happens |
|---|---|---|
| Windows | `QuantumAI-Arena-Setup.exe` | Installs for the current user (no admin prompt) into `%LOCALAPPDATA%\Programs\QuantumAI Arena`. Adds Start Menu shortcuts (**QuantumAI Arena**, **Add Fighters folder**, **Uninstall**), an optional desktop shortcut, and an entry in *Settings → Apps*. |
| macOS | `QuantumAI-Arena-macOS.dmg` | Open it and drag the **QuantumAI Arena** folder onto **Applications**. The first time, right-click the app and choose **Open**. |
| Linux | `QuantumAI-Arena-Linux.zip` | Unzip and run `QuantumAI_Arena_Linux`. |

To update, run the newer installer over the old one. Saves, controller settings
and imported fighters/stages are kept, and the game puts imported fighters back
on the roster the next time it starts. Uninstalling removes the game but leaves
imported fighters and saves behind; delete the folder to remove them as well.
A portable `QuantumAI-Arena-Windows.zip` is still published for people who
prefer not to install.

## Roster

Yosef ben Ephraim is the strongest, fastest and most durable fighter in the game (most life, attack, defence, walk, run and jump); Lior ben Iftah is second in every one of those.

| Fighter | Archetype | Specials | Super (1 bar) | Finisher (3 bars) |
|---|---|---|---|---|
| **AXIS** | balanced, twin charged blades | Lattice Rise (QCF+P), Vector Kick — flying kick, 3 hits (QCB+K), Packet Burst — tumbling data cubes (QCB+P) | Full Audit | Root Access — X-cut storm, inverted screen, ends on one knee behind the planted blades |
| **Bulwark** | grappler, charged hammer and tower shield | Deadbolt (QCF+P), Vault Slam — command grab, lifted overhead and slammed down (HCB+K), Firewall Rush — shield charge through projectiles (QCB+P), Power Surge — a charge along the ground (QCF+K) | Lockdown | Total Lockout — unblockable grab, hammer slams that break the ground, ends on one knee behind the planted hammer |
| **Nephilim** | balanced, greatsword | Rune Cleave (QCF+P), Giant's Rise (QCB+K), Titan Charge — charge behind the blade, goes through projectiles (QCB+P), Rune Wave — a cut of light (QCF+K) | Fallen Kingdom | Last Judgement — launch and plunging blade, ends on one knee with the sword in the ground |
| **Angel of Death** | zoner, flaming greatsword | Soul Flame — projectile (QCF+P), Reaper's Dive (QCB+K), Wing Veil — teleport (QCB+P) | Eyes of the Abyss | Final Reckoning — pillar of hellfire |
| **General Theodore** | grappler, super-soldier martial artist | Iron Palm Strike (QCF+P), Judo Suplex — command throw (half circle), Breach Tackle — shoulder charge, M4 Burst — 3-round rifle burst (QCF+K), Frag Grenade — lobbed, bounces once and goes off; LK near, MK mid, HK far (QCB+K) | Super Soldier Protocol | Rules of Engagement — unblockable grab, slams that quake the ground |
| **Cipher** | zoner, bow and shield | Key Shard — an arrow of light (QCF+P), Handshake Kick (QCB+K), Encrypt — teleport (QCB+P) | Replay Attack | Zero-Knowledge Storm — electric arrows rain on the opponent |
| **Volt** | rushdown, charged spear | Spike (QCF+P), Triple Fill — 3-hit spear dash (QCB+K), Short Circuit — low slide (QCB+P), Flash Crash — ball lightning from the open palm (QCF+K) | Market Open | Liquidation — spear rush under three lightning strikes, ends on one knee |
| **Yosef ben Ephraim** | balanced, sword | Rising Blade (QCF+P), Iron Heel (QCB+K), Blade Wave — sword-wave projectile (QCB+P) | Wrath of the Judges | Last Stand of Ephraim — launch and plunging blade |
| **Lior ben Iftah** | zoner, angel | Light of Dawn — projectile (QCF+P), Seraph Kick (QCB+K), Wings of Passage — teleport (QCB+P) | Host of Heaven | The Flaming Sword — pillar of light |
| **Israel** | grappler, superhero | Rising Star (QCF+P), Jericho Slam — command grab, lifted overhead and slammed down (HCB+K), Lion's Charge — charge through projectiles (QCB+P) | Seven Gates | Walls of Jericho — slams that shake the walls, then bring them down |
| **Super Stuntz** | rushdown, stuntman | High Fall (QCF+P), Triple Take — 3-hit dash (QCB+K), Power Slide — low slide (QCB+P) | Stunt Double | Final Take — pyrotechnics on every hit, then the big explosion |
| **Shoshana** | rushdown, twin knives | Rising Edge (QCF+P), Ruin Step — 3-hit dash (QCB+K), Spark Slide — low slide (QCB+P), Sidearm — pistol burst (QCF+K) | Storm Knives | Last Light — charged knife cuts, then a final cross |
| **The Sitra Achra** | zoner, three-headed demon | Black Ember — projectile (QCF+P), Thorn Lash (QCB+K), Other Side — teleport (QCB+P) | Three Crowns | Pillar of Black Fire |
| **The Satan** | grappler, demon | Hellrise (QCF+P), Brimstone Grip — command grab (HCB+K), Burning Charge — charge through projectiles (QCB+P), Hellfire Breath — fire beam (QCF+K) | Fallen Crown | Abyssal Descent — slams that split the ground and loose hellfire |
| **Archangel Michael** | rushdown, sword | Rising Blade (QCF+P), Sword of the Host — 3-hit dash (QCB+K), Charge of the Host — flying lunge, goes through projectiles (QCB+P), Light of the Host — blast (QCF+K) | Who Is Like God | War in Heaven — a storm of sword cuts, then the final cross |
| **Archangel Gabriel** | zoner, trumpet and flaming sword | Herald's Call — projectile (QCF+P), Descent of the Messenger (QCB+K), Swift Flight — teleport (QCB+P), Trumpet Blast — beam (QCF+K) | Strength of God | The Last Trumpet — full-screen blast |
| **Archangel Raphael** | balanced, healer's staff | Rod of Ascent (QCF+P), Pilgrim's Kick (QCB+K), Breath of Life — projectile (QCB+P), Healing Light — heals, costs half a bar (QCF+K) | Road to Ecbatana | Binding of Asmodeus — lightning-charged staff rush |
| **Archangel Uriel** | balanced, fire and flaming sword | Rising Flame (QCF+P), Ember Kick (QCB+K), Flame of the East — fireball (QCB+P), Flame of Heaven — fire beam (QCF+K) | Fire of God | Judgement Fire — burning cuts, a launch and a plunge |
| **Metatron** | zoner, staff and cube | Seal of the Scribe — projectile (QCF+P), Wheel of the Throne (QCB+K), Seventy Names — teleport (QCB+P), Metatron's Cube — blast (QCF+K) | Book of Records | Ayin Soph Aur — pillar of endless light |
| **Lilith** | rushdown, witchcraft and claws | Witchfire — fireball (QCF+P), Night Claws — three claw slashes (QCB+K), Blood Kiss — close command grab, bites and steals life (QCB+P), Hex Circle — shadow talons erupt under the opponent (QCF+K) | Witching Hour — steals life | Soul Harvest — eight gashes, then shadow talons; every hit steals life |
| **Cain** | rushdown, jawbone blade | Voice of the Blood (QCF+P), Jawbone Fury — three cuts (QCB+K), East of Eden — flying lunge, goes through projectiles (QCB+P), Stone of the Field — throws a stone (QCF+K) | Mark of Cain | Sevenfold — seven cuts, a launch, then the mark is branded into the ground |
| **Noah** | grappler, stone hammer and axe | Raise the Beam (QCF+P), Cast Overboard — command grab, lifted overhead and slammed down (HCB+K), Break the Waves — charge through projectiles (QCB+P), The Waters Rise — the hammer calls up a wave (QCF+K) | Forty Days | The Deluge — unblockable grab, hammer blows, then the flood rolls over the opponent |
| **Pharaoh Ramses** | balanced, twin khopesh | Rising Khopesh (QCF+P), Chariot of Kadesh — three cuts, moving forward (QCB+K), Khamsin — a pillar of sand (QCB+P), Winged Sun — a burning sun (QCF+K) | Nine Bows | Son of Ra — golden cuts, a launch, then the sun comes down |
| **General Titus** | rushdown, twin swords | Aquila (QCF+P), Gladius Rush — three thrusts, moving forward (QCB+K), Cohort Charge — charge behind the blade, goes through projectiles (QCB+P), Pilum — throws a javelin (QCF+K) | Tenth Legion | Triumph of Rome — eight cuts, then the javelins of the legion rain down |
| **King Nimrod** | balanced, war spear and horn bow | Mighty Hunter — a hunting arrow (QCF+P), Lion's Leap — leaping spear dive (QCB+K), Beast Charge — spear charge, goes through projectiles (QCB+P), Snare of Shinar — three arrows in a fan (QCF+K) | Before the Lord | The Tower Falls — spear cuts, then the tower comes down on the opponent |
| **Moses** | balanced, staff and stone tablets | Raised Staff (QCF+P), Strike the Rock — the staff splits the ground (QCB+K), Staff to Serpent — the staff becomes a snake and hunts along the ground (QCB+P), Fire of Sinai — lightning straight out of the tablets (QCF+K) | Ten Plagues | The Sea Closes — staff, serpent and lightning, then the sea falls in from both sides |
| **King David** | balanced, sword, lion shield and sling | Lion of Judah (QCF+P), Ten Thousands — three cuts, moving forward (QCB+K), Run Through a Troop — shield charge, goes through projectiles (QCB+P), Five Smooth Stones — a stone from the sling (QCF+K) | Song of Victory | Shield of David — golden cuts, a launch, then a star of light bursts round the opponent |
| **Goliath The Philistine** | grappler, giant's spear and shield, as tall as Nephilim | Spear of Gath (QCF+P), Feed the Birds — command grab, lifted overhead and slammed down (HCB+K), Wall of Bronze — shield charge through projectiles (QCB+P), Javelin of Bronze — throws the javelin off his back (QCF+K) | Champion of Gath | Valley of Elah — unblockable grab, spear blows that shake the ground, then the hillside comes down |
| **Samael The Fallen Angel** | balanced, great sword and a living serpent | Accuser Rising (QCF+P), Three Charges — three cuts, moving forward (QCB+K), Old Serpent — his serpent hunts along the ground (QCB+P), Venom of God — a sickle of venom off his sword (QCF+K) | The High Court | One Drop of Gall — eight cuts, then the sword of the angel of death comes down |
| **Shemyaza The Fallen Angel** | grappler, halberd and broken chains | Oath of Hermon (QCF+P), Between Heaven and Earth — command grab, lifted overhead and slammed down (HCB+K), Descent of the Watchers — halberd charge through projectiles (QCB+P), Broken Wheel — the wheel of his halberd, spinning (QCF+K) | The Two Hundred | Bound Beneath the Hills — unblockable grab, chains out of the ground draw tight and burst |
| **Kokabiel** | zoner, star spear | Named Star — a falling star, thrown (QCF+P), Falling Constellation — dive (QCB+K), Between the Stars — vanishes and reappears (QCB+P), Light of the First Star — a beam from the ring of his spear (QCF+K) | Seven Wandering Stars | The Stars Fall — he calls the stars by name, and they fall on the opponent |
| **Azazel The Fallen Angel** | balanced, burning sword, horns and daggers | Forge of War (QCF+P), Swords and Shields — three cuts, moving forward (QCB+K), Scapegoat — horned charge, goes through projectiles (QCB+P), Burning Daggers — three daggers in a fan (QCF+K) | Every Sin | Dudael — burning cuts, a launch, then blades burst out of the ground |
| **Armilus** | balanced, crowned sword and eagle staff | Rise of the Last King (QCF+P), Terms of Surrender — three cuts, moving forward (QCB+K), The Dark Star — the star over his palm, stones and all (QCB+P), The Black Eagle — the eagle leaves his staff (QCF+K) | Every Crown | End of Days — a dark star opens behind the opponent, pulls in the ground, closes and bursts |
| **Queen Makeda** | balanced, sun staff and a black lion | Morning over Sheba (QCF+P), Hard Questions — three blows, moving forward (QCB+K), The Black Lion — her lion runs along the ground (QCB+P), Sun and Frankincense — the sun off her staff, with smoke round it (QCF+K) | Queen of the South | Stones of Aksum — golden blows, a launch, then the great stele comes up through the floor |
| **Samson** | grappler, bare hands and a jawbone | Gates of Gaza (QCF+P), Lion of Timnah — command grab, lifted overhead and slammed down (HCB+K), The Pass at Lehi — jawbone charge, goes through projectiles (QCB+P), Stone of Dagon — a stone torn out of the pillar (QCF+K) | Jawbone Hill | Between the Pillars — unblockable grab, blows that shake the house, then both pillars come down |
| **King Jeroboam** | balanced, sword and horned staff | Ten Tribes (QCF+P), The Torn Cloak — three blows, moving forward (QCB+K), The Golden Calf — the calf charges along the ground (QCB+P), The Strange Fire — the head of his staff, burning (QCF+K) | House of Jeroboam | The Calf of Bethel — golden blows, a launch, then the calf rises on its altar in a wall of fire |
| **King of Cush** | balanced, sun staff and bow | Sun over Meroe (QCF+P), The Fourth Cataract — three blows, moving forward (QCB+K), Ram of the Pure Mountain — the gold ram leaves his staff, horns first (QCB+P), Land of the Bow — an arrow out of the sun (QCF+K) | Two Cobras, One Crown | Pyramid of the Sun — a pyramid comes up through the sand and arrows rain round it |
| **King Achish** | balanced, bird staff and sword | Crest of Gath (QCF+P), Border Raid — three blows, moving forward (QCB+K), The Great Shield — his shield rolls along the ground (QCB+P), The Bronze Bird — the bird leaves his staff (QCF+K) | From Ekron to Ashdod | The Five Lords — five shields close round the opponent and the spears go up |
| **King Shaul** | balanced, spear | Head and Shoulders (QCF+P), Three Companies — three blows, moving forward (QCB+K), The Spear of Shaul — he throws it (QCB+P), The Evil Spirit — what troubled him, cast off at last (QCF+K) | The Morning Watch | The First Crown — light runs down like oil and the first crown of Israel comes down through it |
| **Yehuda Maccabee** | balanced, hammer and round shield | The Hammer of Modiin (QCF+P), The Few Against the Many — three blows, moving forward (QCB+K), The Burning Shield — the shield goes out on fire (QCB+P), One Jar of Oil (QCF+K) | The Pass at Beit Horon | Eight Iron Spears — eight spears come down in a row, a lamp is lit on each, and they all burn up |
| **King Antiochus IV Epiphanes** | balanced, sword and eagle staff | God Manifest (QCF+P), Three Decrees — three blows, moving forward (QCB+K), The Eagle of Antioch — the eagle leaves the staff (QCB+P), Borrowed Thunder — a thunderbolt like the one on his coins (QCF+K) | The Elephants of Syria | The Anchor of Seleucus — the gold anchor of his house comes down out of a storm |
| **King Solomon** | balanced, royal staff and short sword | Under the Sun (QCF+P), A Time for War — three blows, moving forward (QCB+K), The Ring and the Seal — the ring he ruled the demons with (QCB+P), The Shamir — the smallest thing in the Temple, it splits stone (QCF+K) | The Judgment of Solomon | Six Steps to the Throne — the throne comes up out of the floor with its lions, and the light falls |
| **Ashmedai** | balanced, skull staff, burning sword and wings | Up to the Firmament (QCF+P), Three Days at the Door — three blows, moving forward (QCB+K), The Burning Skull — the skull off the staff (QCB+P), The Stolen Ring (QCF+K) | Four Cubits of Ground | One Wing in the Sky — the wings close |
| **King Agag** | balanced, curved sword and iron spear | Out of the Dust (QCF+P), The Ones Who Fell Behind — three blows, moving forward (QCB+K), The Iron of Amalek — he throws the spear (QCB+P), The Beast in the Sand (QCF+K) | From Havilah to Shur | The Ambush at Refidim — the sand comes up with eyes in it, and spears come down out of the back of it |
| **Lot** | balanced, staff and sling | Up from Zoar (QCF+P), Nobody Through This Door — three blows, moving forward (QCB+K), Fire and Sulfur — what came down on Sodom (QCB+P), A Stone of Salt — out of his sling (QCF+K) | The Sun over Zoar | Do Not Look Back — fire and sulfur rain down, and a pillar of salt stands where the opponent was |
| **Delilah** | balanced, curved knife | The Loom and the Pin (QCF+P), Tell Me, Please — three cuts, moving forward (QCB+K), Seven Locks — close grab: cuts, and takes power from the other fighter's gauge (QCB+P), Out of the Sleeve — a thrown knife (QCF+K) | The Philistines Are Upon You | Eleven Hundred Pieces of Silver — cuts of the knife, a launch, then the silver comes down like hail |
| **Rossella** | balanced, two curved blades and a pistol | Curtain Up (QCF+P), Three Steps Closer — three cuts, moving forward (QCB+K), Under the Table — a low shot from one knee (QCB+P), One for Each of You — two aimed shots, also in the air: LK ahead, MK / HK down (QCF+K) | Blue Sapphire | The Last Dance — blades and point-blank shots, a launch, then she empties the pistol |

**All forty-seven fighters are drawn frame by frame** from the project's own pose sheets: 58 to 66 poses each (`art/<id>/v3/`), with no cut-out rig in any body frame. `tools/cuts/pose_sheets.py` cuts the figures out of the sheets, works out how big each one is drawn, and maps them to the moves; `art/<id>/v3/poses.json` holds the centre lines, floor lines and the blade, fist or boot that hits. The rig (`art/<id>/rig-v2.json`, or a borrowed one) now only poses the hurt boxes and stands in where a fighter imported from elsewhere has no drawings. `tools/rigforge.py` still cuts an image into parts along the polygons in its `rig.json`, for new fighters without sheets.

Hitboxes are measured on the posed rig. The sprites are drawn at 4.5 pixels per game unit and shown at 1/4.5 through `[Size] xscale/yscale`, so they are native at 1080p (the screen is 240 units tall: 240 × 4.5 = 1080). Banners, cut-ins and other effects with lettering are drawn at the same resolution; soft effects (glows, fire, light, smoke, auras) are drawn at half resolution and shown twice as big, which looks the same and halves each fighter's video memory.

**Yosef ben Ephraim is drawn frame by frame:** all 58 poses of the pose sheet checklist (`art/yosef/v3/`), with no cut-out rig in any body frame. `tools/cuts/pose_sheets.py` cuts the figures out of the sheets, works out how big each one is drawn, and maps them to his moves (`MOVES` in the script; `art/yosef/v3/poses.json` holds the centre lines, floor lines and the blade / fist / boot that hits). **Lior ben Iftah** is drawn the same way from 61 poses (`art/lior/v3/`). His sheets show a plain steel sword and mostly no halo, so the script lays the painted fire from his original artwork along the blade and sets one matching halo over his head in every pose, and his wings beat while he stands and glides (`blade`, `fire`, `halo` and `sway` in his `poses.json`). **The Angel of Death** is drawn from 60 poses (`art/angel/v3/`), with the fire from his original painting along the blade; `pale` and `far` in his `poses.json` clear the paper showing through his torn cloak and deepen the wings drawn faded into the distance. The other fighters move to the same pipeline as their sheets are drawn. **The Sitra Achra** is drawn from 60 poses (`art/sitra/v3/`). Two pictures his sheets do not have are made from ones they do: the branches of Thorn Lash whipping forward are his own painted branches laid along the strike (`graft`), and Other Side sinks him into a pool of shadow and brings him up again on the other side (`pose%N`). **The Satan** (`art/satan/v3/`) and **General Theodore** (`art/theodore/v3/`) are drawn from 60 poses each. The Satan's tail and far limbs were drawn washed out towards the paper, so `unfade` puts their ink back. **Israel** (`art/israel/v3/`) and **Super Stuntz** (`art/stuntz/v3/`) are drawn from 60 poses each; the motion trail painted around their spinning backfist is kept see-through (`trail`). General Theodore's grenade and its blast are painted per pixel by `tools/hdfx.py`. **Metatron and Shoshana** are built the same way (60 poses each); the light on Metatron's cubes, halo and staff is cut out as see-through light (`light`), his projectile is his own cube (`orb` in the spec), and Shoshana's pistol pose is one of her knife poses with a painted pistol (`armed`).

**Archangel Michael** is drawn from 60 poses (`art/michael/v3/`). His ball of light is painted by `tools/cuts/starlight.py`, and the throw, drawn without his sword, gets it back from his heavy punch (`graft` in his `poses.json`).

**Archangels Gabriel (61 poses), Raphael (59) and Uriel (61)** are drawn the same way (`art/gabriel/v3/`, `art/raphael/v3/`, `art/uriel/v3/`). Uriel's burning sword and the wisps of light on Raphael's staff have no ink outline, so `flames` in their `poses.json` lets them fade out instead of ending in white paper; `corners` clears the last slivers of paper between feathers. Gabriel and Uriel are drawn throwing without their swords, so they get them back with `graft`. Their light and fire (herald's call, trumpet blast, breath of life, fireball, jet of fire) are painted per pixel by `tools/holyfx.py` and switched on with `paint` in the spec.

**Cain** is drawn from 60 poses (`art/cain/v3/`), and his portrait is cut from his front photo. His thrown stone and the burning mark come from `tools/holyfx.py` too; his finisher style is `mark`. He borrows Israel's rig for his hurt boxes only (`rig_boxes`).

**Nephilim** is drawn from 59 poses (`art/nephilim/v3/`), and his portrait is cut from his front photo. `slips` in his `poses.json` marks the slips of paper between strands of hair and in the tears of his cape. His sword wave is `runewave` in `tools/holyfx.py`; the carvings on it are invented, not letters of a real rune row. `"finisher_end": true` holds the last drawing of his finisher.

**Bulwark** is drawn from 59 poses (`art/bulwark/v3/`), and his portrait and icon are cut afresh from his original photo (`art/bulwark/source.jpg`). His far leg and shield were painted fading into the white paper; `unfade` in his `poses.json` takes that mist out again, going by its colour (`veil`, `tint`) so that bare grey plates are left alone. `"specks": "edge"` clears the last paper at his outline without touching the glints on his armour. Power Surge is `surge` in `tools/holyfx.py`, and the lightning in the broken ground of his finisher is `quakebolt`.

**Cipher** and **AXIS** are drawn from 59 poses each (`art/cipher/v3/`, `art/axis/v3/`), with portraits and icons cut afresh from their original photos. `"flames": "blue"` in `poses.json` turns painted blue light (bowstrings, lightning, glow) into see-through light instead of cutting it off as paper; `"blue58"` does so only for faint light, so that glowing blades stay solid. Cipher's arrows are `lightarrow` and `arrowfall` in `tools/holyfx.py`, AXIS's data cubes are `packet`.

**Volt** is drawn from 59 poses (`art/volt/v3/`), and his portrait and icon are cut afresh from his original photo, this time with the spear and every cable. His ball lightning is `arcball` in `tools/holyfx.py`; the bolts of his finisher are `strike`, which every bolt in the game uses from now on.

**Noah** is drawn from 59 poses (`art/noah/v3/`), portrait cut from his front photo. His wave and the flood of his finisher (style `flood`) are `flood` and `tidal` in `tools/holyfx.py`. `unfade_in` in his `poses.json` brings back the few far limbs that were painted fading into the paper.

**Pharaoh Ramses** is drawn from 59 poses (`art/ramses/v3/`), portrait cut from his front photo. His sandstorm, winged sun and finisher (style `sun`) are `khamsin`, `sundisk` and `sunrise` in `tools/holyfx.py`.

**General Titus** is drawn from 59 poses (`art/titus/v3/`), portrait cut from his front photo. His javelin and the volley of his finisher (style `legion`) are `pilum` and `pila` in `tools/holyfx.py`; his cape sways while he stands (`sway`).

**King Nimrod** is drawn from 59 poses (`art/nimrod/v3/`), portrait cut from his front photo. His arrows and the falling tower (finisher style `babel`) are `huntarrow` and `babel` in `tools/holyfx.py`; `"kind": "fan"` on a special 4 shoots three at once.

**Moses** is drawn from 59 poses (`art/moses/v3/`), portrait cut from his front photo. The lightning and the glow painted on his sheets come through as see-through light with a white heart: `"flames": "light"` in his `poses.json`, with `dull` round the stone tablets so that they stay solid. His serpent is cut from his own sheet (`serpent.webp`); `serpent`, `sinai` and `parting` (finisher style `sea`) are in `tools/holyfx.py`.

**King David** is drawn from 59 poses (`art/david/v3/`), portrait cut from his front photo. His sling stone and the star of his finisher (style `star`) are `slingstone` and `magen` in `tools/holyfx.py`; his cape sways while he stands.

**Goliath The Philistine** is drawn from 59 poses (`art/goliath/v3/`), portrait cut from his front photo. He stands 148 units tall, the same as Nephilim. His javelin and the rockfall of his finisher (style `elah`) are `kidon` and `rockfall` in `tools/holyfx.py`.

**Samael, Shemyaza, Kokabiel and Azazel** are drawn from 59 poses each (`art/<id>/v3/`), portraits cut from their front photos. They stand as tall as the archangels, 140 units from the ground to the horns or crown. Their powers are in `tools/fallenfx.py`: `viper` and `gall` for Samael, `axewheel` for Shemyaza, `star`, `starbeam` and `meteor` for Kokabiel, `dagger` for Azazel, and the marks of their finishers (`gallsword`, `chains`, `bladebed`; styles `gall`, `bound` and `forge`). The great sword, the axe head and the blade are cut from their own sheets. `"exact": true` in their `poses.json` makes each gap point clear only the patch it is the centre of, so that rings and chain links close to each other stay whole.

**Armilus** is drawn from 59 poses (`art/armilus/v3/`), portrait cut from his front photo, 140 units tall like the archangels. The sword of his rising slash ran off the top of the sheet; its blade is completed there from his own sword in another pose. The eagle and the dark star are cut from the front photo (`eagle.webp`, `void.webp`, `rocks.webp`) and move in `eagle`, `darkstar` and `abyss` (finisher style `abyss`) in `tools/fallenfx.py`.

**Queen Makeda** is drawn from 59 poses (`art/makeda/v3/`), portrait cut from her front photo with the lion beside her. The lion and the great stele of Aksum are cut from the same photo (`lion.webp`, `stele.webp`); they move in `blacklion` and `stele` (finisher style `stele`), and the sun of her staff in `saba`, all in `tools/fallenfx.py`.

**Quake effect:** `quake` in `tools/holyfx.py` (cracks, dust and flying rock) replaces the old blurry ring with square rubble. Every fighter whose moves shake the ground gets it the next time he is built.

**Sprite colours:** body sprites are stored with 256 colours each, picked per picture by `tools/palette8.py` and `tools/palette8.c` (k-means in Lab, the last entries moved to the worst-served colours so small stones and trims keep their hue, 80 entries for see-through outlines, light error diffusion on cloth and skin). The C part is compiled with gcc the first time a fighter is built; players do not need it. Every fighter uses it. Full colour would take more than twice the space. **Ground dust:** `tools/dustforge.py` replaces the engine's low-resolution dust puff and landing rings in `data/fightfx.sff`. Glows, fire and smoke get a palette made for light (`soft` in the same file: colour and cover reduced together, more steps in the dark), which takes about 30% of the space. `tools/sffslim.py` does the same to finished `.sff` files.

**Lilith** is drawn from 58 poses (`art/lilith/v3/`). Her sheets are soft renders rather than inked drawings, so `soft` in her `poses.json` cuts them another way (`cut_soft` in `tools/cuts/pose_sheets.py`): it works out how much white paper is mixed into each edge pixel and strand of hair and takes it out. Her claws are painted onto the open hands (`claws`), and all her magic (fireball, gashes, hex circle, talons, fangs, stolen life, wings) is painted per pixel by `tools/hexfx.py`. Her move types are options any spec can use: `kind` `projectile`, `bite` and `hex`, `slashes`, and the finisher style `soul`. She borrows Shoshana's rig for her hurt boxes only (`rig_boxes`).

**An edition can have its own look.** Shoshana wears a second set of 60 poses with the QuantumAI and Divine Editions (`art/shoshana/edition/`, built with `pose_sheets.py cut shoshana:edition` and `spec shoshana:edition`); Plain keeps the original. (Until v0.1.4 Shoshana was called Rossella. Rossella is now a different fighter, in blue.) The spec's `"edition"` block holds the second set; its sprites sit 20000 groups higher in the same `.sff`, and the fighter swaps them in with `RemapSprite` when the edition is worn. Moves, timing and hit boxes are the same in every look. The menus, the life bar, the Super and finisher banners and the Arcade ending follow the look too (`look = true` in `data/arena/vault.lua`).

To rebuild them you need `pip install numpy opencv-python` (build time only). To improve a pose, adjust the joint points or cut polygons in `rig.json` and rerun `python3 tools/charforge.py specs/yosef.json chars/`. Their portraits (`art/<id>/portrait.png`, `face.png`) are used on the select screen, VS screen and life bars.

Every fighter has the same complete toolkit:

- **Basics:** 6 standing, 6 crouching (including a launcher and a sweep) and 6 air normals, an overhead (F+MP), a throw, dash, backdash and double jump.
- **Combos:** chains (light > medium > heavy), cancels (normal > special > super or finisher), a launcher air combo (cr.HP > Up > air buttons), and a named signature combo (MP > HK). The combo counter shows hits and damage.
- **Specials:** three each, plus the 1-bar **Super** (QCF QCF + P).
- **Finisher:** QCF QCF + K, costs all 3 bars. Each fighter has their own cinematic (`finisher_style` in the spec): AXIS cuts a storm of X-slashes, Bulwark's hammer slams quake the ground, Cipher rains electric arrows, Volt calls three lightning strikes and a spear dive, Yosef launches the opponent and plunges his blade, Lior calls down a pillar of light, Israel's slams bring the walls down, Satan looses hellfire, Super Stuntz sets off pyrotechnics, Shoshana ends on a final cross, and the Sitra Achra calls a pillar of black fire. It stamps **QUANTUM FINISH** when it scores the KO.
- **Modern controls:** one Special button (P / LT) does every special: Special, Forward/Back + Special, Down + Special for the Super, Down, Down + Special for the Finisher.
- **Parry and Rage:** MP + MK just before a hit parries it (freeze, flash, meter). At a quarter life you enter Rage (more damage) and can fire a once-per-round **Rage Art** with HP + HK.
- **Power Charge and Quantum Step:** hold LK + MK to charge your gauge with a flaring aura; MK + HK blinks you forward (Back + MK + HK steps back).
- **Presentation:** every fighter has their own entrance (Israel flies down into a hero landing, Satan erupts from hellfire, Volt arrives in a lightning bolt, Super Stuntz leaps out of an explosion…), a themed aura (flames, black smoke, data pixels or lightning), three win poses picked at random, a portrait cut-in for the Super and Finisher, rigid limbs with rounded joints (no stretching when kicking), and a crisp outline so they stand out on every stage.
- **Tag and assists:** in Tag matches, LP + LK calls your partner in for an assist special; Throw + Special tags them in.

The in-game Command List (pause menu) shows each fighter's full moveset. The AI chains, cancels and uses finishers too.

## Branding

The downloads contain `QuantumAI_Arena.exe` (Windows), `QuantumAI Arena.app` (macOS) and `QuantumAI_Arena_Linux`. The icon comes from the QuantumAI Arena key art in `branding/`. The release workflow applies it before compiling: it is embedded in the .exe with QuantumAI version info, used as the macOS app icon, and shown as the window icon. Icons of 32 px and below use a close crop of the fists so they stay readable.

## Look

Metal and neon, one kit for every screen:
- **Title:** a zigzag of metal hexagons with an icon each; the chosen one turns gold inside a ring of light. The foot of the screen names the version.
- **Fighter select:** the title on a winged shield, a name plate for P1 (blue) and P2 (orange) that says who is ready, the FIGHTERS tab and the strip of faces.
- **Brawl Room:** four glowing player cards, P1 to P4 tags on the faces, and the match settings on one panel with the FIGHT! bar.
- **Options, pause, the Vault, the Story Tower, the setup screen, messages:** framed panels, an icon per row, arrows at the values you can change, and the keys and buttons at the foot. With a controller connected its own button signs stand beside the keys.
- **Versus:** blue against orange, split by a bolt, with the same name plates.

The pictures are drawn by `tools/neonforge.py` (`data/arena/neon.sff`, `menu.sff` and parts of `system.sff`); `data/arena/neon.lua` is the drawing kit every Lua screen uses (panels, frames, titles, lists, hints). The backgrounds are the project's own paintings (`art/menus-hd/`).

Everything is 16:9 and made for 1920×1080: menus and stages are 427×240 units (1 unit = 4.5 px at 1080p), and 4K screens get a smooth 2× upscale. The game opens full screen at 1920×1080; change it in Options → Video Settings. The interface is drawn by `tools/neonforge.py`, the Brawl Room stages by `tools/brawlforge.py`. Stage art is drawn through `tools/hdraw.py` at 4.5 px per unit. Headings use **Cinzel**, everything else **Roboto** in a narrow cut (both SIL OFL). The title menu is grouped into Arcade, Story Tower (The Tower / Boss Rush), Versus (One vs One / Team / Brawl Room), Online (Host / Join), Training, The Vault, Extras (Survival, Time Attack, Watch, Add Fighters), Settings (Controls / Options) and Quit.

## Arcade

Pick your fighter on the select screen, then **choose every opponent yourself**: before each of the 6 matches a "Choose your opponent" screen shows the roster (Arena and imported fighters) in the same strip as the select screen (same place, cell size and rows; `data/arena/selstrip.lua` reads them from `[Select Info]`) with your fighter on the left and the highlighted opponent on the right. Fighters you've beaten are marked and can't be picked again; the Random card picks one you haven't beaten. Then **choose the stage** for that match (any stage, or Random (always last)) on the "Choose the stage" screen; Esc there goes back to the opponent picker. Esc on the opponent picker leaves Arcade. The script is `data/arena/arcade.lua`; its sprites, stage previews (`art/stage-previews/`) and stage list come from `tools/arcadeforge.py`.

## Story Tower and the Vault

**Story Tower** (title menu) is a story of 37 chapters in five parts: the Vault of a city in the far future asks one question too many, the Sitra Achra comes back through it, and the city and everything that is written in the Torah run into each other. Every card before a fight names the place the chapter is taken from (Torah, Tanakh, Talmud, Midrash, Zohar and other Jewish mystical books), and the people in it do there what the source says they did. The fighters who are not from the books come from the city. All chapters are one against one except the last: in Ayin Soph, Yosef, King David and Moses stand against Samael, the Sitra Achra and the Angel of Death, three against three, all six on the screen at once, and you choose which of the three you play. After it comes the ending in seven cards: the last enemy is gone, the world to come begins, and Yosef walks home with Rossella, Shoshana and their baby son. The last picture is drawn by `tools/storyart.py`. The whole story with its sources is in [docs/STORY.md](docs/STORY.md) (written by `tools/storydoc.py`).

Chapters you have finished can be played again from the chapter list, your place is remembered, and after a loss you can try again. The words are in `data/arena/story.lua`, the screens in `data/arena/tower.lua`, declared in `data/select.def [StoryMode]`.

**Boss Rush** (inside Story Tower) sends the five archangels against the powers of darkness, one bout after another with no continues: Gabriel vs the Nephilim on Mount Sinai, Raphael vs the Angel of Death in Eden, Uriel vs the Sitra Achra at Sodom & Gomorrah, Metatron vs The Satan in Ayin Soph, and Michael vs The Satan at Heaven's Gates. The CPU gets stronger each bout. The first clear pays 400 QAI Credits and unlocks the Divine Edition for all five archangels; the Vault keeps your best time. Script: `data/arena/bossrush.lua`.

**Arcade endings:** clearing Arcade plays the fighter's own ending: their portrait over their home stage and two short typed paragraphs, then THE END. Built by `tools/endingforge.py` into `chars/<id>/ending.def` + `ending.sff` (any button advances the text).

**The Vault** is where you choose each fighter's look:

| Look | What it is | How to get it |
|---|---|---|
| **Plain** | the fighter as drawn, no aura | always |
| **QuantumAI Edition** (default) | a blue power-up aura that burns around the fighter the whole match, with a burst when it lights, a shock ring and rising sparks, a blue entrance and its own victory quote; the fighter keeps the colours it was painted in | free, for everyone |
| **Divine Edition** | the same power-up in gold | 500 QAI Credits per fighter, or free for every fighter with a linked $QAI holder wallet; the five archangels also unlock it by clearing Boss Rush |
| **Your own NFT** | the same power-up aura in your NFT's own colours; the Vault shows its picture | import a Cardano or Ethereum NFT from The Vault → Wallet & NFTs; see [Wallet link and NFT skins](#wallet-link-and-nft-skins) |

The aura is cosmetic: every look has the same damage and meter. CPU fighters wear the QuantumAI Edition. In a mirror match where both sides wear the same look, the second side switches to another edition so the two can be told apart. Online matches use the Plain look on both sides so the two machines stay in sync. Credits are earned in every mode except Training and Watch (online matches don't pay credits):

| | Credits |
|---|---|
| Match played | 10 |
| Win | +40 |
| Perfect | +25 |
| Win with a Finisher KO | +25 |
| Parry | +2 each (up to 20 per match) |
| Story Tower chapter, first clear | +60 |
| Story Tower conquered | +250 |
| Boss Rush, first clear | +400 |

The colour skins of earlier builds (Shadow, Frost, Crimson, Ember, Gold, Holo) were retired for the two editions; credits spent on them are refunded the first time the new build opens the Vault. The Vault also shows your record. Credits are an **in-game currency saved on this computer** (`save/arena_vault.lua`): they are not tokens, have no cash value and are not on-chain. Code: `data/arena/vault.lua`; the aura is written into every fighter by `tools/charforge.py` (`edition_aura`).

## Online play

**Online → Host a Match** waits for a friend; **Online → Join a Match** connects to a host's address (saved addresses are listed; **Add an Address** saves a new one). Once connected, both players are in the online menu: **Online Versus**, **Online Arcade (Co-op)** or **Online Survival (Co-op)**. The engine's rollback netcode is on by default. The host needs port **7500** open (TCP and UDP), or both players can join the same virtual LAN (Tailscale, ZeroTier, Radmin VPN) and use that address. Details: [docs/ONLINE.md](docs/ONLINE.md).

## Announcer

The select screen says "Choose your character", the Versus screen "Prepare yourself", and Arcade, Survival, Story Tower and Boss Rush announce themselves when they start. The lines are from Kenney's Voiceover Pack (Fighter), CC0, packed into `data/arena/voice.snd` by `tools/voiceforge.py`. The round calls ("Round 1", "Fight", "K.O.") are the fight screen's own.

## Brawl Room (4-player free-for-all)

**Versus → Brawl Room.** Up to four fighters, everyone against everyone, with Smash-style rules. Fighters are picked on the select screen's strip (same as Arcade), with four player panels (portrait, name, Human / CPU / Off) above it; each player's pick is marked in their colour:

- **No life bars.** Hits raise a fighter's **damage %**, and the higher it is, the farther the next hit launches them (past about 60 %, every hit launches).
- **Stocks.** Fly past the sides or top of the screen, or fall off the island into the clouds, and you lose a stock; you respawn above the stage at 0 % with a moment of invincibility. The last fighter with stocks left wins.
- **Twelve stages**, picked on a stage-select screen (Stage → Confirm, or Left/Right on the Stage row; Random picks one at the start). Each has its own layout and trick, and **Stage Hazards** can be switched off:

  | Stage | Layout | Hazard / trick |
  |---|---|---|
  | Sky Ledger | nebula backdrop; floating island, two side pads, drifting top pad | — |
  | Bastion Spire | haunted castle backdrop; fortress roof, two balconies | repulsor node drifts over the roof and blasts fighters away |
  | Canopy Rig | jungle treehouse backdrop; jungle deck, two bobbing platforms | launch pod patrols below and fires falling fighters back up |
  | Storm Citadel | tornado-and-lightning backdrop; long ramparts, a central tower, two ledges | cyclone wanders the ramparts and carries fighters up |
  | Magma Core | lava-cave backdrop; rock islands in a volcanic cavern | magma rises over the lower rocks every 25 s |
  | Paper Isle | trees-and-clouds backdrop; island, three clouds | clouds fade away after you stand on them, then return |
  | Starhull | space-station backdrop; cruiser hull in deep space, dorsal deck, two fins | laser strafes: a red marker, then a beam |
  | Neon Exchange | city-rooftops backdrop; two roofs, a gap, a moving lift | roof hatches launch security drones |
  | Block Run | retro block world | two linked balance lifts: weigh one down, the other rises |
  | Crystal Rift | crystal-cave backdrop; crystal cavern | three shards orbit above the floor |
  | Void Terminal | inside-a-black-hole backdrop; one flat platform | — |

  The stages are original designs inspired by classic platform-fighter layouts (no Nintendo art, names or characters). Stages are sized to the fighters: main floors are 6–7 fighter-heights across, and every platform is within a jump or double jump. The four fighters start spread across the floor and respawn at separate points. Fighters can stand on, jump through and drop off every platform. The camera zooms in when the fighters are close and pulls out as they spread.
- **Items** drop from the sky: **Data Crate** (heavy throw), **Quantum Bomb** (explodes), **Plasma Orb** (fast straight shot) and **Med Pack** (heals 30 % on touch). Press **Throw** next to an item to pick it up and **Throw** again to throw it; hold Up to lob it, or Down in the air to spike it.
- **Setup:** each of the 4 slots is Human (using that player's controls), CPU or Off, with any fighter or Random; CPU level 1–8, 1–5 stocks, items Off / Rare / Normal / Lots, stage (or Random) and stage hazards On / Off.
- CPU fighters keep away from the edges and fly back after being knocked off, and they pick up and throw items too.
- Human players earn QAI Credits: 10 per brawl, +40 for the winner, +5 per KO.
- **Imported fighters** can join: they brawl, get hit by everyone and stand on the platforms, but only the eleven Arena fighters can pick up items.

How it's built: engine patch 0006 (`src/arena_brawl.go`) adds the rules (everyone-hits-everyone, damage %, knockback, blast zones, respawns, the CPU edge guard), switches on the engine's projectile platforms, lets stage hazards hit every fighter and tells the stage which platform each fighter stands on. `tools/brawlstages.py` describes the eleven stages (art, platforms, hazard) and `tools/brawlforge.py` builds each one with its attached stage character, which places and moves the platforms, runs the hazard and drops the items, plus the stage-select previews (`data/arena/brawlstages.sff`, `brawl_stages.lua`). Ten stages have an HD painted backdrop (`art/brawl-hd/`, `tools/hdbrawl.py`): the painting fills the screen at every zoom, with its own lights animated and particles drifting; the platforms, hazards and items are unchanged. The fighters' throw and hold code comes from `tools/charforge.py`, and the room and its display are in `data/arena/brawl.lua`.

## Wallet link and NFT skins

**The Vault → Wallet & NFTs** opens a page in the player's browser where they link a Cardano wallet (any CIP-30 wallet) or an Ethereum wallet by signing a message. No transaction, no keys shared. A linked wallet that holds a $QAI holder tier (1,000 QAI or more) unlocks the **Divine Edition for every fighter**, and a fighter's Arena edition NFT from earlier builds unlocks that fighter's Divine Edition.

**Your own NFTs as skins:** on the same page, "Use as skin" imports any Cardano or Ethereum NFT that has a picture. **Importing is free during the beta** (no Arena Shop needed); on mainnet there is an import fee paid in QAI. The NFT then appears in the Vault's list for every fighter. It works while a linked wallet holds the NFT; if it is sold or the wallet is unlinked, the fighter goes back to the QuantumAI Edition.

It runs on **Cardano preprod** (testnet) until the shop goes live. Setup, the shop server (`tools/arena-shop/`) and the mainnet checklist are in [docs/WALLET.md](docs/WALLET.md).

## Stages

| Stage | Notes |
|---|---|
| **Gates of Gehenna** (`vault.def`) | carved gates of hell open on fire, lava falls down the cavern walls: the fire and lava breathe, embers rise, smoke drifts |
| **On the Ledger** (`ledger.def`) | a web of chains and glowing blocks: block cores pulse, chains shimmer, data rain, sparks, glass floor |
| **Event Horizon** (`rooftop.def`) | a black hole's accretion disc glows and the jets flare, stars twinkle, dust drifts, glass floor |
| **Mempool Station** (`mempool.def`) | a subway platform in the city of QuantumAI at night: neon signs flicker, the globe of the network glows behind the glass, light runs along the floor, sparks and steam |
| **Genesis Eruption** (`genesis.def`) | a volcano under a lightning storm: lava glows, lightning strikes in flashes, embers and ash |
| **The Temple** (`third-heights/`) | the Temple courtyard as the altar fire rises like a lion: the flames flicker, embers rise |
| **Heaven's Gates** (`heaven/`) | the gates of heaven above the clouds: light rays and gold glow pulse, sparkles rise, mist drifts |
| **Desert Storm** (`desert.def`) | a desert military base as a sandstorm rolls in: blowing dust and sand, sun glare |
| **Garden of Eden** (`eden.def`) | the tree of life above still water and a stone bridge: golden vines and the water lilies glow, fireflies and petals drift |

| **Samson's Den** (`den.def`) | the temple of Dagon at Gaza, torches and smoke between the two pillars |
| **The Temple and The Calf** (`bethel.def`) | the altar at Bethel: the golden calf glows, the fire on the altar burns |
| **Land of Cush** (`cush.def`) | the pyramids and the river at sunset, banners and fire bowls |
| **Land of Gath** (`gath.def`) | the walled city of the Philistines under a storm |
| **King Shaul's Throne** (`shaul.def`) | his hall at Gibeah: sun through the windows, oil lamps, the spear and the harp beside the chair |
| **Maccabean Revolt** (`revolt.def`) | the hills of Judea on fire: war elephants, catapults and smoke |
| **King Solomon's Palace** (`palace.def`) | the throne of six steps and twelve lions, lamps and incense |
| **Agag's Defeat** (`agag.def`) | the camp of Amalek after the battle, blowing sand and broken chariots |
| **Samson's Last Prayer** (`prayer.def`) | the house of Dagon, full to the roof, with Samson chained between its two pillars: torches, fire bowls and blowing dust |

These are the newest nine of 35; `tools/hdstageforge.py` has the full list. All of them are painted HD scenes (`art/stages-hd/`) turned into stages by `tools/hdstageforge.py`: the painting is the backdrop, shown no larger than its own resolution (5.5 px per unit, so at 1080p it is slightly reduced, never stretched), and everything that moves is made from the painting itself: additive copies of its own glowing areas that breathe, flicker or flash, plus embers, ash, smoke, data rain and, where the painting has no ground, a glass floor with reflections. The file names stayed the same, so fighters' home stages, the Tower and saved settings still work.

**Living stages:** every arcade stage and every Brawl Room stage moves, each with its own version of six effects, drawn on the graphics card by the shaders in `data/arena/stagefx/`:

| Effect | What it does |
|---|---|
| **Ocean waves and flowing things** (`living.frag`) | the painting's own water, lava, fire, falling dust and accretion discs are carried along a flow map, and open water rises and falls on a six-wave ocean spectrum |
| **Volumetric clouds** (`living.frag`) | skies, smoke and nebulae drift inside their own outlines; painted lightning is taken out of the sky and strikes instead |
| **God rays** (`living.frag`) | beams from the painting's own light, let through or shut off by the moving clouds |
| **Vapor** (`vapor.frag`) | ray-marched mist, smoke, haze or blown sand, lit from the same light |
| **Particle simulation** (`spray.frag`, `motes.frag`, `data/arena/qfx/`) | spray, lava splashes and sparks; embers, rain, sand, petals, feathers and stars; water or dust thrown up by heavy hits |
| **Anamorphic lens** (`tools/hdstageforge.py`, `data/arena/qfx/`) | light streaks on the brightest lights, on lightning, heavy hits and supers |

`tools/livingstages.py` says what moves in each painting and how, `tools/stagefx.py` makes the flow maps and masks, and `tools/hdstageforge.py` / `tools/hdbrawl.py` put them into the stages. **Options → Video Settings → Stage Effects** switches them off for slower PCs: the shaders are then not loaded at all and every stage shows its painting with the simple glows. If a PC stays under about 44 frames a second for ten seconds of fighting, the game switches them off by itself from the next match on, once, and says so; after the player has set the switch by hand it is never touched again. They need the OpenGL renderer (the default); on Vulkan the stages show without them.

**Effects:**
- heavy hits throw up dust (water at the Red Sea) with a light streak, blocked hits spark, supers open with a lens flare: `data/arena/impact.zss`, `tools/fxforge.py`, for every fighter;
- camera zoom on supers and finishers;
- afterimage trails on rushes, charges and supers;
- the fighter's own accent-coloured spark on heavy hits;
- dust on dashes, landings and knockdowns.

## First start, tutorial and who plays with what

- **First start:** a new installation opens with a picture of the keyboard and of every controller it found, with what each key or button does, and offers a tutorial. Skip goes straight to the title. **Settings → Controls → Setup and Tutorial** opens it again.
- **Keyboards by place, not by letter:** the game asks Windows, macOS or Linux what is printed on each key (`patches/0011`), so the movement keys are where W A S D is on a French or German keyboard too. A number pad is noticed the first time one of its keys is pressed.
- **Tutorial:** ten short lessons against a partner who does not hit back. Each one names the keys of your keyboard and the buttons of your controller, and ends when you have done it. Tab (or a click of the right stick) goes on.
- **Two players:** in Versus, Co-op and the Brawl Room the game gives everybody a device: controllers first, then the keyboard. With one controller, player 1 has it and player 2 has the keyboard. With none, both share the keyboard: W A S D and the number pad, or, without a number pad, the left half and the right half. The line under the fighters says who has what, and **Tab swaps**. Your own key settings come back after the match.

`data/arena/seats.lua`, `data/arena/tutorial.lua`; the pictures are drawn by `tools/setupforge.py`. Details in [docs/CONTROLS.md](docs/CONTROLS.md).

## Adding MUGEN / Ikemen fighters and stages (free)

Players can add any MUGEN or Ikemen character or stage they've downloaded:

1. Put the `.zip`, the `.rar` (all parts of a split RAR) or the extracted folder in the `import` folder next to the game (on Windows: Start Menu → **QuantumAI Arena - Add Fighters folder**). Extract 7z files first.
2. Start the game.

The fighter appears on the select screen, or the stage in the stage list. The title menu's **Add Fighters** shows what happened.

On import, Arena adjusts each character to fit:
- fixes file names whose upper/lower case doesn't match, which breaks many Windows-made characters on macOS;
- resets extreme life, attack and defence to Arena's standard, and sets power to 3 bars (the originals are kept as `*.orig`);
- builds a pause-menu command list if the character has none;
- fits the select strip to the roster. It stays at the bottom, never taller than three full-size rows, so the big portraits, names and labels above it are never covered. Up to 36 fighters use full-size cells; bigger rosters get smaller cells (and smaller portraits and cursors), up to 219 imported fighters one per cell (231 cells in all). Beyond that, imports share cells (alphabetical "slot" cells marked with a **+** badge) and the **Throw** button cycles a cell's fighters: about 7 per cell for 1,500 imports. There is no roster limit.

**Whole MUGEN / Ikemen game builds** (compilations such as "Mega" or "HD Remix" collections) can be dropped in as one folder, `.zip` or `.rar`. Arena reads the build's own roster, the `select.def` its screenpack uses, and imports exactly the fighters and stages listed there. Alternate `.def` files, helpers and leftovers the build's author left out are skipped. Each fighter gets its own folder in `chars/`:
- a fighter's folder is moved as a whole, including alternate versions in subfolders;
- a `.def` lying loose in the build's `chars/` folder gets a new folder with copies of the files it uses;
- files a fighter or stage takes from elsewhere in the build (custom common states in `data/`, voices in `sound/`, `stages/x.sff`, `sound/x.mp3`, `../` paths) are copied into its folder.

Fighters listed in the build but missing from it are reported in `import/import-log.txt`. Whatever is left of a build in `import/_done` (its screenpack, menu sounds and so on) can be deleted afterwards. Importing the same download again, whether as a folder, `.zip` or `.rar`, updates it in place rather than adding duplicates. A 400-fighter, 60-stage test build imported in about 15 seconds. Imported fighters and stages survive game updates: the game re-applies `chars/arena-imports.txt` and `stages/arena-stages.txt` to the roster at every start.

Unpacking is sandboxed: no paths outside the folder, no links, and an unpacked-size limit of 12× the archive (minimum 600 MB). Password-protected RARs are reported rather than opened. The import runs in the background, so the window stays responsive and the title bar shows progress (427 fighters took a few seconds). Two different downloads that use the same folder name are installed side by side (`ryu`, `ryu-2`). Imported fighters use their own inputs; the one-button Throw is for Arena fighters.

Adding MUGEN fighters is free. QuantumAI doesn't host, bundle or sell third-party characters: players bring their own, as with MUGEN itself. The QAI import fee applies only to using an NFT as a skin (see [Wallet link and NFT skins](#wallet-link-and-nft-skins)).

## Controls

Fully rebindable keyboard and controller settings for up to 4 players, from the
title screen (**Controls**) or the in-match pause menu. Defaults: P1 WASD +
U/I/O punches, J/K/L kicks, Space throw; P keyboard Special (Modern); P2 arrows + numpad; controllers use a
fight-pad layout (X/Y/RB punches, A/B/RT kicks, LB throw, LT Special) with stick **and** D-pad. Xbox, PlayStation and Switch controllers (USB or Bluetooth) are detected automatically and get their own button names, light-bar colour and rumble settings.
Full tables and options: [docs/CONTROLS.md](docs/CONTROLS.md).

## Layout

```
chars/<id>/        generated character (def, sff, air, cmd, cns, movelist)
specs/<id>.json    the character's spec — edit this, rerun charforge
stages/            35 HD painted stages (hdstageforge, art/stages-hd/)
data/arena/        screenpack: system.def + generated system.sff, lifebar fonts
data/              lifebars, hit FX, sounds (Ikemen GO Screenpack, CC BY 3.0)
font/              Cinzel, Roboto, Open Sans (all OFL) + engine debug fonts
tools/charforge.py builds a character from a spec (SFFv2 PNG32 writer, AIR/CMD/CNS generators)
tools/motifforge.py builds system.sff + menu.sff, tools/neonforge.py the interface kit neon.sff; tools/hdstageforge.py builds the painted stages
build/             assemble.sh (engine + content → game folder), Windows launcher
save/config.ini    boots the Arena motif at 1920×1080 (16:9, full screen) with the Arena control layout
data/arena/arena.lua  menu module (hexagon title menu, Controls, Arena defaults, controller auto-detection, Add Fighters)
data/arena/vault.lua  QAI Credits, the Vault screen, editions applied in matches
data/arena/tower.lua  Story Tower chapters
data/arena/bossrush.lua  Boss Rush
data/arena/voice.snd  announcer lines (tools/voiceforge.py, Kenney CC0)
chars/<id>/ending.def  Arcade endings (tools/endingforge.py)
data/arena/brawl.lua  Brawl Room: setup, in-match display, results (+ brawl_match.lua)
data/arena/selstrip.lua  the select screen's fighter strip, shared by Arcade's opponent pick and the Brawl Room
stages/<brawl stage>/  the 11 Brawl Room stages, each with its stage character kit/ (platforms, hazard, items) — tools/brawlforge.py + brawlstages.py
data/arena/chain.json on-chain settings (network, Koios, QAI policy, skins policy, tiers, editions)
data/arena/web/    the wallet link page (served by the game on localhost)
tools/arena-shop/  Arena Shop server: edition NFT sales and the NFT import fee (PyCardano)
data/common.cmd    tag-team inputs (Throw + Special)
patches/           engine patches applied by CI (0001 stick + D-pad, 0002 controller detection, 0003 character import, 0004 wallet link, 0005 motif folder path, 0006 Brawl Room, 0007 widescreen select grid)
external/          SDL_GameControllerDB controller mappings (zlib)
.github/workflows/release.yml  builds Windows / macOS / Linux packages from a pinned engine commit
```

## Building

The engine is built from a **pinned commit** of
[ikemen-engine/Ikemen-GO](https://github.com/ikemen-engine/Ikemen-GO) by the
release workflow. Publish a release on GitHub (or run the workflow from the Actions tab
with a version such as `v0.1.4-beta`) and GitHub Actions builds
`QuantumAI-Arena-Setup.exe` (Inno Setup, script in `installer/`),
`QuantumAI-Arena-macOS.dmg` and `QuantumAI-Arena-{Windows,macOS,Linux}.zip`,
each with a SHA-256 file. A release gets one download per platform (the Windows installer, the
macOS disk image and the Linux zip); the portable Windows and macOS zips are added only when
the workflow is run with **portable** ticked. Pushes to `main` only
test the build: nothing is uploaded, so they use no Actions storage. A file of 2 GiB or
more (GitHub's per-file limit for releases) is split into parts with joining instructions.
The quantumai.computer Downloads page can read that release exactly like the Vault's.

Locally (any OS with Go 1.27 and the engine's build deps):

```bash
git clone https://github.com/ikemen-engine/Ikemen-GO engine && (cd engine && ./build/build.sh Linux)   # or Win64 / MacOS
python3 tools/charforge.py --all specs chars
python3 tools/motifforge.py data/arena stages
build/assemble.sh engine dist/QuantumAI-Arena
cd dist/QuantumAI-Arena && ./Ikemen_GO_Linux
```

Quick match from the command line (useful for testing):
`./Ikemen_GO_Linux -p1 axis -p2 bulwark -p1.ai 8 -p2.ai 8 -s vault -rounds 1`
2v2: add `-tmode1 1 -tmode2 1 -p3 volt -p4 cipher`.

## Replacing the placeholder art

Each character's `_frames/` dump (run charforge with `--dump`) shows every
sprite as `group-number.png` with the axis at (80,152) on a 160×160 canvas.
An artist replaces frames one-for-one with the same group/number and axis; the
AIR (timings, collision boxes) and CNS (frame data, damage) keep working.
`tools/charforge.py` can be extended to read PNG frames from a folder instead
of rendering them — that is the Phase 1 → art hand-off.

## Licence

Game content is proprietary to QuantumAI; engine MIT; screenpack lifebars/FX
CC BY 3.0; Open Sans OFL. Full notices in [docs/CREDITS.md](docs/CREDITS.md)
and [LICENSE](LICENSE). No Elecbyte (non-commercial) assets are used.
