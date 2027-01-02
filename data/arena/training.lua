-- QuantumAI Arena — Training mode overlay (Lua only, no engine patch).
--
--   * Input display  : Player 1's last inputs in numpad notation (5 = neutral, 6 = forward, 4 = back,
--                      8 = up, 2 = down), the buttons held, and how many frames each was held.
--   * Frame data     : Player 1's last move — the frame it made contact, how long until Player 1 could
--                      act again, and frame advantage on hit / block (+ is good for Player 1).
--   * Combo readout  : hits and damage of the current combo, the best combo so far, and the meter.
--
--   * Hitboxes       : F10 shows the collision boxes (red = attack, blue = hurtbox, green = push box).
--   * Combo trials   : five goals (a 3-hit chain up to a 10-hit, 300-damage combo), ticked off as you land them.
--
-- F9 cycles: everything -> inputs only -> frame data only -> off. It only draws in Training mode.
-- Everything runs inside pcall: if anything here misbehaves the fight carries on without the overlay.

local arena = ...
local tr = { mode = 3 }

local HELD = { { 'x', 'LP' }, { 'y', 'MP' }, { 'z', 'HP' }, { 'a', 'LK' }, { 'b', 'MK' }, { 'c', 'HK' } }
local ROWS = 9

local hist = {}                  -- newest first: { dir = 5, btn = 'LP+LK', n = frames }
local fd = { rec = nil, last = nil, p2free = nil }
local combo = { hits = 0, dmg = 0, start = 0, best = 0, bestdmg = 0 }

local hud = {}
local function init()
	if hud.ready ~= nil then return hud.ready end
	local ok, f = pcall(fontNew, 'Roboto_Bold.def', -1)
	local ok2, fb = pcall(fontNew, 'Cinzel_Black.def', -1)
	if not ok or not f or not ok2 or not fb then hud.ready = false return false end
	local function txt(font, align)
		local ti = textImgNew()
		textImgSetFont(ti, font)
		textImgSetLocalcoord(ti, arena.W or 427, 240)
		textImgSetAlign(ti, align or 0)
		return ti
	end
	hud.l, hud.r, hud.big = txt(f, 1), txt(f, -1), txt(fb, 1)
	hud.ready = true
	return true
end

local function put(ti, text, x, y, sc, r, g, b)
	textImgSetText(ti, text)
	textImgSetScale(ti, sc, sc)
	textImgSetColor(ti, 8, 10, 18, 255)
	for _, o in ipairs({ { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } }) do
		textImgSetPos(ti, x + o[1] * .6, y + o[2] * .6)
		textImgDraw(ti)
	end
	textImgSetPos(ti, x, y)
	textImgSetColor(ti, r, g, b, 255)
	textImgDraw(ti)
end

local function cg(p, name)
	local ok, v = pcall(commandGetState, p, name)
	return ok and v or false
end

local function numpad()
	local x = cg(1, 'holdfwd') and 1 or (cg(1, 'holdback') and -1 or 0)
	local y = cg(1, 'holdup') and 1 or (cg(1, 'holddown') and -1 or 0)
	return 5 + x + 3 * y
end

local function buttons()
	local t = {}
	for _, h in ipairs(HELD) do
		if cg(1, h[1]) then t[#t + 1] = h[2] end
	end
	return table.concat(t, '+')
end

-- ── input history ──
local function trackInputs()
	local d, b = numpad(), buttons()
	local top = hist[1]
	if top and top.dir == d and top.btn == b then
		top.n = math.min(top.n + 1, 999)
	else
		table.insert(hist, 1, { dir = d, btn = b, n = 1 })
		hist[ROWS + 1] = nil
	end
end

-- ── frame data for Player 1's last move ──
local function sample(p)
	if not player(p) then return nil end
	local s = {
		st = stateNo(), mt = moveType(), t = time(), ctrl = ctrl(),
		contact = moveContact(), hit = moveHit(), guard = moveGuarded(),
		life = life(), combo = comboCount(),
	}
	return s
end

local tick = 0
local function trackFrames(s1, s2)
	local r = fd.rec
	local attacking = s1.mt == 'A'
	if attacking and (not r or r.st ~= s1.st) then
		r = { st = s1.st, t0 = tick, contactAt = nil, kind = nil, p1free = nil, p2free = nil }
		fd.rec = r
		fd.p2free = nil
	end
	if not r then return end
	if not r.contactAt and (s1.hit or 0) > 0 then r.contactAt, r.kind = s1.t, 'HIT' end
	if not r.contactAt and (s1.guard or 0) > 0 then r.contactAt, r.kind = s1.t, 'BLOCK' end
	if r.contactAt then
		if not r.p1free and s1.ctrl and not attacking then r.p1free = tick end
		if not r.p2free and s2 and s2.ctrl and s2.mt ~= 'H' and tick > r.t0 + 2 then r.p2free = tick end
	end
	-- finished: Player 1 can act again (whiffed move) or both are free (move connected)
	local done = false
	if not r.contactAt then
		done = (s1.ctrl and not attacking) and tick > r.t0 + 1
	else
		done = r.p1free and r.p2free
	end
	if done then
		fd.last = {
			st = r.st, kind = r.kind or 'WHIFF', contact = r.contactAt,
			total = (r.p1free or tick) - r.t0,
			adv = (r.p1free and r.p2free) and (r.p2free - r.p1free) or nil,
		}
		fd.rec = nil
	end
	-- time out a record that never resolves (e.g. the opponent is a dummy that stays down)
	if fd.rec and tick - fd.rec.t0 > 240 then fd.rec = nil end
end

-- ── combo and damage ──
local prevLife
local function trackCombo(s2)
	if not s2 then return end
	local c = s2.combo or 0
	local before = prevLife or s2.life
	prevLife = s2.life
	if c > 0 then
		if not combo.active then combo.start, combo.active = before, true end
		combo.hits = c
		combo.dmg = math.max(0, combo.start - s2.life)
		if combo.dmg > combo.bestdmg then combo.best, combo.bestdmg = c, combo.dmg end
	else
		combo.active = false   -- keep showing the last combo until a new one starts
	end
end

local TRIALS = {
	{ text = '3-hit chain', hits = 3 },
	{ text = '5-hit combo', hits = 5 },
	{ text = '150-damage combo', dmg = 150 },
	{ text = '8-hit combo', hits = 8 },
	{ text = '10 hits, 300 damage', hits = 10, dmg = 300 },
}
local trialsDone = {}
local function trackTrials()
	for i, t in ipairs(TRIALS) do
		if not trialsDone[i] and combo.hits >= (t.hits or 0) and combo.dmg >= (t.dmg or 0) and combo.hits > 0 then
			trialsDone[i] = true
			if arena.notify then pcall(arena.notify, 'Trial cleared: ' .. t.text) end
		end
	end
end

local keyDown, boxDown, boxes = false, false, false
local function toggle()
	local down = false
	local ok, v = pcall(getKey, 'F9')
	if ok and v then down = true end
	if down and not keyDown then tr.mode = (tr.mode + 3) % 4 end   -- 3 -> 2 -> 1 -> 0 -> 3
	keyDown = down
	local ok2, b = pcall(getKey, 'F10')
	b = ok2 and b or false
	if b and not boxDown then
		boxes = not boxes
		pcall(toggleClsnDisplay, boxes)
	end
	boxDown = b
end

local function draw()
	if not init() then return end
	local W = arena.W or 427
	if tr.mode % 2 == 1 then   -- input display, bottom left
		put(hud.l, 'INPUTS (F9)', 6, 128, .26, 150, 160, 190)
		for i, h in ipairs(hist) do
			local y = 128 + i * 9.5
			local a = (i == 1) and 1 or math.max(.45, 1 - i * .07)
			put(hud.l, tostring(h.dir), 6, y, .3, 255 * a, 210 * a, 90 * a)
			put(hud.l, h.btn, 20, y, .3, 240 * a, 244 * a, 255 * a)
			put(hud.l, tostring(h.n), 70, y, .26, 140 * a, 150 * a, 175 * a)
		end
	end
	if tr.mode >= 2 then       -- frame data and combo, right side
		local x = W - 8
		put(hud.r, 'FRAME DATA', x, 128, .26, 150, 160, 190)
		local l = fd.last
		if l then
			local kc = (l.kind == 'HIT') and { 255, 214, 100 } or ((l.kind == 'BLOCK') and { 120, 190, 255 } or { 170, 176, 196 })
			put(hud.r, l.kind .. (l.contact and ('  frame ' .. l.contact) or ''), x, 138, .32, kc[1], kc[2], kc[3])
			put(hud.r, 'P1 free after ' .. l.total .. 'f', x, 148, .3, 240, 244, 255)
			if l.adv then
				local good = l.adv >= 0
				put(hud.r, (good and '+' or '') .. l.adv .. ' on ' .. l.kind:lower(), x, 160, .4, good and 120 or 255, good and 230 or 110, good and 150 or 100)
			end
		else
			put(hud.r, 'hit the dummy', x, 138, .3, 170, 176, 196)
		end
		put(hud.r, 'COMBO', x, 178, .26, 150, 160, 190)
		put(hud.r, combo.hits .. ' hits   ' .. combo.dmg .. ' dmg', x, 188, .34, 255, 244, 200)
		put(hud.r, 'best ' .. combo.best .. ' hits / ' .. combo.bestdmg .. ' dmg', x, 199, .26, 170, 176, 196)
		local done, nextT = 0, nil
		for i, t in ipairs(TRIALS) do
			if trialsDone[i] then done = done + 1 elseif not nextT then nextT = t end
		end
		put(hud.r, 'TRIALS ' .. done .. ' / ' .. #TRIALS .. '   hitboxes F10', x, 100, .26, 150, 160, 190)
		put(hud.r, nextT and ('next: ' .. nextT.text) or 'all trials cleared', x, 110, .3, nextT and 240 or 120, nextT and 244 or 230, nextT and 255 or 150)
	end
end

hook.add('loop', 'arena.training', function()
	if not gameMode('training') then
		if #hist > 0 or fd.last then hist, fd, combo = {}, { }, { hits = 0, dmg = 0, start = 0, best = 0, bestdmg = 0 } end
		if boxes then boxes = false; pcall(toggleClsnDisplay, false) end
		if next(trialsDone) then trialsDone = {} end
		return
	end
	pcall(function()
		tick = tick + 1
		toggle()
		if roundState() ~= 2 then
			if tr.mode > 0 then draw() end
			return
		end
		trackInputs()
		local s1, s2 = sample(1), sample(2)
		player(1)
		if s1 then
			trackFrames(s1, s2)
			trackCombo(s2)
			trackTrials()
		end
		if tr.mode > 0 then draw() end
	end)
	pcall(player, 1)
end)

return tr
