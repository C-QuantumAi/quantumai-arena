-- QuantumAI Arena — runs one Brawl Room match (started from data/arena/brawl.lua).
local room = arenaBrawlRoom
if room then
	local function chars(list)
		local t = {}
		for _, a in ipairs(list) do t[#t + 1] = a.char end
		return t
	end
	local rules = room.rules or {}
	arenaBrawlSet({ on = true, stocks = room.stocks, pit = rules.pit, top = rules.top, side = rules.side,
		edge = rules.edge, floor = rules.floor })
	toggleLifebarDisplay(true)
	local ok, err = pcall(launchFight, {
		p1char = chars(room.t1),
		p2char = chars(room.t2),
		p1numchars = #room.t1,
		p2numchars = #room.t2,
		p1teammode = 'simul',
		p2teammode = 'simul',
		p1rounds = 1,
		p2rounds = 1,
		time = -1,
		stage = room.stage,
		vsscreen = false,
		victoryscreen = false,
		winscreen = false,
		continue = false,
	})
	if not ok then print('brawl: ' .. tostring(err)) end
	local st = arenaBrawlState()
	toggleLifebarDisplay(false)
	arenaBrawlSet({ on = false })
	if arena_brawl_results then arena_brawl_results(st) end
end
setMatchNo(-1)
