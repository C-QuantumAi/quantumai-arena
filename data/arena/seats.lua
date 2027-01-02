-- QuantumAI Arena — who plays with what, and the first-start screen.
--
--   * Keyboard    : its letters are found by place, not by name, so W A S D is where your hand expects it on a French
--                   or a German keyboard too (engine patch 0011). A number pad is noticed the first time one of its keys
--                   is pressed.
--   * Two players : Versus, Co-op and the Brawl Room give every player a device: controllers first, then the keyboard.
--                     one controller   -> player 1 has it, player 2 has the whole keyboard
--                     no controller    -> both share the keyboard: W A S D and the number pad, or, on a laptop without
--                                         one, the left half and the right half
--                   Tab on the fighter select swaps the two. This is for that match only: your own key settings are
--                   put back afterwards and are never overwritten.
--   * First start : a picture of the keyboard and controller that were found, with what every key does, then a
--                   tutorial that can be skipped. Controls > Setup and Tutorial opens it again.
--
-- Remembered in save/arena-seats.lua. Everything runs inside pcall where it matters: if something here fails, the
-- engine's own key settings are simply left as they are.

local arena = ...
local seats = { active = nil }
local N = arena.neon      -- the interface kit: data/arena/neon.lua

local FILE = 'save/arena-seats.lua'
local NOKEY = 'Not used'
local FIELDS = { 'up', 'down', 'left', 'right', 'a', 'b', 'c', 'x', 'y', 'z', 'start', 'd', 'w', 'menu' }

-- ── what we remember ──
local function exists(p) return main.f_fileExists(p) end
local fresh = not exists(FILE) and not exists('save/arena_vault.lua') and not exists('save/arena-controllers.lua')
-- numpad: true = there is one, false = there is none, nil = nobody has said yet
local S = { seen = not fresh, swap = false, left = nil, right = nil }
if not fresh then S.numpad = true end       -- people who already play keep the layout they know
do
	local f = loadfile and loadfile(FILE)
	local ok, t = pcall(f or function() end)
	if ok and type(t) == 'table' then for k, v in pairs(t) do S[k] = v end end
end
local function save()
	local out = { 'return {', '\tseen = ' .. tostring(S.seen and true or false) .. ',', '\tswap = ' .. tostring(S.swap and true or false) .. ',' }
	if S.numpad ~= nil then out[#out + 1] = '\tnumpad = ' .. tostring(S.numpad) .. ',' end
	for _, side in ipairs({ 'left', 'right' }) do
		if type(S[side]) == 'table' then
			local t = {}
			for _, f in ipairs(FIELDS) do t[#t + 1] = string.format('%s = %q', f, tostring(S[side][f] or NOKEY)) end
			out[#out + 1] = '\t' .. side .. ' = { ' .. table.concat(t, ', ') .. ' },'
		end
	end
	out[#out + 1] = '}'
	pcall(main.f_fileWrite, FILE, table.concat(out, '\n') .. '\n')
end

-- ── the keyboard ──
local place = {}         -- letter on a US keyboard -> what this keyboard calls the key in that spot
if type(getKeyboardKeys) == 'function' then
	local ok, t = pcall(getKeyboardKeys)
	if ok and type(t) == 'table' then place = t end
end
local function at(k) return type(k) == 'string' and #k == 1 and place[k] or k end
local function byPlace(set)
	local t = {}
	for k, v in pairs(set) do t[k] = at(v) end
	return t
end
function seats.layout()
	local q, w, y = at('q'), at('w'), at('y')
	if q == 'a' and w == 'z' then return 'AZERTY' end
	if q == 'q' and w == 'w' then return y == 'z' and 'QWERTZ' or 'QWERTY' end
	return 'your own layout'
end

local NAMES = { RETURN = 'Enter', SPACE = 'Space', TAB = 'Tab', ESCAPE = 'Esc', BACKSPACE = 'Backspace', UP = 'Up', DOWN = 'Down', LEFT = 'Left', RIGHT = 'Right',
	KP_ENTER = 'Num Enter', KP_PLUS = 'Num +', KP_MINUS = 'Num -', KP_MULTIPLY = 'Num *', KP_DIVIDE = 'Num /', KP_PERIOD = 'Num .', COMMA = ',', PERIOD = '.',
	SLASH = '/', SEMICOLON = ';', QUOTE = "'", LSHIFT = 'Shift', RSHIFT = 'Right Shift', LCTRL = 'Ctrl', RCTRL = 'Right Ctrl', LALT = 'Alt' }
function seats.keyName(k)
	if k == nil or k == '' or k == NOKEY then return '-' end
	if NAMES[k] then return NAMES[k] end
	local n = tostring(k):match('^KP_(%d)$')
	if n then return 'Num ' .. n end
	return #k == 1 and k:upper() or k
end

-- the two halves of one keyboard, for two people without a number pad
local LEFT = byPlace({ up = 'w', down = 's', left = 'a', right = 'd', x = 'r', y = 't', z = 'y', a = 'f', b = 'g', c = 'h', d = 'v', w = 'b', start = '1', menu = NOKEY })      -- pause on 1: Space would be hit by accident in a fight
local RIGHT = byPlace({ up = 'UP', down = 'DOWN', left = 'LEFT', right = 'RIGHT', x = 'u', y = 'i', z = 'o', a = 'j', b = 'k', c = 'l', d = 'n', w = 'm', start = 'RETURN', menu = NOKEY })

local function read(sec)
	local t = {}
	for _, f in ipairs(FIELDS) do t[f] = gameOption(sec .. '.' .. f) end
	return t
end
local function write(sec, set)
	for _, f in ipairs(FIELDS) do modifyGameOption(sec .. '.' .. f, set[f] or NOKEY) end
end
local function same(a, b)
	for _, f in ipairs(FIELDS) do if a[f] ~= b[f] then return false end end
	return true
end

-- the Arena's own layout by place; someone who never changed a key gets it at once
do
	local us = arena.keys[1]
	local here = byPlace(us)
	if not same(us, here) then
		arena.keys[1] = here
		if same(read('Keys_P1'), us) then
			write('Keys_P1', here)
			options.f_setKeyConfig('Keys')
			pcall(options.f_saveCfg, false)
		end
	end
end

-- ── who has what ──
local function present(s)
	if type(getJoystickInfo) == 'function' then return getJoystickInfo(s) ~= nil end
	return getJoystickPresent(s) and true or false
end
local function pads()
	local t = {}
	for s = 0, 3 do if present(s) then t[#t + 1] = s end end
	return t
end
local function count() return gameOption('Config.Players') end

local function plan(pns, first)
	local p = pads()
	if first then      -- the controller somebody is holding goes first
		for i, s in ipairs(p) do if s == first then table.remove(p, i) table.insert(p, 1, s) break end end
	end
	local kb = math.max(0, math.min(2, #pns - #p))
	local dev = {}
	if S.swap then
		for i = 1, kb do dev[#dev + 1] = { kb = i } end
		for _, s in ipairs(p) do dev[#dev + 1] = { pad = s } end
		if kb ~= 1 and #dev >= 2 then dev[1], dev[2] = dev[2], dev[1] end      -- two of a kind: the other way round
	else
		for _, s in ipairs(p) do dev[#dev + 1] = { pad = s } end
		for i = 1, kb do dev[#dev + 1] = { kb = i } end
	end
	return dev, kb
end

local function apply()
	options.f_setKeyConfig('Keys')
	options.f_setKeyConfig('Joystick')
end

-- keys changed in the pause menu while seats are given out belong to whoever they were borrowed from
local function harvest()
	local A = seats.active
	if not A then return end
	for n = 1, count() do
		local now = read('Keys_P' .. n)
		if A.put[n] and not same(now, A.put[n]) then
			local src = A.from[n]
			if src == 'left' or src == 'right' then S[src] = now save()
			elseif src then A.keys[src] = now end
			A.put[n] = now
		end
		local j = read('Joystick_P' .. n)
		if A.jput[n] and not same(j, A.jput[n]) then
			A.joy[A.jfrom[n]] = j
			A.jput[n] = j
		end
	end
end
local function giveBack()
	local A = seats.active
	for n = 1, count() do
		write('Keys_P' .. n, A.keys[n])
		write('Joystick_P' .. n, A.joy[n])
		modifyGameOption('Joystick_P' .. n .. '.Joystick', A.slot[n])
		modifyGameOption('Joystick_P' .. n .. '.RumbleOn', A.rumble[n])
	end
end
local function handOut()
	local A = seats.active
	for n = 1, count() do
		write('Keys_P' .. n, A.put[n])
		write('Joystick_P' .. n, A.jput[n])
		modifyGameOption('Joystick_P' .. n .. '.Joystick', A.nslot[n])
		modifyGameOption('Joystick_P' .. n .. '.RumbleOn', A.nrumble[n])
	end
end

-- give everybody in pns (engine player numbers) a device; pad = the controller slot to hand out first
function seats.begin(pns, pad, names)
	seats.clear()
	local A = { pns = pns, names = names, keys = {}, joy = {}, slot = {}, rumble = {}, put = {}, from = {}, jput = {}, jfrom = {}, nslot = {}, nrumble = {}, seat = {} }
	for n = 1, count() do
		A.keys[n], A.joy[n] = read('Keys_P' .. n), read('Joystick_P' .. n)
		A.slot[n], A.rumble[n] = gameOption('Joystick_P' .. n .. '.Joystick'), gameOption('Joystick_P' .. n .. '.RumbleOn')
	end
	local dev, kb = plan(pns, pad)
	-- the keyboard
	local function keysTo(n, src)
		A.from[n] = src
		A.put[n] = (src == 'left' and (S.left or LEFT)) or (src == 'right' and (S.right or RIGHT)) or A.keys[src]
	end
	local second = A.keys[2]
	local usesPad = false
	for _, f in ipairs(FIELDS) do if tostring(second[f]):match('^KP_') then usesPad = true end end
	A.share = kb == 2 and usesPad and S.numpad ~= true
	if #pns == 1 then
		keysTo(pns[1], 1)                 -- one person: everything that is plugged in works
		A.seat[pns[1]] = { kb = 1, pad = dev[1] and dev[1].pad }
	else
		for i, n in ipairs(pns) do
			local d = dev[i] or {}
			A.seat[n] = d
			if d.kb then keysTo(n, A.share and (d.kb == 1 and 'left' or 'right') or d.kb) end
		end
		if kb == 0 then
			for n = 1, math.min(2, count()) do keysTo(n, n) end
		elseif kb == 1 then
			for _, n in ipairs(pns) do if not A.put[n] then keysTo(n, 2) break end end
		end
	end
	local none = {}
	for _, f in ipairs(FIELDS) do none[f] = NOKEY end
	for n = 1, count() do A.put[n] = A.put[n] or none end
	-- the controllers: each keeps the buttons of the player it was set up for
	local owner, taken = {}, {}
	for n = 1, count() do owner[A.slot[n]] = owner[A.slot[n]] or n end
	for n = 1, count() do
		local s = A.seat[n] and A.seat[n].pad
		if s then
			local o = owner[s] or n
			A.nslot[n], A.jput[n], A.jfrom[n], A.nrumble[n] = s, A.joy[o], o, A.rumble[o]
			taken[s] = true
		end
	end
	local free = {}
	for s = 0, 3 do if not taken[s] then free[#free + 1] = s end end
	table.sort(free, function(a, b) return (present(a) and 1 or 0) < (present(b) and 1 or 0) or (present(a) == present(b) and a < b) end)
	for n = 1, count() do
		if not A.nslot[n] then A.nslot[n], A.jput[n], A.jfrom[n], A.nrumble[n] = table.remove(free, 1) or n - 1, A.joy[n], n, A.rumble[n] end
	end
	seats.active = A
	handOut()
	apply()
	if arena.padsMoved then pcall(arena.padsMoved) end
end

function seats.clear()
	if not seats.active then return end
	harvest()
	giveBack()
	seats.active = nil
	apply()
	if arena.padsMoved then pcall(arena.padsMoved) end
end

-- saving the settings saves the player's own, never the ones that were handed out for a match
do
	local orig = options.f_saveCfg
	options.f_saveCfg = function(reload)
		if not seats.active then return orig(reload) end
		harvest()
		giveBack()
		local r = { pcall(orig, reload) }
		handOut()
		if not r[1] then error(r[2], 0) end
		return r[2]
	end
end

local function picking()
	return arena.screenTag == 'select' and not (start.p and ((start.p[1] and start.p[1].selEnd) or (start.p[2] and start.p[2].selEnd)))
end
-- a controller was plugged in or ran out of battery while seats are given out
function seats.refresh()
	local A = seats.active
	if not A then return end
	if picking() then
		seats.begin(A.pns)
		if arena.notify then arena.notify(seats.text()) end
		return
	end
	for _, n in ipairs(A.pns) do      -- in a match: only somebody whose controller went away gets the new one
		local d = A.seat[n]
		if d and d.pad and not present(d.pad) then
			for _, s in ipairs(pads()) do
				local used = false
				for _, m in ipairs(A.pns) do if A.seat[m] and A.seat[m].pad == s then used = true end end
				if not used then
					for m = 1, count() do if A.nslot[m] == s then A.nslot[m] = d.pad end end
					d.pad, A.nslot[n] = s, s
					handOut()
					apply()
					break
				end
			end
		end
	end
end

function seats.swap()
	local A = seats.active
	if not A or #A.pns ~= 2 then return end
	S.swap = not S.swap
	save()
	seats.begin(A.pns)
end

-- "P1: DualSense · P2: keyboard (W A S D)"
function seats.device(n)
	local A = seats.active
	local d = A and A.seat[n]
	if not d then return nil end
	if d.pad and not d.kb then
		local c = arena.connected and arena.connected[n]
		return c and c.model or 'Controller'
	end
	local k = A.put[n]
	local move = (k.up == 'UP') and 'arrows' or table.concat({ seats.keyName(k.up), seats.keyName(k.left), seats.keyName(k.down), seats.keyName(k.right) }, ' ')
	return 'keyboard: ' .. move .. ', pick with ' .. seats.keyName(k.start == 'RETURN' and k.start or k.a)
end
function seats.text()
	local A = seats.active
	if not A then return nil end
	local t = {}
	for i, n in ipairs(A.pns) do t[#t + 1] = 'P' .. (A.names and A.names[i] or i) .. ' ' .. (seats.device(n) or 'needs a controller') end
	return table.concat(t, '   ·   ')
end
-- who would get what, without giving anything out: slots = the numbers to show, in order (the Brawl Room's fighter screen)
function seats.preview(slots)
	local dev, kb = plan(slots)
	local own = { seats.active and seats.active.keys[1] or read('Keys_P1'), seats.active and seats.active.keys[2] or read('Keys_P2') }
	local usesPad = false
	for _, f in ipairs(FIELDS) do if tostring(own[2][f]):match('^KP_') then usesPad = true end end
	local share = kb == 2 and usesPad and S.numpad ~= true
	local t = {}
	for i, n in ipairs(slots) do
		local d, what = dev[i], 'needs a controller'
		if d and d.pad then
			local ok, info = pcall(getJoystickInfo, d.pad)
			what = ok and info and arena.describe(info).model or 'Controller'
		elseif d and d.kb then
			local k = share and (d.kb == 1 and (S.left or LEFT) or (S.right or RIGHT)) or own[d.kb]
			what = k.up == 'UP' and 'arrow keys' or 'keyboard ' .. table.concat({ seats.keyName(k.up), seats.keyName(k.left), seats.keyName(k.down), seats.keyName(k.right) }, ' ')
		end
		t[#t + 1] = 'P' .. n .. ' ' .. what
	end
	return table.concat(t, '   ·   ')
end
-- the line at the foot of the fighter select
function seats.hint()
	local A = seats.active
	if not A or #A.pns ~= 2 then return nil end
	local out, ready = {}, false
	for i, n in ipairs(A.pns) do
		if start.p and start.p[i] and start.p[i].selEnd then ready = true out[i] = 'P' .. i .. ' ready'
		else out[i] = 'P' .. i .. ' ' .. (seats.device(n) or '-') end
	end
	return table.concat(out, '   ·   ') .. (ready and '' or '   ·   Tab: swap')
end

-- two people are about to play: give out the seats
hook.add('main.t_itemname', 'arena.seats', function(t, item)
	local it = t and t[item]
	local mode = gameMode() or ''
	if not it or mode:match('^netplay') or (netPlay and netPlay()) then return end
	if main.coop or it.itemname == 'versus' or it.itemname == 'teamversus' then
		local ok, err = pcall(seats.begin, { 1, 2 })
		if not ok then print('seats: ' .. tostring(err)) seats.active = nil end
	end
end)

-- every frame, in menus and in matches (called from arena.lua)
local lastKey, toldNumpad = '', false
function seats.tick()
	local ok, k = pcall(getKey)
	k = ok and k or ''
	if k ~= '' and k ~= lastKey then
		if k:match('^KP_') and S.numpad ~= true then
			S.numpad = true
			save()
			if not toldNumpad and arena.notify and seats.active then arena.notify('Number pad found') end
			toldNumpad = true
			if seats.active and seats.active.share and picking() then seats.begin(seats.active.pns) end
		elseif k == 'TAB' and picking() and seats.active and #seats.active.pns == 2 then
			seats.swap()
			sndPlay(motif.Snd, motif.option_info.cursor.move.snd[1], motif.option_info.cursor.move.snd[2])
		end
	end
	lastKey = k
end

-- back on the title screen everybody gets their own settings back; on the first start the setup screen opens
function seats.title()
	if seats.active and (gameMode() or '') == '' then seats.clear() end
	if not S.seen and main.menu and main.menu.f == nil and not fadeActive() and (gameMode() or '') == '' then
		S.seen = true
		save()
		main.menu.f = function() seats.guide(true) end
	end
end

-- ── the setup screen ──
local W = 427
local G = {}
local function init()
	if G.ready ~= nil then return G.ready end
	G.ready = false
	local ok, sff = pcall(sffNew, 'data/arena/setup.sff')
	local f = loadfile and loadfile('data/arena/setup_keys.lua')
	local ok2, map = pcall(f or function() end)
	if not (N and ok and sff and ok2 and type(map) == 'table') then return false end
	G.tc, G.c, G.l, G.r = { font = 'title', align = 0 }, { font = 'text', align = 0 }, { font = 'text', align = 1 }, { font = 'text', align = -1 }
	G.map, G.pic = map, { full = animNew(sff, '1,0, 0,0, -1'), laptop = animNew(sff, '1,1, 0,0, -1'), pad = animNew(sff, '2,0, 0,0, -1') }
	G.sign = {}
	for i = 0, 3 do G.sign[i] = animNew(sff, '3,' .. i .. ', 0,0, -1') end
	G.ready = true
	return true
end
local function say(f, text, x, y, sc, r, g, b)
	N.say(text, x, y, sc * (f.font == 'title' and 27 or 29), { font = f.font, align = f.align, c = { r or 236, g or 240, b or 250 }, plain = (r or 236) < 100 })
end
local function veil(x, y, w, h, a, r, g, b) N.veil(x, y, w, h, a / 256, r or 6, g or 8, b or 16) end
local function picture(a, x, y, k)
	animSetScale(a, k / G.map.scale, k / G.map.scale)
	animSetPos(a, x - (W - 320) / 2, y)
	animUpdate(a)
	animDraw(a)
end

-- what a key does -> its colour
local ROLE = { up = 1, down = 1, left = 1, right = 1, x = 2, y = 2, z = 2, a = 3, b = 3, c = 3, d = 4, w = 5, start = 6 }
local COL = { { 70, 150, 255 }, { 255, 190, 60 }, { 255, 96, 70 }, { 84, 214, 150 }, { 190, 110, 255 }, { 150, 166, 200 } }
local LEGEND = { 'Move', 'Punches', 'Kicks', 'Throw', 'Special', 'Pick / start' }
local SHORT = { x = 'LP', y = 'MP', z = 'HP', a = 'LK', b = 'MK', c = 'HK' }

local function drawKeyboard(x, y, k, sets, held)
	local kind = S.numpad == true and 'full' or 'laptop'
	local m = G.map[kind]
	picture(G.pic[kind], x, y, k)
	local function cell(key, r, g, b, a)
		local q = m.keys[key]
		if q then veil(x + (q[1] + .9) * k, y + (q[2] + .9) * k, (q[3] - 1.8) * k, (q[4] - 2.6) * k, a, r, g, b) end
		return q
	end
	-- the pictures name keys by their place on a US keyboard
	local usOf = {}
	for us = ('a'):byte(), ('z'):byte() do usOf[at(string.char(us))] = string.char(us) end
	for _, set in ipairs(sets) do
		for f, role in pairs(ROLE) do
			local key = set[f]
			if key and key ~= NOKEY then local c = COL[role] cell(usOf[key] or key, c[1], c[2], c[3], 170) end
		end
	end
	local used = {}      -- letters that hit: room for LP, MP ... under them
	for _, set in ipairs(sets) do for f in pairs(SHORT) do used[usOf[set[f]] or ''] = true end end
	for i = ('a'):byte(), ('z'):byte() do
		local us = string.char(i)
		local q = m.keys[us]
		if q then say(G.c, seats.keyName(at(us)), x + (q[1] + q[3] / 2) * k, y + (q[2] + q[4] * (used[us] and .54 or .69)) * k, .235 * k, 250, 252, 255) end
	end
	for _, set in ipairs(sets) do
		for f, s in pairs(SHORT) do
			local q = m.keys[usOf[set[f]] or set[f]]
			if q then say(G.c, s, x + (q[1] + q[3] / 2) * k, y + (q[2] + q[4] * .86) * k, .135 * k, 16, 18, 28) end
		end
	end
	if held and held ~= '' then cell(usOf[held] or held, 255, 255, 255, 190) end
	return m.w * k, m.h * k
end

local PADROLE = { DP = 1, LS = 1, X = 2, Y = 2, RB = 2, A = 3, B = 3, RT = 3, LB = 4, LT = 5, START = 6 }
local function drawPad(x, y, k, d, held)
	local m = G.map.pad
	picture(G.pic.pad, x, y, k)
	local labels = d.labels
	for name, q in pairs(m.keys) do
		local c = PADROLE[name] and COL[PADROLE[name]] or { 110, 120, 146 }
		local px, py = x + q[1] * k, y + q[2] * k
		local on = held == name or (name == 'DP' and tostring(held):match('^DP_')) or (name == 'LS' and tostring(held):match('^LS_'))
		if on then c = { 255, 255, 255 } end
		local face = name == 'X' or name == 'Y' or name == 'A' or name == 'B'
		if face then
			if d.family == 'playstation' then
				local i = ({ X = 0, Y = 1, A = 2, B = 3 })[name]
				picture(G.sign[i], px, py - .3 * k, k * .82)
			else
				say(G.c, labels[name] or name, px, py + 2.4 * k, .38 * k, 250, 252, 255)
			end
			veil(px - 4.6 * k, py + 6.6 * k, 9.2 * k, 1.5 * k, 235, c[1], c[2], c[3])
		elseif name == 'DP' or name == 'LS' then
			veil(px - 2.2 * k, py - 2.2 * k, 4.4 * k, 4.4 * k, 215, c[1], c[2], c[3])
		elseif name == 'RS' or name == 'BACK' or name == 'START' then
			if on or name == 'START' then veil(px - 3.4 * k, py - 1.3 * k, 6.8 * k, 2.6 * k, 200, c[1], c[2], c[3]) end
		else
			veil(px - 9 * k, py - 2.6 * k, 18 * k, 5.2 * k, 190, c[1], c[2], c[3])
			say(G.c, labels[name] or name, px, py + 1.9 * k, .29 * k, 14, 16, 28)
		end
	end
	return m.w * k, m.h * k
end

local function padHeld(slot)
	local ok, name = pcall(getJoystickKey, slot)
	return ok and name or ''
end
local function back()
	local b = motif[main.background] and motif[main.background].BGDef
	clearColor(6, 8, 16)
	if b then pcall(bgDraw, b, 0) end
	veil(0, 0, W, 240, 214)
end

-- the first-start screen. first = the game has just been installed
function seats.guide(first)
	if not init() then return end
	seats.clear()
	local i, t = 1, 0
	local OPT = { 'START THE TUTORIAL', first and 'SKIP, TAKE ME TO THE GAME' or 'BACK' }
	local wasKey, wasPad, flash, flashKey = 'x', 'x', 0, ''
	resetKey(); esc(false)
	while true do
		t = t + 1
		-- devices, as they come and go
		if t % 20 == 1 and arena.pollControllers then pcall(arena.pollControllers) end
		local plugged = pads()
		local slot = plugged[1]
		local d = nil
		for n = 1, count() do if slot and gameOption('Joystick_P' .. n .. '.Joystick') == slot then d = arena.connected[n] end end
		if slot and not d then d = { family = 'generic', model = 'Controller', labels = arena.buttonLabels(nil) } end
		-- one press at a time, read straight from the devices: trying a key must not pick anything
		local key = getKey() or ''
		local newKey = key ~= wasKey and key or ''
		wasKey = key
		local btn, newBtn = '', ''
		for _, s in ipairs(plugged) do local b = padHeld(s) if b ~= '' then btn, slot = b, s break end end
		if btn ~= wasPad then newBtn = btn end
		wasPad = btn
		if newKey:match('^KP_') and S.numpad ~= true then S.numpad = true save() end
		if newKey ~= '' then flashKey, flash = newKey, 14 end
		flash = math.max(0, flash - 1)
		local go, leave, move = false, false, 0
		if newKey == 'RETURN' or newKey == 'KP_ENTER' or newBtn == 'A' or newBtn == 'START' then go = true end
		if newKey == 'ESCAPE' or newBtn == 'B' or esc() then leave = true end
		if newKey == 'LEFT' or newKey == 'RIGHT' or newKey == 'UP' or newKey == 'DOWN' or newKey == 'TAB' or newBtn:match('^DP_') or newBtn:match('^LS_') then move = 1 end
		if t < 12 then go, leave = false, false end

		back()
		N.tick()
		N.headline(first and 'WELCOME TO THE ARENA' or 'YOUR CONTROLS')
		local found = { 'keyboard (' .. seats.layout() .. (S.numpad == true and ', with a number pad)' or ')') }
		for n = 1, count() do
			local c = arena.connected and arena.connected[n]
			if c then found[#found + 1] = c.model .. (c.connection == 'bluetooth' and ' (Bluetooth)' or (c.connection == 'usb' and ' (USB)' or '')) end
		end
		if #found == 1 and slot then found[2] = d.model end
		say(G.c, 'Found: ' .. table.concat(found, '   ·   '), W / 2, 35, .29, 130, 226, 166)

		local held = (key ~= '' and key) or (flash > 0 and flashKey) or ''
		local kind = S.numpad == true and 'full' or 'laptop'
		local own = read('Keys_P1')
		if d then
			local k = kind == 'full' and .96 or 1.24
			local kw, kh = G.map[kind].w * k, G.map[kind].h * k
			local pk = math.min(1, (W - 30 - kw - 8) / 150)
			drawKeyboard(10, 47 + (96 - kh) / 2, k, { own }, held)
			drawPad(W - 10 - 150 * pk, 44 + (100 - 104 * pk) / 2, pk, d, btn)
		else
			local k = kind == 'full' and 1.24 or 1.30
			drawKeyboard(W / 2 - G.map[kind].w * k / 2, 45, k, { own }, held)
			say(G.c, 'Plug in a controller, or pair one over Bluetooth, and it shows up here.', W / 2, 156.5, .25, 170, 180, 205)
		end
		-- what the colours mean
		local x = W / 2 - 176
		for n, name in ipairs(LEGEND) do
			local c = COL[n]
			veil(x, 161.5, 7, 7, 240, c[1], c[2], c[3])
			say(G.l, name, x + 10, 167.6, .28)
			x = x + 60
		end
		-- who gets what
		local two
		if #plugged >= 2 then two = 'a controller each'
		elseif #plugged == 1 then two = 'player 1 takes the ' .. (d and d.model or 'controller') .. ', player 2 the keyboard'
		elseif S.numpad == true then two = 'player 1 on ' .. seats.keyName(own.up) .. ' ' .. seats.keyName(own.left) .. ' ' .. seats.keyName(own.down) .. ' ' .. seats.keyName(own.right) .. ', player 2 on the arrows and the number pad'
		else two = 'the left half of the keyboard, and the right half with the arrows' end
		say(G.r, 'One player', 104, 180, .29, 255, 226, 170)
		say(G.l, #plugged > 0 and 'controller or keyboard, both work' or 'the keys above', 111, 180, .29, 214, 220, 236)
		say(G.r, 'Two players', 104, 189.5, .29, 255, 226, 170)
		say(G.l, two .. '. Tab swaps the two.', 111, 189.5, .29, 214, 220, 236)
		if S.numpad ~= true then
			say(G.c, 'Do you have a number pad? Press any key on it.', W / 2, 199.5, .28, 255, 206, 110)
		else
			say(G.c, 'Try the keys: they light up. Change any of them in Controls.', W / 2, 199.5, .28, 170, 180, 205)
		end
		for n, name in ipairs(OPT) do
			local bx = W / 2 + (n == 1 and -156 or 8)
			N.tex(n == i and 'button_on' or 'button', bx, 203, 148, 19)
			N.say(name, bx + 74, 215.5, 8.4, { font = 'bold', align = 0, c = n == i and N.WHITE or { 190, 208, 220 } })
		end
		N.hints({ { 'lr', 'choose' }, { 'ok', 'confirm' }, 'you can open this again in Controls' })
		refresh()

		if move ~= 0 then
			i = 3 - i
			sndPlay(motif.Snd, motif.option_info.cursor.move.snd[1], motif.option_info.cursor.move.snd[2])
		end
		if leave then
			esc(false)
			sndPlay(motif.Snd, motif.option_info.cancel.snd[1], motif.option_info.cancel.snd[2])
			break
		end
		if go then
			sndPlay(motif.Snd, motif.option_info.cursor.done.snd[1], motif.option_info.cursor.done.snd[2])
			if i == 1 and arena.tutorial and arena.tutorial.start then
				if first and S.numpad == nil then S.numpad = false save() end
				resetKey()
				arena.tutorial.start(newBtn ~= '' and slot or nil)
			end
			break
		end
	end
	if first and S.numpad == nil then S.numpad = false save() end      -- asked, and nobody pressed one
	resetKey(); esc(false)
end

seats.draw = { init = init, say = say, veil = veil, G = G, COL = COL }

-- Controls > Setup and Tutorial
options.t_itemname['setupguide'] = function(t, item)
	if getInput(-1, motif.option_info.menu.done.key) then
		sndPlay(motif.Snd, motif.option_info.cursor.done.snd[1], motif.option_info.cursor.done.snd[2])
		seats.guide(false)
	end
	return true
end

return seats
