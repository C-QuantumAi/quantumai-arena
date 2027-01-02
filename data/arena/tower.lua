-- QuantumAI Arena — the story.
-- Run by the engine's story-mode flow (data/select.def [StoryMode] → path). What happens, and where it is written,
-- is in data/arena/story.lua; this file shows it and plays it.
-- Every chapter is one against one, and hands you a fighter. The last one is three against three, all at once:
-- you choose which of the three you lead. Lose and you can continue; Esc on a card leaves.
-- The list of chapters remembers how far you are (save/arena_vault.lua). First-time clears earn QAI Credits.

local V = arenaVault
local N = arenaNeon            -- the interface kit: data/arena/neon.lua
local W = 427
local S
do
	local f = loadfile and loadfile('data/arena/story.lua')
	local ok, t = pcall(f or function() end)
	if ok and type(t) == 'table' then S = t end
end
if not S then setMatchNo(-1) return end
local CH = S.chapters
local ROMAN = { 'I', 'II', 'III', 'IV', 'V', 'VI' }

-- ── stages and fighters ──
local STAGES = {}
do
	local f = loadfile and loadfile('data/arena/arcade_stages.lua')
	local ok, t = pcall(f or function() end)
	if ok and type(t) == 'table' then for _, st in ipairs(t) do STAGES[st.id] = st end end
end
local function stageOf(c)
	local st = STAGES[c.stage]
	if st and main.f_fileExists(st.def) then return st end
	return STAGES[c.fallback or 'ledger'] or { def = 'stages/ledger.def', name = '' }
end
local function dataOf(id)
	local ok, ref = pcall(start.f_getCharRef, id)
	if not ok or not ref then return nil end
	local ok2, d = pcall(start.f_getCharData, ref)
	return ok2 and d or nil
end
local function nameOf(id)
	local d = dataOf(id)
	return d and (d.displayname or d.name) or id
end

-- ── progress ──
local function cleared(n) return V and V.state and V.state.tower and CH[n] and V.state.tower['s_' .. CH[n].id] == true end
local function nextChapter()
	for n = #CH, 1, -1 do if cleared(n) then return math.min(n + 1, #CH) end end      -- one past the furthest; chapters added in between are open
	return 1
end

-- ── drawing ──
local D = {}
local function init()
	if D.ready ~= nil then return D.ready end
	if not N then D.ready = false return false end
	D.pics, D.ports = {}, {}
	local oks, sff = pcall(sffNew, 'data/arena/arcade.sff')
	D.sff = oks and sff or nil
	D.ready = true
	return true
end
-- Lua anims are placed in a 320x240 frame centred on the 427-wide screen
local function anim(a, x, y, sx, facing)
	animSetScale(a, sx, sx)
	animSetFacing(a, facing or 1)
	animSetPos(a, x - (W - 320) / 2, y)
	animUpdate(a)
	animDraw(a)
end
local function picture(c)
	if c.scene then       -- a picture of its own (tools/storyart.py): 1708 pixels wide
		if D.scene == nil then local ok, f = pcall(sffNew, 'data/arena/story.sff') D.scene = ok and f or false end
		if D.scene then
			local k = 'scene' .. c.scene
			if D.pics[k] == nil then D.pics[k] = animNew(D.scene, c.scene .. ',0, 0,0, -1') or false end
			if D.pics[k] then return D.pics[k], W / 1708 end
		end
	end
	local st = stageOf(c)
	if not D.sff or not st.preview then return nil end
	if D.pics[st.preview] == nil then D.pics[st.preview] = animNew(D.sff, '2,' .. st.preview .. ', 0,0, -1') or false end
	return D.pics[st.preview] or nil
end
local function backdrop(c, dark)
	clearColor(6, 8, 16)
	local p, k = picture(c)
	if p then anim(p, 0, 0, k or W / 672) end
	N.veil(0, 0, W, 240, dark / 256)
end
local function portrait(id, x, y, k, facing)
	local d = dataOf(id)
	if not d or d.char_ref == nil then return end
	local key = id .. facing
	if D.ports[key] == nil then
		local ok, a = pcall(animGetPreloadedCharData, d.char_ref, 9000, 1)
		D.ports[key] = ok and a or false
	end
	if D.ports[key] then anim(D.ports[key], x, y, k * (d.portraitscale or 1) * 320 / (d.localcoord or 320), facing) end
end
local function snd(s) if s then sndPlay(motif.Snd, s[1], s[2]) end end
local function done() return getInput(-1, motif.option_info.menu.done.key) end
local function left() return esc() or getInput(-1, motif.option_info.menu.cancel.key) end
local function calm() pcall(playBgm, { bgm = 'sound/arcadia.ogg', loop = 1, volume = 100 }) end

-- the words, in a dark panel at the foot of the screen; they come as if someone were telling it
local GOLD, LIGHT = { 232, 200, 128 }, { 236, 242, 247 }
local SIZE, STEP, WIDE = 9.4, 11.6, W - 46
local function layout(text)
	local L = {}
	for i, p in ipairs(text) do
		if i > 1 then L[#L + 1] = false end
		for _, l in ipairs(N.wrap(p, WIDE, SIZE)) do L[#L + 1] = l end
	end
	local h, n = 0, 0
	for _, l in ipairs(L) do h = h + (l and STEP or STEP * .45) n = n + (l and #l or 12) end
	return L, h, n
end
local function words(L, h, shown, src)
	local top = 221 - h
	N.veil(0, top - 12, W, 240 - top + 12, .80)
	N.tex('foot', 0, top - 14, W, 4)
	local y, left_ = top + 2, shown
	for _, l in ipairs(L) do
		if l then
			if left_ > 0 then N.say(left_ >= #l and l or l:sub(1, left_), 23, y, SIZE, { c = LIGHT }) end
			left_ = left_ - #l
			y = y + STEP
		else
			left_ = left_ - 12
			y = y + STEP * .45
		end
	end
	if src then N.say(src, 23, 234.5, 6.8, { c = GOLD, max = 300 }) end
	return top - 12
end
-- the head of a card: part and number, and the title on its lines
local function heading(head)
	N.veil(0, 0, W, 40, .46)
	N.tex('headline_plain', 0, 9.5, W, 36)
	if head.over then N.say(head.over, W / 2, 9.4, 6.6, { align = 0, font = 'bold', c = GOLD, max = 300 }) end
	N.metal(head.title, W / 2, 21, .80, 224)
end

-- shows one card; false = the player wants to leave
local function card(c, head, text, go, faces)
	local L, h, total = layout(text)
	local t = 0
	resetKey(); esc(false)
	while true do
		t = t + 1
		N.tick()
		backdrop(c, faces and 112 or (c.scene and 0 or 60))
		local top = 209 - h
		if faces then
			local k = math.min(1.12, math.max(.8, (top - 12) / 112))
			local y = math.max(40, top - 140 * k + 24)         -- never up into the title's band: that greys the faces
			local slide = math.max(0, 1 - t / 16) ^ 2 * 60
			if faces[1] then portrait(faces[1], 10 - slide, y, k, 1) end
			if faces[2] then portrait(faces[2], W - 10 + slide, y, k, -1) end
		end
		local shown = math.floor(t * 1.7)
		words(L, h, shown, c.src)
		heading(head)
		if faces and faces[2] then
			N.center('vs', W / 2, 68, .62)
			N.say('You play ' .. nameOf(faces[1]), W / 2, 97, 8.4, { align = 0, font = 'bold', c = { 170, 226, 248 }, max = 150 })
			N.say('against ' .. nameOf(faces[2]), W / 2, 107.5, 7.6, { align = 0, c = { 250, 206, 172 }, max = 150 })
		end
		if shown >= total then
			local w = N.size('key_enter')
			local x = W - 20 - N.width(go, 7.4)
			N.say(go, x, 234.8, 7.4, { c = { 214, 228, 238 }, a = .7 + .3 * math.sin(t / 8) })
			N.tex('key_enter', x - w - 2, 227)
		end
		refresh()
		if left() then esc(false) snd(motif.option_info.cancel.snd) return false end
		if done() then
			if shown < total then t = math.ceil(total / 1.7) + 1
			else snd(motif.option_info.cursor.done.snd) return true end
		end
	end
end

-- the last picture, for as long as the player likes
local function still(c)
	local t = 0
	resetKey(); esc(false)
	while true do
		t = t + 1
		N.tick()
		backdrop(c, 0)
		if t > 90 then N.metal('THE END', W / 2, 224, .9, 240) end
		refresh()
		if left() or (t > 30 and done()) then esc(false) return end
	end
end

-- the last battle: whose hands are yours
local function lead(c)
	local i, t = 1, 0
	resetKey(); esc(false)
	while true do
		t = t + 1
		N.tick()
		backdrop(c, 110)
		N.headline('WHO DO YOU LEAD?', 'Three on three')
		for k, id in ipairs(c.p1) do
			local w, h = 116, 158
			local x, y = W / 2 + (k - 2) * 126 - w / 2, 42
			local on = k == i
			N.tex(on and 'bg_p1' or 'bg_off', x, y, w, h)
			portrait(id, x + 2, y + 18, .93, 1)
			N.tex(on and 'name_p1' or 'name_off', x, y + h - 17, w, 17)
			N.say(nameOf(id):upper(), x + w / 2, y + h - 5.2, 9.4, { font = 'title', align = 0, c = on and LIGHT or { 168, 180, 192 }, max = w - 10 })
			N.frame(x, y, w, h, on and 'p1' or 'off')
			if on then N.frame(x - 1.4, y - 1.4, w + 2.8, h + 2.8, 'pick', { a = .75 + .25 * math.sin(t / 9) }) end
		end
		N.say('The other two fight beside you. ' .. nameOf(c.p2[1]) .. ', ' .. nameOf(c.p2[2]) .. ' and ' .. nameOf(c.p2[3]) .. ' are waiting.', W / 2, 215, 8, { align = 0, max = W - 30 })
		N.hints({ { 'lr', 'choose' }, { 'ok', 'fight' }, { 'back', 'back' } })
		refresh()
		if left() then esc(false) snd(motif.option_info.cancel.snd) return nil end
		if done() then snd(motif.option_info.cursor.done.snd) return i end
		local d = getInput(-1, { 'L' }) and -1 or (getInput(-1, { 'R' }) and 1 or 0)
		if d ~= 0 then i = (i - 1 + d) % #c.p1 + 1 snd(motif.option_info.cursor.move.snd) end
	end
end

-- the list of chapters: 0 = the beginning. Returns where to start, or nil to leave
local function chapters(at)
	local ROWS, H = 12, 13.6
	local last = nextChapter()
	local i, top = at or last, 0
	if i == 1 and not cleared(1) then i = 0 end
	resetKey(); esc(false)
	while true do
		N.tick()
		local c = i == 0 and S.prologue[1] or CH[i]
		backdrop(c, 168)
		local part = i == 0 and 1 or c.part
		N.headline('THE STORY', 'Part ' .. ROMAN[part] .. '  ·  ' .. S.parts[part])
		if i < top then top = i end
		if i > top + ROWS - 1 then top = i - ROWS + 1 end
		local px, py, pw, ph = 12, 42, 196, ROWS * H + 13
		N.panel(px, py, pw, ph, 'cyan', .56)
		for r = 0, ROWS - 1 do
			local n = top + r
			if n <= #CH then
				local y = py + 6.5 + r * H
				local open = n <= last
				local on = n == i
				if on then N.tex('row', px + 5.5, y + .2, pw - 11, H - .4) end
				local name = n == 0 and 'From the beginning' or (open and CH[n].title or '. . .')
				local col = on and N.WHITE or (open and { 220, 230, 238 } or { 112, 128, 142 })
				if n > 0 then N.say(tostring(n), px + 22, y + H / 2 + 2.6, 7.8, { align = -1, font = 'bold', c = open and (on and N.ICE or { 110, 186, 210 }) or { 90, 104, 118 } }) end
				N.say(name, px + 28, y + H / 2 + 2.7, 8.4, { c = col, max = pw - 66 })
				if n > 0 and cleared(n) then N.say('done', px + pw - 12, y + H / 2 + 2.5, 6.8, { align = -1, c = { 130, 220, 156 } }) end
				if r < ROWS - 1 and not on and n + 1 ~= i then N.tex('rule', px + 9, y + H - 1.5, pw - 18, 3, { a = .5 }) end
			end
		end
		N.veil(px + pw - 4.6, py + 12, 1.1, ph - 24, .6, 40, 70, 90)
		N.box(px + pw - 4.6, py + 12 + (ph - 24) * top / (#CH + 1), 1.1, (ph - 24) * ROWS / (#CH + 1), N.CYAN[1], N.CYAN[2], N.CYAN[3])
		local open = i <= last
		local p = picture(c)
		local x, y, w, h = 220, 44, 194, 109
		if p then anim(p, x, y, w / 672) end
		if not open then N.veil(x, y, w, h, .78) end
		N.frame(x, y, w, h, 'p1')
		local m = x + w / 2
		if i == 0 then
			N.say('THE INCURSION', m, 172, 11.5, { font = 'title', align = 0, c = { 226, 236, 244 } })
			N.say('Two ages of the world run into each other.', m, 184, 8, { align = 0, max = w })
		elseif open then
			N.say(c.title:upper(), m, 172, 11.5, { font = 'title', align = 0, c = { 226, 236, 244 }, max = w })
			N.say(c.final and 'Three against three' or (nameOf(c.p1) .. '  against  ' .. nameOf(c.p2)), m, 184, 8.2, { align = 0, max = w })
			for k, l in ipairs(N.wrap(c.src, w, 7.2)) do N.say(l, m, 196 + (k - 1) * 9, 7.2, { align = 0, c = GOLD }) end
		else
			N.say('Not told yet', m, 176, 9, { align = 0, c = N.SOFT })
		end
		N.hints({ { 'ud', 'choose' }, { 'ok', 'play from here' }, { 'back', 'leave' } })
		refresh()
		if left() then esc(false) snd(motif.option_info.cancel.snd) return nil end
		if done() then
			if open then snd(motif.option_info.cursor.done.snd) return i end
			snd(motif.option_info.cancel.snd)
		end
		local d = getInput(-1, { 'U' }) and -1 or (getInput(-1, { 'D' }) and 1 or (getInput(-1, { 'L' }) and -5 or (getInput(-1, { 'R' }) and 5 or 0)))
		if d ~= 0 then
			local n = math.max(0, math.min(#CH, i + d))
			if n == i and math.abs(d) == 1 then n = d < 0 and math.min(last, #CH) or 0 end
			i = n
			snd(motif.option_info.cursor.move.snd)
		end
	end
end

-- six on the screen: the same stage with the camera further back, if there is one
local function wide(def)
	local w = def:gsub('%.def$', '-final.def')
	return main.f_fileExists(w) and w or def
end

local function fight(c, n)
	local st = stageOf(c)
	if not c.final then
		return launchFight{ p1char = { c.p1 }, p2char = { c.p2 }, p1numchars = 1, p2numchars = 1,
			p1teammode = 'single', p2teammode = 'single', stage = st.def, music = c.music }
	end
	local i = lead(c)
	if not i then return false end
	local team = { c.p1[i] }
	for k, id in ipairs(c.p1) do if k ~= i then team[#team + 1] = id end end
	return launchFight{ p1char = team, p2char = c.p2, p1numchars = 3, p2numchars = 3,
		p1teammode = 'simul', p2teammode = 'simul', p1rounds = 1, p2rounds = 1, time = -1, stage = wide(st.def), music = c.music }
end

local function play(from)
	if from == 0 then
		for _, c in ipairs(S.prologue) do
			if card(c, { title = c.title }, c.text, 'Continue') == false then return 1 end
		end
		from = 1
	end
	for n = from, #CH do
		local c = CH[n]
		calm()
		local head = { title = c.title, over = 'PART ' .. ROMAN[c.part] .. '  ·  ' .. S.parts[c.part]:upper() .. '  ·  ' .. n .. ' / ' .. #CH }
		if card(c, head, c.text, 'Fight', c.final and {} or { c.p1, c.p2 }) == false then return n end
		if not fight(c, n) then return n end         -- left the match, or chose not to continue
		calm()
		if V and V.chapterCleared then V.chapterCleared(n, c.title, c.id) end
		if c.after and card(c, head, c.after, 'Continue', { c.p1 }) == false then return math.min(n + 1, #CH) end
	end
	for _, c in ipairs(S.epilogue) do
		if card(c, { title = c.title }, c.text, 'Continue') == false then break end
		if c.quiet then still(c) end
	end
	if V and V.towerConquered then V.towerConquered() end
	return #CH
end

local function run()
	if not init() then return end
	if V and V.load then V.load() end
	calm()
	local at = nil
	while true do
		local from = chapters(at)
		if not from then return end
		at = play(from)
		calm()
	end
end

local ok, err = pcall(run)
if not ok then print('story: ' .. tostring(err)) end
pcall(playBgm, { source = 'motif.title', interrupt = true })
setMatchNo(-1)   -- back to the title menu
