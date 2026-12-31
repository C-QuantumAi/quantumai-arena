-- QuantumAI Arena — Story Tower ("The Tower").
-- Run by the engine's story-mode flow (data/select.def [StoryMode] → path).
-- Twenty-nine chapters; each one hands you a fighter, like a story-mode
-- climb. Lose and you can continue; press Esc on a chapter card to leave.
-- First-time chapter clears and conquering the Tower award QAI Credits
-- (data/arena/vault.lua).

local V = arenaVault

local function panel(title, lines)
	if V and V.storyPanel then return V.storyPanel(title, lines) end
	return true
end

local CHAPTERS = {
	{
		title = 'CHAPTER 1 · GENESIS BLOCK', p1 = 'axis', p2 = 'volt', stage = 'stages/genesis.def',
		story = {
			'A forked signal tears through the QuantumAI network.',
			'Every fighter it touches turns on the others.',
			'',
			'AXIS, the first validator, reaches the Genesis Block',
			'and finds Volt already there, crackling with corrupted',
			'current. Break the signal\'s hold on him.',
		},
		you = 'You play AXIS',
	},
	{
		title = 'CHAPTER 2 · MEMPOOL SURGE', p1 = 'volt', p2 = 'cipher', stage = 'stages/mempool.def',
		story = {
			'Freed, Volt remembers where the signal came from:',
			'a flood of forged transactions in the Mempool.',
			'',
			'Cipher guards the queue, rewriting every block that',
			'passes. Volt has speed. Cipher has secrets.',
		},
		you = 'You play Volt',
	},
	{
		title = 'CHAPTER 3 · THE LEDGER', p1 = 'cipher', p2 = 'bulwark', stage = 'stages/ledger.def',
		story = {
			'Cipher traces the forgeries to the Ledger Hall,',
			'where Bulwark stands sworn to protect the record.',
			'',
			'But the signal has reached him too. He will not let',
			'anyone through, not even to save the chain.',
		},
		you = 'You play Cipher',
	},
	{
		title = 'CHAPTER 4 · ROOFTOP OATH', p1 = 'bulwark', p2 = 'yosef', stage = 'stages/rooftop.def',
		story = {
			'High above the city, Yosef ben Ephraim keeps watch',
			'with his blade, waiting for whoever comes next.',
			'',
			'Bulwark comes to warn him. Yosef sees only another',
			'fighter the signal has turned. Steel answers first.',
		},
		you = 'You play Bulwark',
	},
	{
		title = 'CHAPTER 5 · THIRD HEIGHTS', p1 = 'yosef', p2 = 'lior', stage = 'stages/third-heights/third-heights.def',
		story = {
			'Yosef climbs to the Third Heights, where the light',
			'is too bright to look at.',
			'',
			'Lior ben Iftah, the winged guardian, bars the way.',
			'"Prove your heart is your own," he says,',
			'"and I will walk beside you."',
		},
		you = 'You play Yosef ben Ephraim',
	},
	{
		title = 'CHAPTER 6 · MOUNT SINAI', p1 = 'lior', p2 = 'nephilim', stage = 'stages/sinai.def',
		story = {
			'The signal\'s echo leads Lior to the foot of Mount Sinai,',
			'where the tablets of the Law still blaze on the summit.',
			'',
			'The Nephilim, a giant of the old world, has claimed',
			'the mountain, the signal roaring in his blood.',
			'The Law will not be taken. Stand your ground.',
		},
		you = 'You play Lior ben Iftah',
	},
	{
		title = 'CHAPTER 7 · TOWER OF BABYLON', p1 = 'nephilim', p2 = 'satan', stage = 'stages/babylon.def',
		story = {
			'Freed, the giant remembers who woke him: a tower is',
			'rising over Babylon, built from forged blocks to reach',
			'the top of the network.',
			'',
			'Satan oversees the work, whispering the signal into',
			'every brick. The Nephilim goes to tear it down.',
		},
		you = 'You play the Nephilim',
	},
	{
		title = 'CHAPTER 8 · SANDS OF EGYPT', p1 = 'theodore', p2 = 'angel', stage = 'stages/egypt.def',
		story = {
			'The forged blocks were quarried in Egypt. General',
			'Theodore marches into an arena between the pyramids',
			'with orders to end the corruption at its source.',
			'',
			'The Angel of Death waits in the sand, his sword burning.',
			'He does not take sides. He takes the fallen.',
		},
		you = 'You play General Theodore',
	},
	{
		title = 'CHAPTER 9 · ROMAN COLISEUM', p1 = 'israel', p2 = 'stuntz', stage = 'stages/coliseum.def',
		story = {
			'In Rome the crowd is already on its feet. The signal',
			'has made the Coliseum its stage, and Super Stuntz',
			'its champion.',
			'',
			'Israel steps onto the sand to win back his friend,',
			'not the crowd.',
		},
		you = 'You play Israel',
	},
	{
		title = 'CHAPTER 10 · SODOM & GOMORRAH', p1 = 'gabriel', p2 = 'sitra', stage = 'stages/sodom.def',
		story = {
			'Fire falls on the cities of the plain. Archangel Gabriel',
			'was sent to lead the last of the righteous out before',
			'the end, and they are already on the mountain road.',
			'',
			'The Sitra Achra feeds on the burning and the signal both,',
			'and it stands in the road. Hold it there. Do not look back.',
		},
		you = 'You play Archangel Gabriel',
	},
	{
		title = 'CHAPTER 11 · THE WALLS OF JERICHO', p1 = 'michael', p2 = 'rossella', stage = 'stages/jericho.def',
		story = {
			'Seven days of trumpets, and on the seventh the walls',
			'of Jericho begin to fall.',
			'',
			'Archangel Michael, captain of the host, walks through the',
			'dust. Rossella holds the breach with the signal in her',
			'knives. Win her back before the walls come down.',
		},
		you = 'You play Archangel Michael',
	},
	{
		title = 'CHAPTER 12 · SPLITTING THE RED SEA', p1 = 'uriel', p2 = 'theodore', stage = 'stages/redsea.def',
		story = {
			'The sea stands up in two walls and the people cross on',
			'dry ground. Archangel Uriel, the fire of God, burns as',
			'the pillar between them and the chariots behind.',
			'',
			'The signal has General Theodore leading the pursuit.',
			'Stop him on the sea floor before the waters close.',
		},
		you = 'You play Archangel Uriel',
	},
	{
		title = 'CHAPTER 13 · AYIN SOPH', p1 = 'metatron', p2 = 'satan', stage = 'stages/ayinsoph.def',
		story = {
			'Beyond every gate is Ayin Soph, the endless light, and',
			'the corrupted signal has followed the fighters there.',
			'',
			'Metatron, the scribe beside the Throne, keeps the record',
			'of everything that was ever written. The Satan has come',
			'to rewrite it. Close the book on him.',
		},
		you = 'You play Metatron',
	},
	{
		title = 'CHAPTER 14 · LILITH\'S LAIR', p1 = 'raphael', p2 = 'lilith', stage = 'stages/lilith.def',
		story = {
			'One road into the Vault runs under the earth, through',
			'a hall of chains and burning letters. Lilith keeps it.',
			'She was old when the first wall was built, and the',
			'signal has offered her everyone who passes.',
			'',
			'Archangel Raphael heals. Lilith drinks what he mends.',
			'He once bound a demon in Egypt. Bind this one.',
		},
		you = 'You play Archangel Raphael',
	},
	{
		title = 'CHAPTER 15 · THE LAND OF CAIN', p1 = 'yosef', p2 = 'cain', stage = 'stages/cain.def',
		story = {
			'There is a field on the road that belongs to no one.',
			'Two altars smoke in it, and only one of them was',
			'ever answered. The signal has told Cain that Yosef',
			'is a brother too.',
			'',
			'Whoever strikes him down is paid back sevenfold.',
			'So Yosef ben Ephraim must pass him, not judge him.',
		},
		you = 'You play Yosef ben Ephraim',
	},
	{
		title = 'CHAPTER 16 · NOAH\'S ARK', p1 = 'noah', p2 = 'nephilim', stage = 'stages/ark.def',
		story = {
			'The rain has started and it will not stop. On the deck',
			'of the Ark, Noah counts the animals one last time.',
			'',
			'Something comes up out of the sea and takes hold of the',
			'rail. The signal has told Nephilim there is still room.',
			'There is not. Hold the deck until the water carries you.',
		},
		you = 'You play Noah',
	},
	{
		title = 'CHAPTER 17 · THE THRONE OF EGYPT', p1 = 'israel', p2 = 'ramses', stage = 'stages/egypt.def',
		story = {
			'Pharaoh Ramses has held Egypt longer than anyone can',
			'remember, and now he holds the signal too. He has it',
			'carved on every wall between here and the river.',
			'',
			'Israel comes to him with one sentence, and it is short:',
			'let them go. Ramses hardens his heart and draws both',
			'blades.',
		},
		you = 'You play Israel',
	},
	{
		title = 'CHAPTER 18 · THE TRIUMPH OF ROME', p1 = 'lior', p2 = 'titus', stage = 'stages/coliseum.def',
		story = {
			'General Titus has come home to a full Coliseum. He has',
			'taken a city, and the signal has promised him the rest.',
			'',
			'Lior ben Iftah watched that city burn. He does not want',
			'an arch and he does not want revenge. He wants what was',
			'carried off, and Titus is standing in front of it.',
		},
		you = 'You play Lior ben Iftah',
	},
	{
		title = 'CHAPTER 19 · THE HUNTER KING', p1 = 'noah', p2 = 'nimrod', stage = 'stages/babylon.def',
		story = {
			'Noah saved what was left of the world so that it could',
			'begin again. It has begun with a tower.',
			'',
			'King Nimrod built it, and he is Noah\'s own blood: the',
			'son of his son\'s son. The signal has told him that no',
			'flood can reach the top. The old man has come to tell',
			'him otherwise.',
		},
		you = 'You play Noah',
	},
	{
		title = 'CHAPTER 20 · LET MY PEOPLE GO', p1 = 'moses', p2 = 'ramses', stage = 'stages/redsea.def',
		story = {
			'Ramses let them go. Then he changed his mind.',
			'',
			'The sea stands open behind Moses, and his people are',
			'still crossing. Six hundred chariots stop at the shore,',
			'and one man steps down with a blade in each hand.',
			'The signal rides with him. Hold him here until the last',
			'of them is over.',
		},
		you = 'You play Moses',
	},
	{
		title = 'CHAPTER 21 · DAVID AND GOLIATH', p1 = 'david', p2 = 'goliath', stage = 'stages/jericho.def',
		story = {
			'For forty days a man in bronze has walked down between',
			'two armies and asked for someone to fight him. The',
			'signal has made him louder.',
			'',
			'Nobody would go. So they sent for the shepherd who is',
			'king now, and he has come the way he came the first',
			'time: across the open ground, running.',
		},
		you = 'You play King David',
	},
	{
		title = 'CHAPTER 22 · THE QUEEN OF THE SOUTH', p1 = 'makeda', p2 = 'titus', stage = 'stages/sheba.def',
		story = {
			'Rome sent an army to Sheba once, for the incense. It',
			'ran out of water six days from the walls.',
			'',
			'General Titus has brought more water. The signal told',
			'him what is behind the great dam, and what it would',
			'cost her to lose it. Queen Makeda comes down the',
			'temple steps to ask him one hard question.',
		},
		you = 'You play Queen Makeda',
	},
	{
		title = 'CHAPTER 23 · THE OATH OF HERMON', p1 = 'michael', p2 = 'shemyaza', stage = 'stages/frozen.def',
		story = {
			'Two hundred of them swore an oath on a mountain once,',
			'so that no one could go back alone. Their captain has',
			'slipped his chains.',
			'',
			'Where he came down, the war stopped in the middle of',
			'a morning and froze. Nothing moves in that city but',
			'him. Michael lands in the snow to finish it.',
		},
		you = 'You play Archangel Michael',
	},
	{
		title = 'CHAPTER 24 · BURIED IN DUDAEL', p1 = 'raphael', p2 = 'azazel', stage = 'stages/sands.def',
		story = {
			'Raphael has done this before. He tied Azazel hand and',
			'foot and left him in the desert, under sharp stones.',
			'',
			'Someone has moved the stones. Egypt is down there, and',
			'Rome, and the swords of both, and now they hum with',
			'the signal. The healer goes back to close the place',
			'a second time.',
		},
		you = 'You play Archangel Raphael',
	},
	{
		title = 'CHAPTER 25 · THE STAR READER', p1 = 'uriel', p2 = 'kokabiel', stage = 'stages/ledger.def',
		story = {
			'The stars over the Sky Ledger are in the wrong order.',
			'Someone has moved them to spell the signal out, and',
			'every node on the network is reading it.',
			'',
			'Only one angel ever taught that alphabet. Uriel keeps',
			'the lights of heaven, and wants them put back.',
		},
		you = 'You play Archangel Uriel',
	},
	{
		title = 'CHAPTER 26 · SAMAEL\'S THRONE', p1 = 'moses', p2 = 'samael', stage = 'stages/throne.def',
		story = {
			'They say the angel with the sword came for Moses once,',
			'and went home without him. This is the home.',
			'',
			'Bones to the ceiling, green water, and a chair at the',
			'end. The signal only had to ask Samael one question.',
			'Moses comes down the steps with the staff he had the',
			'last time.',
		},
		you = 'You play Moses',
	},
	{
		title = 'CHAPTER 27 · APOCALYPSE NOW', p1 = 'rossella', p2 = 'satan', stage = 'stages/apocalypse.def',
		story = {
			'The fork reaches the streets. The last train has stopped',
			'on its bridge, and there is lava where the avenue was.',
			'',
			'Rossella fought for the signal once, at Jericho. She',
			'remembers all of it. The one who gave the orders is',
			'standing at the crossing, waiting for the light to',
			'change.',
		},
		you = 'You play Rossella',
	},
	{
		title = 'CHAPTER 28 · END OF TIMES', p1 = 'yosef', p2 = 'armilus', stage = 'stages/endtimes.def',
		story = {
			'Every old book gets to this page. A king comes out of a',
			'stone, asks the whole world for its crowns, and the',
			'world hands them over.',
			'',
			'One city is left, and one man from the house of Joseph',
			'walks out to meet him. The books do not agree on how it',
			'ends. Yosef has read them all.',
		},
		you = 'You play Yosef ben Ephraim',
	},
	{
		title = 'CHAPTER 29 · THE VAULT', p1 = 'yosef', p2 = 'axis', stage = 'stages/vault.def', final = true,
		story = {
			'The source lies in the Vault, where the quantum keys',
			'of the whole network are kept.',
			'',
			'Waiting there is AXIS, who freed the others first,',
			'and who stood too long in the fork\'s light.',
			'Yosef descends to bring the first validator home.',
		},
		you = 'You play Yosef ben Ephraim',
	},
}

local function run()
	if panel('THE TOWER', {
		'Twenty-nine chapters. One corrupted signal.',
		'',
		'Each chapter puts you in a fighter\'s place.',
		'Lose and you can continue. Clearing a chapter for the',
		'first time earns QAI Credits for the Vault.',
		'',
		'Press any button to begin  ·  Esc to leave',
	}) == false then
		return
	end
	for n, ch in ipairs(CHAPTERS) do
		local lines = {}
		for _, l in ipairs(ch.story) do lines[#lines + 1] = l end
		lines[#lines + 1] = ''
		lines[#lines + 1] = ch.you .. '  ·  any button to fight'
		if panel(ch.title, lines) == false then return end
		local ok = launchFight{
			p1char = { ch.p1 },
			p2char = { ch.p2 },
			p1numchars = 1,
			p2numchars = 1,
			stage = ch.stage,
		}
		if not ok then return end   -- left the match, or chose not to continue
		if V and V.chapterCleared then V.chapterCleared(n, (ch.title:gsub('^CHAPTER %d+ · ', ''))) end
	end
	if V and V.towerConquered then V.towerConquered() end
	panel('THE TOWER IS YOURS', {
		'AXIS kneels, and the forked signal goes quiet.',
		'Every fighter stands in the Vault, their mind their own.',
		'',
		'The network will remember who climbed the Tower.',
		'',
		'Title earned: TOWER CHAMPION',
	})
end

local ok, err = pcall(run)
if not ok then print('tower.lua: ' .. tostring(err)) end
setMatchNo(-1)   -- the story is over (cleared, lost or left): back to the title menu
