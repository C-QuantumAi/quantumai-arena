-- QuantumAI Arena — the tutorial: ten short lessons against a partner who does not hit back (except when he is asked to).
-- Opened from the first-start screen and from Controls > Setup and Tutorial (data/arena/seats.lua).
-- Every lesson names the keys of whoever is playing: their keyboard, and their controller if there is one. A lesson is over
-- when it has been done; Tab (or a click of the right stick) goes to the next one, Esc opens the pause menu to leave.

local arena = ...
local tu = {}
local MODE = 'tutorial'
local W = 427

-- {x} {y} {z} punches, {a} {b} {c} kicks, {d} throw, {w} special, {fwd} {back} {up} {down}
local LESSONS = {
	{ title = 'Walk', text = 'Hold {fwd} to walk to him and {back} to walk away.',
		check = function(m) return m.fwd >= 15 and m.back >= 15 end, left = function(m) return (m.fwd < 15 and 'forward' or '') .. ((m.fwd < 15 and m.back < 15) and ', ' or '') .. (m.back < 15 and 'back' or '') end },
	{ title = 'Run', text = 'Tap {fwd} twice, fast. Tap {back} twice to hop away.',
		check = function(m) return m.st[100] or m.st[105] end },
	{ title = 'Jump and duck', text = '{up} jumps, and once more in the air. {down} ducks.',
		check = function(m) return m.air and m.duck end, left = function(m) return (not m.air and 'jump' or '') .. ((not m.air and not m.duck) and ', ' or '') .. (not m.duck and 'duck' or '') end },
	{ title = 'Punches', text = '{x} is light, {y} medium, {z} heavy. Light is fast, heavy hurts.',
		check = function(m) return m.hit.x and m.hit.y and m.hit.z end },
	{ title = 'Kicks', text = '{a} is light, {b} medium, {c} heavy.',
		check = function(m) return m.hit.a and m.hit.b and m.hit.c end },
	{ title = 'A chain', text = 'Stand close. {x} {y} {z}, one after the other: three hits in a row.',
		check = function(m) return m.combo >= 3 end },
	{ title = 'Guard', text = 'He is going to throw something. Hold {back}, away from him, until it has hit your guard.',
		check = function(m) return m.guarded >= 2 end, foe = true },
	{ title = 'Special', text = 'Press {w}. With {fwd} or {back} held it is a different one. Or roll {down} to {fwd} and press a punch.',
		check = function(m) return m.special end },
	{ title = 'Throw', text = 'Somebody who only guards gets thrown. Go right up to him and press {d}.',
		check = function(m) return m.throw end },
	{ title = 'Super', text = 'Your gauge is full. Hold {down} and press {w}. Tap {down} twice and press {w} for the finisher.',
		check = function(m) return m.super end, power = true },
}

local run = nil      -- the lesson that is going on

function tu.start(pad)
	main.f_default()      -- as if a menu item had been chosen
	main.motif.continuescreen = false
	main.motif.vsscreen = false
	main.motif.victoryscreen = false
	main.motif.winscreen = false
	main.selectMenu[1] = false
	main.selectMenu[2] = false
	main.luaPath = 'data/arena/tutorial_match.lua'
	setGameMode(MODE)
	local ok, err = pcall(arena.seats.begin, { 1 }, pad)      -- one person: keyboard and controller both work
	if not ok then print('seats: ' .. tostring(err)) end
	run = nil
	start.f_selectMode()
	run = nil
	pcall(arena.seats.clear)
	main.luaPath = main.defaultLuaPath
	main.f_default()
	pcall(playBgm, { source = 'motif.title', interrupt = true })
end

local function new(n)
	return { n = n, t = 0, done = 0, m = { fwd = 0, back = 0, st = {}, hit = {}, combo = 0, guarded = 0 } }
end

local function cg(name)
	local ok, v = pcall(command, name)      -- of the player the script is looking at (1)
	return ok and v or false
end

-- ── drawing ──
local D
local function init()
	D = D or arena.seats.draw
	return D.init()
end
-- the names of the keys: for the keyboard (no labels) or for a controller
local function keyOf(name, labels, facing)
	local f = name
	if name == 'fwd' then f = facing > 0 and 'right' or 'left' elseif name == 'back' then f = facing > 0 and 'left' or 'right' end
	if labels then
		local b = gameOption('Joystick_P1.' .. f)
		return (tostring(labels[b] or b):gsub('^D%-pad ', ''))
	end
	return arena.seats.keyName(gameOption('Keys_P1.' .. f))
end
local ROLE = { fwd = 1, back = 1, up = 1, down = 1, x = 2, y = 2, z = 2, a = 3, b = 3, c = 3, d = 4, w = 5 }
local N = arena.neon
local function width(text, sc) return N.width(text, sc * 29) end
local function line(text, y, sc, labels, facing)
	local parts, total = {}, 0
	local pos = 1
	while pos <= #text do
		local a, b, key = text:find('{(%w+)}', pos)
		local s = text:sub(pos, (a or #text + 1) - 1)
		if s ~= '' then parts[#parts + 1] = { s = s, w = width(s, sc) } end
		if not a then break end
		local k = keyOf(key, labels, facing)
		parts[#parts + 1] = { k = k, role = ROLE[key] or 6, w = width(k, sc) + 8 }
		pos = b + 1
	end
	for _, p in ipairs(parts) do total = total + p.w end
	local x = W / 2 - total / 2
	for _, p in ipairs(parts) do
		if p.k then
			local c = D.COL[p.role]
			D.veil(x + 1, y - 8, p.w - 2, 10.4, 236, c[1], c[2], c[3])
			D.say(D.G.c, p.k, x + p.w / 2, y, sc, 14, 16, 28)
		else
			D.say(D.G.l, p.s, x, y, sc, 240, 244, 255)
		end
		x = x + p.w
	end
end

local function draw(facing)
	local L = LESSONS[run.n]
	local pad = arena.connected and arena.connected[1]
	local top = pad and 192 or 204      -- at the foot of the screen, clear of the faces
	N.tick()
	N.panel(18, top - 2, W - 36, pad and 47 or 36, 'cyan', .66)
	if not L then
		D.say(D.G.tc, 'That is all you need', W / 2, top + 14, .46, 226, 238, 246)
		D.say(D.G.c, 'Every fighter\'s moves are in the pause menu. Enter or any attack: back to the menu.', W / 2, top + 27, .33)
		return
	end
	D.say(D.G.tc, L.title, W / 2, top + 13, .44, 226, 238, 246)
	D.say(D.G.l, run.n .. ' / ' .. #LESSONS, 27, top + 11, .27, 96, 214, 240)
	D.say(D.G.r, 'Tab' .. (pad and (' or ' .. (pad.labels.RS or 'RS')) or '') .. ': next', W - 27, top + 11, .25, 170, 190, 220)
	if run.done > 0 then
		D.say(D.G.tc, 'Good.', W / 2, top + 28, .42, 130, 230, 150)
		return
	end
	line(L.text, top + 26, .33, nil, facing)
	if pad then line(L.text, top + 40, .33, pad.labels, facing) end
	local todo = L.left and run.t > 90 and L.left(run.m)
	if todo and todo ~= '' then D.say(D.G.c, 'still to do: ' .. todo, W / 2, top - 5, .28, 255, 206, 110) end
end

-- ── one frame ──
local lastKey, lastBtn = '', ''
hook.add('loop', 'arena.tutorial', function()
	if gameMode() ~= MODE then run = nil return end
	local ok, err = pcall(function()
		if not init() then return end
		run = run or new(1)
		if roundState() ~= 2 then return end
		-- what the two of them are doing
		player(2)
		local foe = { combo = comboCount(), ctrl = ctrl(), st = stateNo(), y = posY() }
		setLife(lifeMax())
		player(1)
		setLife(lifeMax())
		local m, st, L = run.m, stateNo(), LESSONS[run.n]
		local facing = facing and facing() or 1
		run.t = run.t + 1
		local fwd, bk = cg('holdfwd'), cg('holdback')
		if fwd and st == 20 then m.fwd = m.fwd + 1 end
		if bk and st == 20 then m.back = m.back + 1 end
		m.st[st] = true
		local ty = stateType()
		if ty == 'A' and st < 100 then m.air = true end
		if ty == 'C' and st < 30 then m.duck = true end
		if moveType() == 'A' then
			for _, k in ipairs({ 'x', 'y', 'z', 'a', 'b', 'c' }) do if cg(k) then m.hit[k] = true end end
			-- the normals by number too, in case the press was buffered: 200 210 220 punches, 230 240 250 kicks (400s ducking, 600s in the air)
			local n = st % 100
			if st >= 200 and st < 260 or st >= 400 and st < 460 or st >= 600 and st < 660 then
				local b = ({ [0] = 'x', [10] = 'y', [20] = 'z', [30] = 'a', [40] = 'b', [50] = 'c' })[n - n % 10]
				if b then m.hit[b] = true end
			end
		end
		m.combo = math.max(m.combo, tonumber(foe.combo) or 0, tonumber(comboCount()) or 0)
		if st >= 150 and st <= 155 and time() == 0 then m.guarded = m.guarded + 1 end
		if st >= 1000 and st < 1400 then m.special = true end
		if st >= 800 and st < 830 then m.throw = true end
		if st >= 3000 and st < 3200 then m.super = true end
		if L and L.power and run.t % 20 == 1 then setPower(powerMax()) end
		if L and L.foe and run.done == 0 and run.t % 110 == 60 and foe.ctrl then
			player(2)
			pcall(selfState, 1300)      -- his ring of fire, from where he stands
			player(1)
		end
		-- next lesson
		local key = getKey() or ''
		local btn = ''
		local jok, jb = pcall(getJoystickKey)
		if jok then btn = jb or '' end
		local skip = (key == 'TAB' and lastKey ~= 'TAB') or (btn == 'RS' and lastBtn ~= 'RS')
		lastKey, lastBtn = key, btn
		if L then
			if run.done == 0 and run.t > 20 and L.check(m) then
				run.done = 1
				sndPlay(motif.Snd, motif.option_info.cursor.done.snd[1], motif.option_info.cursor.done.snd[2])
			end
			if run.done > 0 then run.done = run.done + 1 end
			if skip or run.done > 55 then run = new(run.n + 1) end
		elseif run.t > 40 and (key == 'RETURN' or cg('x') or cg('y') or cg('z') or cg('a') or cg('b') or cg('c')) then
			endMatch()
		end
		if not main.pauseMenuActive then draw(facing) end
	end)
	if not ok and not tu.told then tu.told = true print('tutorial: ' .. tostring(err)) end
	pcall(player, 1)
end)

return tu
