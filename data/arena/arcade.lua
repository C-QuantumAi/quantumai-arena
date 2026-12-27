-- QuantumAI Arena — Arcade: you pick your own fighter on the select screen, then
-- choose every opponent yourself on the "Choose your opponent" screen before each
-- match (no random ladder). Beaten opponents are marked and can't be picked again;
-- the Random card picks one you haven't beaten yet. Then you choose the stage
-- (or Random) on the "Choose the stage" screen.
--
-- Run by the engine as the arcade path (arena.lua hooks start.f_selectMode.luaPath).

local W = 427                 -- motif width (16:9)
local MAX_MATCHES = 6

-- the roster: every playable fighter on the select screen (Arena and imported)
local roster = {}
for row, c in ipairs(main.t_selChars or {}) do
	if c.char and c.char ~= 'randomselect' and c.playable ~= false and (c.hidden or 0) < 2 and c.char_ref ~= nil then
		roster[#roster + 1] = { ref = row - 1, char = c.char, name = c.displayname or c.name or c.char, data = c }
	end
end
local p1ref = start.p[1].t_selected[1].ref

-- the stages (data/arena/arcade_stages.lua, from tools/arcadeforge.py); a stage only shows if the game has it
STAGES = {}
do
	local f = loadfile and loadfile('data/arena/arcade_stages.lua')
	local ok, t = pcall(f or function() end)
	if ok and type(t) == 'table' then
		for _, st in ipairs(t) do
			if main.f_fileExists(st.def) then STAGES[#STAGES + 1] = st end
		end
	end
end
local total = math.min(MAX_MATCHES, #roster)

local pk = {}
local function pkInit()
	if pk.ready ~= nil then return pk.ready end
	local ok, sff = pcall(sffNew, 'data/arena/arcade.sff')
	if not ok or not sff then pk.ready = false return false end
	pk.frame = { [0] = animNew(sff, '1,0, 0,0, -1'), [1] = animNew(sff, '1,1, 0,0, -1') }
	pk.dim = animNew(sff, '1,2, 0,0, -1')
	pk.rand = animNew(sff, '1,3, 0,0, -1')
	pk.big = fontNew('Cinzel_Black.def', -1)
	pk.small = fontNew('Open_Sans.def', -1)
	local function txt(font, align)
		local ti = textImgNew()
		textImgSetFont(ti, font)
		textImgSetLocalcoord(ti, W, 240)
		textImgSetAlign(ti, align or 0)
		return ti
	end
	pk.title, pk.name1, pk.name2, pk.vs, pk.hint = txt(pk.big, 0), txt(pk.big, 1), txt(pk.big, -1), txt(pk.big, 0), txt(pk.small, 0)
	pk.faces, pk.ports, pk.mine = {}, {}, {}
	pk.stagePrev = {}
	for _, st in ipairs(STAGES) do pk.stagePrev[st.preview] = animNew(sff, '2,' .. st.preview .. ', 0,0, -1') end
	pk.stageRand = animNew(sff, '2,99, 0,0, -1')
	pk.line = txt(pk.small, 0)
	if rectNew then
		local okr, r = pcall(rectNew)
		if okr and r then pk.rect = r rectSetLocalcoord(r, W, 240) end
	end
	pk.ready = true
	return true
end

local function put(ti, text, x, y, sc, r, g, b)
	textImgSetText(ti, text)
	textImgSetScale(ti, sc, sc)
	textImgSetPos(ti, x, y)
	textImgSetColor(ti, r or 234, g or 240, b or 250, 255)
	textImgDraw(ti)
end

-- Lua anims are placed in a 320x240 frame centred on the 427-wide screen
local function anim(a, x, y, sx, sy, facing)
	animSetScale(a, sx, sy or sx)
	animSetFacing(a, facing or 1)
	animSetPos(a, x - (W - 320) / 2, y)
	animUpdate(a)
	animDraw(a)
end

-- a fighter's face (9000,0) or big portrait (9000,1), scaled like the select screen does
local function charSprite(cache, f, grp)
	local a = cache[f.ref]
	if a == nil then
		a = animGetPreloadedCharData(f.data.char_ref, 9000, grp) or false
		cache[f.ref] = a
	end
	return a
end
local function charScale(f)
	return (f.data.portraitscale or 1) * 320 / (f.data.localcoord or 320)
end

-- the same strip as the select screen (data/arena/selstrip.lua reads [Select Info]),
-- so the opponent pick looks and sits exactly like P1's pick
local SS
do
	local f = loadfile and loadfile('data/arena/selstrip.lua')
	local ok, m = pcall(f or function() end)
	if ok and type(m) == 'table' then SS = m end
end

-- returns a roster entry, or nil to leave Arcade
local function pickOpponent(match, beaten)
	if not pkInit() or not SS then
		return roster[((match - 1) % #roster) + 1]
	end
	local n = #roster + 1               -- + Random
	local L = SS.layout(n)
	local CELL, y0 = L.cell, L.y0
	local i = 1
	for k, f in ipairs(roster) do
		if not beaten[f.ref] and f.ref ~= p1ref then i = k break end
	end
	local p1 = start.f_getCharData(p1ref)
	local p1f = { ref = p1ref, data = p1 }
	local done = motif.option_info.menu.done.key
	local snd = function(s) sndPlay(motif.Snd, s[1], s[2]) end
	local bg = motif.selectbgdef
	bgReset(bg.BGDef)
	resetKey(); esc(false)
	while true do
		clearColor(bg.bgclearcolor[1], bg.bgclearcolor[2], bg.bgclearcolor[3])
		bgDraw(bg.BGDef, 0)
		put(pk.title, 'MATCH ' .. match .. ' / ' .. total .. '  ·  CHOOSE YOUR OPPONENT', W / 2, 20, .42)
		-- you, on the left
		if arenaVault then arenaVault.viewer = nil end   -- your own fighter wears what you equipped, the others the CPU's edition
		local a = charSprite(pk.mine, p1f, 1)
		if arenaVault then arenaVault.viewer = 'cpu' end
		if a then anim(a, 6, 34, charScale(p1f), nil, 1) end
		put(pk.name1, (p1.displayname or p1.name or ''):upper(), 8, y0 - 20, .5, 200, 220, 255)
		-- the opponent under the cursor, on the right
		local f = roster[i]
		if f then
			local b = charSprite(pk.ports, f, 1)
			if b then anim(b, W - 6, 34, charScale(f), nil, -1) end
			put(pk.name2, f.name:upper(), W - 8, y0 - 20, .5, 255, 200, 160)
		else
			anim(pk.rand, W - 126, 50, 120 / 128, 120 / 128)
			put(pk.name2, 'RANDOM', W - 8, y0 - 20, .5, 255, 200, 160)
		end
		put(pk.vs, 'VS', W / 2, 120, 1.2, 255, 150, 60)
		-- the strip: same cells, size and place as the select screen
		SS.keepVisible(L, i)
		for k = 1, n do
			local x, y = SS.cellXY(L, k)
			if x then
				local g = roster[k]
				SS.cellBg(L, x, y)
				if g then
					if not SS.face(L, g.ref + 1, x, y) then
						local face = charSprite(pk.faces, g, 0)
						if face then anim(face, x, y, charScale(g) * CELL / 25) end
					end
					if beaten[g.ref] then anim(pk.dim, x, y, CELL / 128) end
				elseif not SS.random(L, x, y) then
					anim(pk.rand, x, y, CELL / 128)
				end
				anim(pk.frame[k == i and 1 or 0], x, y, CELL / 128)
			end
		end
		if pk.rect then
			SS.scrollbar(L, function(x, y, w, h, r, g, b)
				rectSetColor(pk.rect, r, g, b)
				rectSetWindow(pk.rect, x, y, x + w, y + h)
				rectUpdate(pk.rect)
				rectDraw(pk.rect, 0)
			end)
		end
		put(pk.hint, 'Arrows: choose   ·   Enter or Cross/A: fight   ·   Esc or B/Circle: quit Arcade', W / 2, y0 - 7, .26, 150, 170, 200)
		refresh()
		-- input
		if esc() or getInput(-1, motif.option_info.menu.cancel.key) then
			esc(false)
			snd(motif.select_info.cancel and motif.select_info.cancel.snd or motif.option_info.cancel.snd)
			return nil
		elseif getInput(-1, done) then
			local pick = roster[i]
			if pick == nil then   -- Random: any fighter not beaten yet (not yourself if possible)
				local pool = {}
				for _, g in ipairs(roster) do if not beaten[g.ref] and g.ref ~= p1ref then pool[#pool + 1] = g end end
				if #pool == 0 then for _, g in ipairs(roster) do if not beaten[g.ref] then pool[#pool + 1] = g end end end
				if #pool == 0 then pool = roster end
				pick = pool[math.random(1, #pool)]
			end
			if not beaten[pick.ref] then
				snd(motif.option_info.cursor.done.snd)
				return pick
			end
		else
			local dir = nil
			for _, k in ipairs({'R', 'L', 'D', 'U'}) do
				if getInput(-1, {k}) then dir = k break end
			end
			if dir then
				i = SS.move(L, i, dir)
				snd(motif.option_info.cursor.move.snd)
			end
		end
	end
end

-- returns a stage .def, or nil to go back to the opponent picker
local stageIdx = 1
local function pickStage(match, opp)
	if not pkInit() or #STAGES == 0 then return '' end
	local n = #STAGES + 1               -- + Random
	local cols = math.min(n, 4)
	local CW_, CH_, GX, GY = 74, 41.6, 80, 48
	local rows = math.ceil(n / cols)
	local x0 = W / 2 - (cols * GX - (GX - CW_)) / 2
	local y0 = 134
	local VIS = 2                       -- rows on screen; the rest scroll into view
	local top = 0
	local i = stageIdx
	local function keepVisible()
		local r = math.floor((i - 1) / cols)
		if r < top then top = r elseif r >= top + VIS then top = r - VIS + 1 end
	end
	keepVisible()
	local done = motif.option_info.menu.done.key
	local snd = function(s) sndPlay(motif.Snd, s[1], s[2]) end
	local bg = motif.selectbgdef
	bgReset(bg.BGDef)
	resetKey(); esc(false)
	while true do
		clearColor(bg.bgclearcolor[1], bg.bgclearcolor[2], bg.bgclearcolor[3])
		bgDraw(bg.BGDef, 0)
		put(pk.title, 'MATCH ' .. match .. ' / ' .. total .. '  ·  CHOOSE THE STAGE', W / 2, 20, .42)
		local st = STAGES[i]
		-- the big preview
		local big = st and pk.stagePrev[st.preview] or pk.stageRand
		anim(big, W / 2 - 80, 32, 160 / 672)
		anim(pk.frame[0], W / 2 - 80, 32, 160 / 128, 90 / 128)
		local nm = st and st.name:upper() or 'RANDOM STAGE'
		put(pk.name1, nm, W / 2 + 88, 44, .42 * math.min(1, 14.5 / #nm), 255, 200, 160)   -- long names shrink to stay on the screen
		local y = 58
		local text = st and st.blurb or 'Any of the stages, picked when the fight starts.'
		local line = ''
		for word in text:gmatch('%S+') do
			if #line + #word > 22 and line ~= '' then put(pk.line, line, W / 2 + 88 + 56, y, .26) y = y + 9 line = word
			else line = (line == '') and word or (line .. ' ' .. word) end
		end
		if line ~= '' then put(pk.line, line, W / 2 + 88 + 56, y, .26) end
		-- the cards
		for k = 1, n do
			local c, r = (k - 1) % cols, math.floor((k - 1) / cols) - top
			if r >= 0 and r < VIS then
				local x, yy = x0 + c * GX, y0 + r * GY
				local s2 = STAGES[k]
				anim(s2 and pk.stagePrev[s2.preview] or pk.stageRand, x, yy, CW_ / 672)
				anim(pk.frame[k == i and 1 or 0], x, yy, CW_ / 128, CH_ / 128)
			end
		end
		-- scroll hints: more stages above / below
		if top > 0 then put(pk.hint, 'more stages above  ( Up )', W / 2, y0 - 5, .26, 255, 220, 140) end
		if top + VIS < rows then put(pk.hint, 'more stages below  ( Down )', W / 2, y0 + VIS * GY - 1, .26, 255, 220, 140) end
		put(pk.hint, 'Arrows: choose   ·   Enter or Cross/A: fight   ·   Esc or B/Circle: back to opponents', W / 2, 236, .26, 150, 170, 200)
		refresh()
		if esc() or getInput(-1, motif.option_info.menu.cancel.key) then
			esc(false)
			snd(motif.option_info.cancel.snd)
			return nil
		elseif getInput(-1, done) then
			snd(motif.option_info.cursor.done.snd)
			stageIdx = i
			local pick = STAGES[i] or STAGES[math.random(1, #STAGES)]
			return pick.def
		else
			local d = 0
			if getInput(-1, {'R'}) then d = 1 elseif getInput(-1, {'L'}) then d = -1
			elseif getInput(-1, {'D'}) then d = cols elseif getInput(-1, {'U'}) then d = -cols end
			if d ~= 0 then
				i = ((i - 1 + d) % n) + 1
				keepVisible()
				snd(motif.option_info.cursor.move.snd)
			end
		end
	end
end

-- ── the run ──
if main.storyboard.intro and matchNo() == 1 and not continued() then
	launchStoryboard(start.f_getCharData(p1ref).intro)
end
arenaArcadeBeaten = arenaArcadeBeaten or {}
if matchNo() == 1 then arenaArcadeBeaten = {} end
local beaten = arenaArcadeBeaten
for m = matchNo(), total do
	local opp, stage
	while true do
		opp = pickOpponent(m, beaten)
		if arenaVault then arenaVault.viewer = nil end
		if opp == nil then
			setMatchNo(-1)
			return
		end
		stage = pickStage(m, opp)
		if stage ~= nil then break end
	end
	local fight = { p2char = { opp.char }, p2numchars = 1 }
	if stage ~= '' then fight.stage = stage end
	if not launchFight(fight) then return end
	beaten[opp.ref] = true
end
if main.storyboard.ending then
	local ending = start.f_getCharData(p1ref).ending
	-- an edition with its own look has its own ending pictures (tools/endingforge.py)
	if ending and arenaVault and arenaVault.lookOn and arenaVault.lookOn(start.f_getCharData(p1ref).char_ref) then
		local e = ending:gsub('ending%.def$', 'ending-edition.def')
		if main.f_fileExists(e) then ending = e end
	end
	if not launchStoryboard(ending) and motif.default_ending.enabled then
		launchStoryboard(motif.default_ending.storyboard)
	end
end
setMatchNo(-1)
