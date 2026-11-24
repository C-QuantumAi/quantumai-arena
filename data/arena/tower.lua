-- QuantumAI Arena — Story Tower ("The Tower").
-- Run by the engine's story-mode flow (data/select.def [StoryMode] → path).
-- Six chapters; each one hands you a different fighter, like a story-mode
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
		title = 'CHAPTER 6 · THE VAULT', p1 = 'lior', p2 = 'axis', stage = 'stages/vault.def', final = true,
		story = {
			'The source lies in the Vault, where the quantum keys',
			'of the whole network are kept.',
			'',
			'Waiting there is AXIS, who freed the others first,',
			'and who stood too long in the fork\'s light.',
			'Lior descends to bring the first validator home.',
		},
		you = 'You play Lior ben Iftah',
	},
}

local function run()
	if panel('THE TOWER', {
		'Six chapters. Six fighters. One corrupted signal.',
		'',
		'Each chapter puts you in a different fighter\'s place.',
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
		if V and V.chapterCleared then V.chapterCleared(n, ch.title:gsub('^CHAPTER %d · ', '')) end
	end
	if V and V.towerConquered then V.towerConquered() end
	panel('THE TOWER IS YOURS', {
		'AXIS kneels, and the forked signal goes quiet.',
		'Six fighters stand in the Vault, their minds their own.',
		'',
		'The network will remember who climbed the Tower.',
		'',
		'Title earned: TOWER CHAMPION',
	})
end

local ok, err = pcall(run)
if not ok then print('tower.lua: ' .. tostring(err)) end
setMatchNo(-1)   -- the story is over (cleared, lost or left): back to the title menu
