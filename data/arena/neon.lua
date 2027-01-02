-- QuantumAI Arena — the interface kit: metal titles, neon panels, player cards, key and button hints.
--
-- The pictures are data/arena/neon.sff, made by tools/neonforge.py (names and sizes: data/arena/neon_kit.lua). Every
-- menu, list, picker and message of the game is drawn with what is in here, so they all look the same.
--
-- All sizes are units of our 427 x 240 screen; pictures are stored at 4.5 pixels per unit (1080p).
-- Loaded first by data/arena/arena.lua as arena.neon; scripts the engine runs by itself (Arcade, the Story Tower) use
-- the global arenaNeon.

local arena = ...
local N = { W = 427, H = 240 }
local W, H = N.W, N.H

-- P1 to P4 as in the fights, and the colours of the lettering
N.PLAYER = { { 76, 196, 244 }, { 255, 145, 70 }, { 70, 220, 130 }, { 179, 108, 246 } }
N.WHITE, N.SOFT, N.DIM, N.CYAN, N.ICE, N.GOLD, N.WARN = { 240, 246, 250 }, { 190, 208, 220 }, { 132, 152, 168 }, { 96, 214, 240 }, { 200, 244, 255 }, { 255, 214, 130 }, { 255, 116, 116 }

-- the layer everything is drawn on: 0, and 2 over a paused fight (the engine darkens the fight on 1)
N.layer = 0

local kit, pics, sheet, rect, solid
local ready
local function load()
	if ready ~= nil then return ready end
	ready = false
	local f = loadfile and loadfile('data/arena/neon_kit.lua')
	local ok, t = pcall(f or function() end)
	if not ok or type(t) ~= 'table' then return false end
	local ok2, s = pcall(sffNew, 'data/arena/neon.sff')
	if not ok2 or not s then return false end
	kit, sheet, pics = t, s, {}
	rect, solid = rectNew(), rectNew()
	rectSetLocalcoord(rect, W, H)
	rectSetLocalcoord(solid, W, H)
	ready = true
	return true
end
N.ready = load
function N.has(name) return load() and kit.pics[name] ~= nil end

-- edges land on whole pixels of the screen, so lines stay sharp and parts of a frame meet without a seam
local ppu, sized = 4.5, 0
local function snap(v) return math.floor(v * ppu + .5) / ppu end
local function measure()
	sized = sized - 1
	if sized > 0 or type(arenaScreenSize) ~= 'function' then return end
	sized = 120
	local ok, w, h = pcall(arenaScreenSize)
	if ok and type(h) == 'number' and h > 0 and w > 0 then ppu = math.min(w / W, h / H) end
end
function N.size(name)
	local k = load() and kit.pics[name]
	if not k then return 0, 0 end
	return k[2] / 4.5, k[3] / 4.5
end

-- ── pictures ──
-- o.a = see-through (0 to 1), o.flip = mirrored, o.free = not moved to whole pixels
function N.tex(name, x, y, w, h, o)
	local k = load() and kit.pics[name]
	if not k then return false end
	local a = pics[name]
	if a == nil then
		a = animNew(sheet, '1,' .. k[1] .. ', 0,0, -1') or false
		pics[name] = a
	end
	if not a then return false end
	w, h = w or k[2] / 4.5, h or k[3] / 4.5
	local x0, y0, x1, y1 = x, y, x + w, y + h
	if not (o and o.free) then x0, y0, x1, y1 = snap(x0), snap(y0), snap(x1), snap(y1) end
	animSetScale(a, math.max(.0001, (x1 - x0) / k[2]), math.max(.0001, (y1 - y0) / k[3]))
	local flip = o and o.flip
	animSetFacing(a, flip and -1 or 1)
	local al = o and o.a or 1
	if al < 1 then animSetAlpha(a, math.floor(al * 255), math.floor(256 - al * 255)) else animSetAlpha(a, 255, 0) end
	animSetPos(a, (flip and x1 or x0) - (W - 320) / 2, y0)      -- Lua anims live in a 320 x 240 frame in the middle of the screen
	animSetLayerno(a, N.layer)
	animUpdate(a)
	animDraw(a)
	return true
end
function N.center(name, x, y, k, o)
	local w, h = N.size(name)
	return N.tex(name, x - w * (k or 1) / 2, y - h * (k or 1) / 2, w * (k or 1), h * (k or 1), o)
end
function N.box(x, y, w, h, r, g, b)
	if not load() then return end
	rectSetColor(solid, r, g, b)
	rectSetWindow(solid, snap(x), snap(y), snap(x + w), snap(y + h))
	rectUpdate(solid)
	rectDraw(solid, N.layer)
end
function N.veil(x, y, w, h, a, r, g, b)      -- a = how dark, 0 to 1
	if not load() then return end
	local v = math.floor(a * 256)
	rectSetColor(rect, r or 4, g or 9, b or 15)
	rectSetAlpha(rect, v, 256 - v)
	rectSetWindow(rect, snap(x), snap(y), snap(x + w), snap(y + h))
	rectUpdate(rect)
	rectDraw(rect, N.layer)
end

-- ── lettering ──
-- x, y = where the line of the letters stands; size = height of the letters' box. o: align (-1 right, 0 middle, 1 left),
-- font (bold, text, title, serif), c = colour, max = widest it may get (smaller letters beyond that), plain = no shadow
local FONT = { bold = 'Roboto_Bold.def', text = 'Roboto_Medium.def', title = 'Cinzel_Black.def', serif = 'Cinzel_Bold.def' }
local fonts, lines = {}, {}
local function sprite(font, align)
	local key = font .. align
	if lines[key] == nil then
		if fonts[font] == nil then
			local ok, f = pcall(fontNew, FONT[font], -1)
			fonts[font] = ok and f or false
		end
		if not fonts[font] then lines[key] = false return false end
		local ti = textImgNew()
		textImgSetFont(ti, fonts[font])
		textImgSetLocalcoord(ti, W, H)
		textImgSetAlign(ti, align)
		lines[key] = ti
	end
	return lines[key]
end
local widths, count = {}, 0
function N.width(s, size, font)
	font = font or 'text'
	local key = font .. s
	local w = widths[key]
	if not w then
		local ti = sprite(font, 1)
		if not ti then return #s * size * .5 end
		local ok, v = pcall(textImgGetTextWidth, ti, s)
		w = ok and v or #s * 13
		if count > 3000 then widths, count = {}, 0 end
		widths[key], count = w, count + 1
	end
	return w * size / 27
end
function N.say(s, x, y, size, o)
	o = o or {}
	local font, align, c = o.font or 'text', o.align or 1, o.c or N.WHITE
	local ti = sprite(font, align)
	if not ti or s == nil or s == '' then return 0 end
	s = tostring(s)
	local w = N.width(s, size, font)
	if o.max and w > o.max then size = size * o.max / w w = o.max end
	textImgSetLayerno(ti, N.layer)
	textImgSetText(ti, s)
	textImgSetScale(ti, size / 27, size / 27)
	if not o.plain then
		local d = math.max(.35, size * .045)
		textImgSetColor(ti, 3, 6, 11, math.floor((o.a or 1) * 190))
		textImgSetPos(ti, x + d * .6, y + d)
		textImgDraw(ti)
	end
	textImgSetColor(ti, c[1], c[2], c[3], math.floor((o.a or 1) * 255))
	textImgSetPos(ti, x, y)
	textImgDraw(ti)
	return w
end
function N.wrap(text, width, size, font)
	local out, line = {}, ''
	for word in tostring(text):gmatch('%S+') do
		local try = line == '' and word or (line .. ' ' .. word)
		if line ~= '' and N.width(try, size, font) > width then out[#out + 1] = line line = word else line = try end
	end
	if line ~= '' then out[#out + 1] = line end
	return out
end

-- ── frames ──
local function nine(pre, x, y, w, h, out, center, o)
	local r = N.size(pre .. 'tl')
	local x0, y0, x3, y3 = snap(x - out), snap(y - out), snap(x + w + out), snap(y + h + out)
	local k = math.min(r, (x3 - x0) / 2, (y3 - y0) / 2)
	local x1, y1, x2, y2 = snap(x0 + k), snap(y0 + k), snap(x3 - k), snap(y3 - k)
	if center then N.tex(pre .. 'c', x1, y1, x2 - x1, y2 - y1, o) end
	N.tex(pre .. 't', x1, y0, x2 - x1, y1 - y0, o)
	N.tex(pre .. 'b', x1, y2, x2 - x1, y3 - y2, o)
	N.tex(pre .. 'l', x0, y1, x1 - x0, y2 - y1, o)
	N.tex(pre .. 'r', x2, y1, x3 - x2, y2 - y1, o)
	N.tex(pre .. 'tl', x0, y0, x1 - x0, y1 - y0, o)
	N.tex(pre .. 'tr', x2, y0, x3 - x2, y1 - y0, o)
	N.tex(pre .. 'bl', x0, y2, x1 - x0, y3 - y2, o)
	N.tex(pre .. 'br', x2, y2, x3 - x2, y3 - y2, o)
end
-- a panel with cut corners and heavy brackets; colour 'cyan' or 'gold'
function N.panel(x, y, w, h, col, dark)
	N.veil(x + 1.5, y + 1.5, w - 3, h - 3, dark or .42)
	nine('panel_' .. (col or 'cyan') .. '_', x, y, w, h, 1.6, true)
end
-- a straight neon frame: p1 to p4, off, pick
function N.frame(x, y, w, h, col, o) nine('card_' .. (col or 'p1') .. '_', x, y, w, h, 2.6, false, o) end
-- a band of information with brackets at its ends
function N.band(x, y, w, h)
	local k = h / 18
	N.tex('band', x, y, 12 * k, h)
	N.tex('band_r', x + w - 12 * k, y, 12 * k, h)
	N.veil(x + 12 * k, y + 1.5 * k, w - 24 * k, h - 3 * k, .86, 11, 23, 34)
	N.veil(x + 12 * k, y + 1.5 * k, w - 24 * k, .25, .6, 110, 160, 180)
	N.veil(x + 12 * k, y + h - 1.75 * k, w - 24 * k, .25, .6, 110, 160, 180)
end

-- ── titles ──
-- the big ones are cast in metal beforehand (title_...); anything else is set in the same lettering
function N.metal(text, x, y, k, max)      -- x = middle, y = middle of the letters
	local key = 'title_' .. text:upper()
	k = k or 1
	if N.has(key) then
		local w = N.size(key)
		if max and w * k > max then k = max / w end
		N.center(key, x, y, k)
		return w * k
	end
	local size = 17 * k
	return N.say(text:upper(), x, y + size * .36, size, { font = 'title', align = 0, c = { 218, 228, 238 }, max = max })
end
-- the head of a page: the title in its frame, and a second line in the tab under it
function N.headline(text, sub, right, clear)        -- clear: no dark band (the page has drawn it already, behind its pictures)
	if not clear then N.veil(0, 0, W, 34, .30) end
	N.tex(sub and 'headline' or 'headline_plain', 0, 1, W, 36)
	N.metal(text, W / 2, 11.5, .76, 226)
	if sub then N.say(sub:upper(), W / 2, 28.3, 6.2, { align = 0, font = 'bold', c = N.ICE, max = 84 }) end
	if right then N.say(right:upper(), W / 2 + 54, 28.3, 5, { c = N.SOFT, max = 74 }) end
end

-- ── which keys and buttons ──
-- what the first connected controller calls "choose" and "back", or nothing when only the keyboard is there
local PADPIC = { Cross = 'pad_cross', Circle = 'pad_circle', A = 'pad_A', B = 'pad_B' }
local function pad()
	if not arena or type(arena.connected) ~= 'table' then return nil end
	for _, d in pairs(arena.connected) do
		local l = d.labels or {}
		return { ok = PADPIC[l.A] or 'pad_A', back = PADPIC[l.B] or 'pad_B' }
	end
	return nil
end
-- the line at the foot of the screen. list = { { 'lr', 'player' }, { 'ok', 'choose' }, { 'back', 'back' }, { 'key_tab', 'swap' }, 'words' }
local DPAD = { lr = 'dpad_lr', ud = 'dpad_ud', all = 'dpad_lrud' }
function N.hints(list, y, size)
	y, size = y or 233.5, size or 7.4
	local p = pad()
	local parts, total = {}, 0
	for i, it in ipairs(list) do
		local e = { text = type(it) == 'table' and it[2] or it, pics = {} }
		if type(it) == 'table' then
			if DPAD[it[1]] then e.pics[1] = DPAD[it[1]]
			elseif it[1] == 'ok' then e.pics[1] = 'key_enter' if p then e.pics[2] = p.ok end
			elseif it[1] == 'back' then e.pics[1] = 'key_esc' if p then e.pics[2] = p.back end
			elseif N.has(it[1]) then e.pics[1] = it[1] end
		end
		e.w = N.width(e.text, size)
		for _, n in ipairs(e.pics) do e.w = e.w + N.size(n) + 1 end
		if #e.pics > 0 then e.w = e.w + 1 end
		total = total + e.w + (i > 1 and 11 or 0)
		parts[i] = e
	end
	local k = math.min(1, (W - 16) / math.max(1, total))
	local x = W / 2 - total * k / 2
	N.veil(0, y - 6.5, W, H - y + 6.5, .40)
	N.tex('foot', 0, y - 8.5, W, 4)
	for i, e in ipairs(parts) do
		if i > 1 then N.say('·', x + 5.5 * k, y + 2.4 * k, size * k, { align = 0, c = N.CYAN, font = 'bold', plain = true }) x = x + 11 * k end
		for _, n in ipairs(e.pics) do
			local w, h = N.size(n)
			N.tex(n, x, y - h * k / 2, w * k, h * k)
			x = x + (w + 1) * k
		end
		if #e.pics > 0 then x = x + 1 * k end
		N.say(e.text, x, y + 2.5 * k, size * k, { c = { 214, 228, 238 } })
		x = x + N.width(e.text, size) * k
	end
end
-- the same line as plain words (who plays with what, and so on)
function N.footnote(text, y, size)
	y = y or 233.5
	N.veil(0, y - 6.5, W, H - y + 6.5, .40)
	N.tex('foot', 0, y - 8.5, W, 4)
	N.say(text, W / 2, y + 2.5, size or 7.4, { align = 0, c = { 214, 228, 238 }, max = W - 16 })
end

-- ── lists: options, pause, Brawl Room settings, the Vault ──
-- drawn from the same rows the engine's own list uses (itemname, displayname, vardisplay / infodisplay)
local FIXED = { portchange = true, detected = true, default = true, savereturn = true, commandlist = true, characterchange = true, reset = true, reload = true, exit = true, back = true }
local OPENS = { resolution = true, aspectratio = true, renderer = true, shaders = true }
local frames = 0
local function spacer(row) return tostring(row.itemname):match('^spacer%d*$') ~= nil or (row.displayname or '') == '' end
function N.rowValue(row)
	local v = row.vardisplay
	if v == nil then v = row.infodisplay end
	if v == nil or v == '' then return nil end
	v = tostring(v)
	local inner = v:match('^<%s*(.-)%s*>$')
	if inner then return inner, 'turn' end
	inner = v:match('^(.-)%s*>$')
	if inner then return inner, 'open' end
	if OPENS[row.itemname] then return v, 'open' end
	if row.plain or row.vardisplay == nil or FIXED[row.itemname] or tostring(row.itemname):match('^menu') then return v, nil end
	return v, 'turn'
end
-- o: x, w, top, pitch, size, rows (how many fit), active (false: nothing is chosen here), icons (false: none)
function N.list(t, item, cursorPosY, o)
	o = o or {}
	frames = frames + 1
	local rows = math.min(#t, o.rows or #t)
	local first = math.max(1, math.min(item - (cursorPosY or item) + 1, #t - rows + 1))
	if item < first then first = item elseif item > first + rows - 1 then first = item - rows + 1 end
	local pitch, size = o.pitch or 13, o.size or 8.2
	local w = o.w or 200
	local x = o.x or (W - w) / 2
	local tall = 0
	for i = first, first + rows - 1 do if t[i].itemname == 'fight' then tall = pitch * .72 end end
	local h = rows * pitch + tall + 13
	local y = o.top or 38
	N.panel(x, y, w, h, 'cyan', .46)
	local ry = y + 6.5
	local icons = o.icons ~= false
	for i = first, first + rows - 1 do
		local row = t[i]
		local on = i == item and o.active ~= false
		local base = ry + pitch / 2 + size * .31
		if row.itemname == 'fight' then
			local fh = pitch + tall
			local f = math.floor(frames / 4) % 3
			N.tex('fight_' .. (on and f or 0), x + 2.4, ry - 1.4, w - 4.8, fh + 2.8, { a = on and 1 or .62 })
			if icons then N.center('icon_sword-cross', x + 20, ry + fh / 2, 1.15) end
			N.say('FIGHT!', x + 29, ry + fh / 2 + 1.6, 10.5, { font = 'bold', c = on and N.WHITE or { 128, 226, 246 } })
			N.say('LAUNCH MATCH', x + 29.3, ry + fh / 2 + 7.2, 5, { c = on and N.ICE or N.SOFT })
			if on then N.center('right', x + w - 15, ry + fh / 2, 1.2) end
			ry = ry + fh
		else
			if not spacer(row) then
				if on then N.tex('row', x + 5.5, ry + .2, w - 11, pitch - .4) end
				local ic = icons and kit.icons[row.itemname] or nil
				if icons and not ic and tostring(row.itemname):match('^menu') then ic = 'cog' end
				ic = ic or (icons and 'circle-small')
				if ic then N.center('icon_' .. ic, x + 16, ry + pitch / 2, pitch / 13) end
				local lx = x + (icons and 25 or 12)
				local v, kind = N.rowValue(row)
				if o.flat then kind = nil end
				local right = x + w - 12
				local c = row.conflict and N.WARN or (on and N.WHITE or { 222, 232, 239 })
				if v then
					local vw = math.min(N.width(v, size), w * .5)
					if kind == 'open' then
						if on then N.tex('pill', right - vw - 17, ry + 1.2, vw + 22, pitch - 2.4) end
						N.center(on and 'right' or 'right_dim', right - 1, ry + pitch / 2)
						N.say(v, right - 7, base, size, { align = -1, c = c, max = w * .5 })
					elseif kind == 'turn' then
						N.center(on and 'right' or 'right_dim', right, ry + pitch / 2)
						N.say(v, right - 6.5, base, size, { align = -1, c = c, max = w * .5 })
						N.center(on and 'left' or 'left_dim', right - 13 - vw, ry + pitch / 2)
					else
						N.say(v, right + 1, base, size, { align = -1, c = row.conflict and N.WARN or (on and N.ICE or N.SOFT), max = w * .5 })
					end
					N.say(row.displayname, lx, base, size, { c = c, max = w - (lx - x) - 18 - vw - (kind and 17 or 0) })
				else
					if on and tostring(row.itemname):match('^menu') then N.center('right', right, ry + pitch / 2) end
					N.say(row.displayname, lx, base, size, { c = c, max = w - (lx - x) - 16 })
				end
			end
			if i < first + rows - 1 and not on and t[i + 1].itemname ~= 'fight' and not (i + 1 == item and o.active ~= false) then
				N.tex('rule', x + 9, ry + pitch - 1.5, w - 18, 3, { a = spacer(row) and .9 or .55 })
			end
			ry = ry + pitch
		end
	end
	-- more above or below
	if #t > rows then
		local bh = h - 24
		N.veil(x + w - 4.6, y + 12, 1.1, bh, .6, 40, 70, 90)
		N.box(x + w - 4.6, y + 12 + bh * (first - 1) / #t, 1.1, bh * rows / #t, N.CYAN[1], N.CYAN[2], N.CYAN[3])
	end
	return y + h
end

-- ── the strip of faces (the cells come from data/arena/selstrip.lua) ──
function N.mark(kind, n, x, y, cell)      -- kind cursor / mark: a frame round a cell of that size
	local k = cell / 20
	return N.tex(kind .. '_' .. n, x - 4 * k, y - 4 * k, 28 * k, 28 * k)
end
function N.tag(n, x, y, cell) local k = cell / 20 return N.tex('tag_' .. n, x - .3, y - .3, 11 * k, 7 * k) end

-- a player's plate over the strip: P1 on the left, P2 on the right; y = top of its tab
function N.plate(side, y, name, status, dim)
	local w = 170
	local c = N.PLAYER[side]
	local soft = { math.floor(c[1] * .55 + 110), math.floor(c[2] * .55 + 110), math.floor(c[3] * .55 + 110) }
	N.tex('plate_' .. side, side == 1 and 8 or W - 8 - w, y, w, 42, { a = dim and .7 or 1 })
	local x = side == 1 and 14 or W - 14
	local al = side == 1 and 1 or -1
	N.say('P' .. side, side == 1 and 15 or W - 15, y + 9.6, 11, { font = 'title', align = al, c = soft })
	N.say(name, x, y + 26.4, 14, { font = 'title', align = al, c = side == 1 and { 232, 242, 250 } or { 252, 240, 228 }, max = 138 })
	N.say((status or ''):upper(), x + al * .4, y + 34.6, 6.2, { align = al, c = soft, max = 138 })
end

-- ── a page of text: how to play, results, warnings. Any key closes it ──
-- o: first lines may be headings; returns false when it was left with Esc or B / Circle
function N.message(title, lines_, o)
	if not load() then return nil end
	o = o or {}
	local bg = o.bg or motif.optionbgdef
	local all, width = {}, 0
	local size, step = 8, 11.5
	for _, l in ipairs(lines_) do
		l = tostring(l)
		if l == '' then all[#all + 1] = '' else for _, p in ipairs(N.wrap(l, 330, size)) do all[#all + 1] = p width = math.max(width, N.width(p, size)) end end
	end
	if #all * step > 170 then step = 170 / #all size = math.min(size, step * .74) end
	local w = math.min(W - 30, math.max(210, width + 44))
	local h = #all * step + 20
	local y = math.max(38, 126 - h / 2)
	local snd = function(s) sndPlay(motif.Snd, s[1], s[2]) end
	local n = 0
	resetKey() esc(false)
	while true do
		n = n + 1
		measure()
		clearColor(bg.bgclearcolor[1], bg.bgclearcolor[2], bg.bgclearcolor[3])
		bgDraw(bg.BGDef, 0)
		N.veil(0, 0, W, H, .30)
		N.headline(title)
		N.panel(W / 2 - w / 2, y, w, h, 'cyan', .60)
		for i, l in ipairs(all) do N.say(l, W / 2, y + 10 + (i - .5) * step + size * .32, size, { align = 0, c = { 226, 235, 242 }, max = w - 20 }) end
		N.hints({ { 'ok', 'Close' } })
		bgDraw(bg.BGDef, 1)
		if main.f_preloadTick then pcall(main.f_preloadTick, 2) end
		refresh()
		if n > 10 then
			if esc() or getInput(-1, motif.option_info.menu.cancel.key) then
				esc(false) snd(motif.option_info.cancel.snd) resetKey()
				return false
			elseif getKey() ~= '' or getInput(-1, { 'a', 'b', 'c', 'x', 'y', 'z', 's', 'd', 'w', 'm' }) then
				snd(motif.option_info.cancel.snd) resetKey()
				return true
			end
		end
	end
end

-- ── the words the engine puts on its own titles ──
-- its option, pause and select screens only hand them to a text sprite: remember them, so the title can be drawn here
local titleOf, groupOf = {}, {}
do
	local orig = textImgSetText
	if type(orig) == 'function' then
		textImgSetText = function(ti, s, ...)
			if titleOf[ti] ~= nil then
				titleOf[ti] = tostring(s)
				if groupOf[ti] then titleOf[groupOf[ti]] = tostring(s) end
			end
			return orig(ti, s, ...)
		end
	end
end
-- group: several sprites that take turns with the same words; N.titleOf(group) is what was written last
function N.watch(ti, first, group)
	if ti == nil or titleOf[ti] ~= nil then return end
	titleOf[ti] = tostring(first or '')
	if group then groupOf[ti] = group titleOf[group] = titleOf[group] or '' end
end
function N.titleOf(ti) return ti ~= nil and titleOf[ti] or '' end

N.tick = measure
return N
