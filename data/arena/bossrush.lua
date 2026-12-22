-- QuantumAI Arena — Boss Rush.
-- Run by the engine's story-mode flow (data/select.def [StoryMode] → path).
-- The five archangels against the powers of darkness, one after another, with no continues.
-- Clear it for QAI Credits and the Divine Edition of all five archangels; the Vault keeps your best time
-- (data/arena/vault.lua).

local V = arenaVault

local function panel(title, lines)
	if V and V.storyPanel then return V.storyPanel(title, lines) end
	return true
end

local BOUTS = {
	{ title = 'BOUT 1 · MOUNT SINAI', p1 = 'gabriel', p2 = 'nephilim', stage = 'stages/sinai.def', ai = 6,
	  line = 'Gabriel brings the word to the giant who claimed the mountain.' },
	{ title = 'BOUT 2 · THE GARDEN OF EDEN', p1 = 'raphael', p2 = 'angel', stage = 'stages/eden.def', ai = 6,
	  line = 'Raphael, who heals, stands against the Angel of Death.' },
	{ title = 'BOUT 3 · SODOM & GOMORRAH', p1 = 'uriel', p2 = 'sitra', stage = 'stages/sodom.def', ai = 7,
	  line = 'Uriel answers the Other Side with fire from above.' },
	{ title = 'BOUT 4 · AYIN SOPH', p1 = 'metatron', p2 = 'satan', stage = 'stages/ayinsoph.def', ai = 7,
	  line = 'The Adversary reaches the endless light. Metatron drives him out.' },
	{ title = 'FINAL BOUT · HEAVEN\'S GATES', p1 = 'michael', p2 = 'satan', stage = 'stages/heaven/heaven.def', ai = 8,
	  line = 'Who is like God? Michael casts the dragon down, as he did once before.' },
}

local function clock()
	local ok, t = pcall(os.time)
	return ok and t or 0
end

local function mmss(s)
	return string.format('%d:%02d', math.floor(s / 60), s % 60)
end

local function run()
	local best = V and V.bossRushBest and V.bossRushBest() or nil
	if panel('BOSS RUSH', {
		'The five archangels against the powers of darkness.',
		'Five bouts in a row, the last ones at full strength.',
		'',
		'No continues: lose once and the rush is over.',
		'Clear it to earn QAI Credits and unlock the Divine Edition',
		'of all five archangels.' .. (best and ('  Best time ' .. mmss(best)) or ''),
		'',
		'Press any button to begin  ·  Esc to leave',
	}) == false then
		return
	end
	local start = clock()
	for n, b in ipairs(BOUTS) do
		if panel(b.title, { b.line, '', 'Bout ' .. n .. ' of ' .. #BOUTS .. '  ·  any button to fight' }) == false then return end
		local ok = launchFight{
			p1char = { b.p1 },
			p2char = { b.p2 },
			p1numchars = 1,
			p2numchars = 1,
			stage = b.stage,
			ai = b.ai,
			continue = false,
		}
		if not ok then
			panel('THE RUSH IS OVER', { 'You fell in bout ' .. n .. ' of ' .. #BOUTS .. '.', '', 'Rest, and rise again.' })
			return
		end
	end
	local secs = math.max(0, clock() - start)
	local first, newBest = false, false
	if V and V.bossRushCleared then first, newBest = V.bossRushCleared(secs) end
	panel('THE DRAGON IS CAST DOWN', {
		'Darkness is driven from the Arena, and the gates hold.',
		'',
		'Time ' .. mmss(secs) .. (newBest and '  ·  new best' or ''),
		first and 'Divine Edition unlocked for all five archangels.' or '',
		'',
		'Title earned: HOST OF HEAVEN',
	})
end

local ok, err = pcall(run)
if not ok then print('bossrush.lua: ' .. tostring(err)) end
setMatchNo(-1)   -- back to the title menu
