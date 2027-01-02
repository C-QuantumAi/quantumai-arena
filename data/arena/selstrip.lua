-- QuantumAI Arena — the fighter strip shared by every "pick a fighter" screen.
--
-- The P1 select screen is drawn by the engine from [Select Info] in
-- data/arena/system.def. The engine (patch 0008) rewrites that section at start-up so
-- the strip fits the roster: its position, columns, rows, cell size and spacing. This
-- module reads the same values, so Arcade's "Choose your opponent" and the Brawl Room
-- draw exactly the same strip, in the same place and size, as the select screen:
-- nothing widens or moves between P1's pick and the next one.
--
-- Everything here is in motif units (427 x 240 for our 16:9 motif).
--
--   local S = loadfile('data/arena/selstrip.lua')()
--   local L = S.layout(n)              -- n cells (fighters + Random)
--   S.keepVisible(L, i)                -- scroll so cell i (1-based) is on screen
--   for k = 1, n do local x, y = S.cellXY(L, k) if x then ... end end
--   S.cellBg(L, x, y)  S.face(L, row, x, y)  S.random(L, x, y)
--   S.portrait(row, x, y, w, h, facing) -- a fighter's big portrait fitted in a box

local S = {}

local function mi() return (motif and motif.info) or {} end
S.W = (mi().localcoord and mi().localcoord[1]) or 427
S.H = (mi().localcoord and mi().localcoord[2]) or 240

local function num(v, d)
	if type(v) == 'table' then v = v[1] end
	return tonumber(v) or d
end

-- the layout the engine uses for the select screen, plus scrolling for rosters
-- larger than the strip (the engine shares cells there; we scroll instead)
function S.layout(n)
	local si = (motif and motif.select_info) or {}
	local cell = num(si.cell and si.cell.size, 27)
	local gap = num(si.cell and si.cell.spacing, 4)
	local cols = math.max(1, num(si.columns, 12))
	local rows = math.max(1, num(si.rows, 3))
	local x0 = num(si.pos, S.W / 2 - (cols * (cell + gap) - gap) / 2)
	local y0 = (type(si.pos) == 'table' and tonumber(si.pos[2])) or (228 - rows * (cell + gap))
	local L = {
		n = n, cell = cell, gap = gap, pitch = cell + gap, cols = cols, rows = rows,
		x0 = x0, y0 = y0, top = 0, totalRows = math.ceil(n / cols),
		pscale = num(si.portrait and si.portrait.scale, cell / 27),
		poff = (si.portrait and si.portrait.offset) or { 0, 0 },
	}
	L.bottom = L.y0 + L.rows * L.pitch - L.gap
	L.width = L.cols * L.pitch - L.gap
	return L
end

function S.keepVisible(L, i)
	local row = math.floor((i - 1) / L.cols)
	if row < L.top then L.top = row elseif row >= L.top + L.rows then L.top = row - L.rows + 1 end
	L.top = math.max(0, math.min(L.top, math.max(0, L.totalRows - L.rows)))
end

-- top-left of cell k (1-based), or nil when it is scrolled out of view
function S.cellXY(L, k)
	local c, r = (k - 1) % L.cols, math.floor((k - 1) / L.cols) - L.top
	if r < 0 or r >= L.rows then return nil end
	return L.x0 + c * L.pitch, L.y0 + r * L.pitch
end

-- moves the cursor like the select screen: wraps along a row, up/down by a row
function S.move(L, i, dir)
	local n = L.n
	if dir == 'R' then i = i % n + 1
	elseif dir == 'L' then i = (i - 2) % n + 1
	elseif dir == 'D' then i = i + L.cols if i > n then i = ((i - 1) % L.cols) + 1 end
	elseif dir == 'U' then i = i - L.cols if i < 1 then
		local col = (i + L.cols - 1) % L.cols
		local last = math.floor((n - 1 - col) / L.cols) * L.cols + col + 1
		i = math.max(1, math.min(n, last))
	end end
	S.keepVisible(L, i)
	return i
end

-- a scroll bar at the right of the strip when the roster is taller than the strip
function S.scrollbar(L, box)
	if L.totalRows <= L.rows then return end
	local h = L.rows * L.pitch - L.gap
	local x = L.x0 + L.width + 2
	box(x, L.y0, 2, h, 30, 36, 54)
	local th = math.max(6, h * L.rows / L.totalRows)
	box(x, L.y0 + (h - th) * L.top / math.max(1, L.totalRows - L.rows), 2, th, 150, 170, 200)
end

local function drawAnim(a, x, y, sx, sy, facing)
	animSetLocalcoord(a, S.W, S.H)
	animSetScale(a, sx, sy or sx)
	animSetFacing(a, facing or 1)
	animSetPos(a, x, y)
	animUpdate(a)
	animDraw(a)
end

-- the motif's own pictures (empty cell, random) belong to the select screen: moved from where they are, never given a new
-- place of their own (animSetPos), or the select screen draws them off the screen afterwards
local function drawMotif(a, x, y, sx, sy)
	animSetLocalcoord(a, S.W, S.H)
	animReset(a, { 'pos' })
	animSetScale(a, sx, sy or sx)
	animSetFacing(a, 1)
	animAddPos(a, x, y)
	animUpdate(a)
	animDraw(a)
end

-- the motif's empty-cell art (same as the select screen), scaled with the cell
function S.cellBg(L, x, y)
	local bg = motif and motif.select_info and motif.select_info.cell and motif.select_info.cell.bg
	if bg and bg.AnimData then
		local sc = bg.scale or { L.cell / 27 * 0.25, L.cell / 27 * 0.25 }
		drawMotif(bg.AnimData, x, y, sc[1], sc[2])
		return true
	end
	return false
end

function S.random(L, x, y)
	local rd = motif and motif.select_info and motif.select_info.cell and motif.select_info.cell.random
	if rd and rd.AnimData then
		local sc = rd.scale or { L.cell / 27 * 0.25, L.cell / 27 * 0.25 }
		drawMotif(rd.AnimData, x + L.poff[1], y + L.poff[2], sc[1], sc[2])
		return true
	end
	return false
end

-- small face (9000,0), loaded the way the select screen loads it
local faces, bigs, boosted = {}, {}, {}
-- pictures are kept per fighter and look (editions can have their own portrait: data/arena/vault.lua)
local function lookKey(row, ch)
	local v = arenaVault
	if v and v.lookOn then
		local ok, on = pcall(v.lookOn, ch.char_ref, v.viewer)
		if ok and on then return row .. ':edition' end
	end
	return row
end
local function faceAnim(row)
	local ch = main.t_selChars and main.t_selChars[row]
	if not ch or ch.char_ref == nil then return nil end
	local key = lookKey(row, ch)
	if faces[key] then return faces[key], ch end
	if not boosted[row] then
		boosted[row] = true
		if main.f_preloadBoostChar then pcall(main.f_preloadBoostChar, ch.char_ref) end
	end
	if not ch.cell_data_ready and main.f_materializeCharCell then pcall(main.f_materializeCharCell, row) end
	local a
	local params = motif.select_info.portrait
	if main.f_animSprLookups then
		for _, v in ipairs(main.f_animSprLookups(params)) do
			a = animGetPreloadedCharData(ch.char_ref, v[1], v[2])
			if a then break end
		end
	end
	a = a or animGetPreloadedCharData(ch.char_ref, 9000, 0)
	if a then animSetLayerno(a, 0) faces[key] = a end     -- layer 0: the selection frame is drawn over the face
	return a, ch
end

-- the engine's resolution fix: portraitscale and the fighter's localcoord
local function resFix(ch)
	return (ch.portraitscale or 1) * S.W / (ch.localcoord or S.W)
end

function S.face(L, row, x, y)
	local a, ch = faceAnim(row)
	if not a then return false end
	local k = L.pscale * resFix(ch)
	drawAnim(a, x + L.poff[1], y + L.poff[2], k, k)
	return true
end

-- the big portrait (9000,1) fitted (aspect kept) into a w x h box and clipped to it
function S.portrait(row, x, y, w, h, facing, anchor)
	local ch = main.t_selChars and main.t_selChars[row]
	if not ch or ch.char_ref == nil then return false end
	local key = lookKey(row, ch)
	local a = bigs[key]
	if a == nil then
		a = animGetPreloadedCharData(ch.char_ref, 9000, 1) or false
		bigs[key] = a
	end
	if not a then return S.faceFit(row, x, y, w, h) end
	local info = animGetSpriteInfo and animGetSpriteInfo(a)
	local sw, sh = 120, 140
	local ox, oy = 0, 0
	if info and info.Size then
		sw, sh = math.max(1, info.Size[1]), math.max(1, info.Size[2])
		ox, oy = (info.Offset and info.Offset[1]) or 0, (info.Offset and info.Offset[2]) or 0
	end
	local k = math.min(w / sw, h / sh)
	local dw, dh = sw * k, sh * k
	-- bottom-aligned (portraits stand on the name bar); centred across, or to one side
	local left = x + (w - dw) / 2
	if anchor == 'left' then left = x elseif anchor == 'right' then left = x + w - dw end
	local top = y + h - dh
	animSetWindow(a, x, y, x + w, y + h)
	if (facing or 1) < 0 then
		drawAnim(a, left + dw - ox * k, top + oy * k, k, k, -1)
	else
		drawAnim(a, left + ox * k, top + oy * k, k, k, 1)
	end
	animSetWindow(a, 0, 0, S.W, S.H)
	return true
end

-- fallback when a fighter has no big portrait: its face, scaled up into the box
function S.faceFit(row, x, y, w, h)
	local a, ch = faceAnim(row)
	if not a then return false end
	local info = animGetSpriteInfo and animGetSpriteInfo(a)
	local sw, sh = 25, 25
	if info and info.Size then sw, sh = math.max(1, info.Size[1]), math.max(1, info.Size[2]) end
	local k = math.min(w / sw, h / sh)
	drawAnim(a, x + (w - sw * k) / 2, y + h - sh * k, k, k)
	return true
end

return S
