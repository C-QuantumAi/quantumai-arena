-- QuantumAI Arena — the Vault and the Story Tower helpers.
--
-- QAI Credits are earned in matches (playing, winning, perfects, Finisher KOs,
-- parries, Story Tower chapters) and spent in the Vault on fighter editions.
-- Credits are an in-game currency saved on this computer (save/arena_vault.lua);
-- they are not tokens and are not on-chain.
--
-- Every fighter has these looks ("arena_skin"):
--   0  Plain              the fighter as drawn
--   1  QuantumAI Edition  a blue power-up aura the whole match, the fighter in its own colours (free, the default)
--   2  Divine Edition     a gold power-up aura the whole match, unlocked per fighter
--                         with QAI Credits, or for free with a linked Cardano wallet that holds
--                         a $QAI holder tier or one of that fighter's Arena edition NFTs
--   7  the player's own NFT  a power-up aura and glow in the NFT's own colours; the Vault shows its picture
--                         (imported on the wallet page; usable while a linked wallet holds the NFT)
-- A fighter marked `look = true` below also changes appearance with editions 1 and 2 (same moves and hit boxes).
-- Editions are cosmetic only. CPU fighters wear the QuantumAI Edition; in a mirror match
-- (both sides the same fighter in the same look) the second side switches edition.
--
-- The Vault also links a Cardano / Ethereum wallet (engine patch 0004, the
-- arenaWallet* functions; settings in data/arena/chain.json).
--
-- The look is applied by the fighters themselves (charforge state -3 reads the
-- character variable "arena_skin": aura, glow and effect colours); this file only
-- sets that variable at the start of each match.

local arena = ...   -- passed by arena.lua
local vault = {}
arenaVault = vault  -- global: used by the Story Tower script (data/arena/tower.lua)

local FILE = 'save/arena_vault.lua'

vault.FIGHTERS = {
	{ id = 'axis', name = 'AXIS' },
	{ id = 'bulwark', name = 'Bulwark' },
	{ id = 'cipher', name = 'Cipher' },
	{ id = 'volt', name = 'Volt' },
	{ id = 'yosef', name = 'Yosef ben Ephraim' },
	{ id = 'lior', name = 'Lior ben Iftah' },
	{ id = 'israel', name = 'Israel' },
	{ id = 'stuntz', name = 'Super Stuntz' },
	{ id = 'rossella', name = 'Rossella' },
	{ id = 'sitra', name = 'The Sitra Achra' },
	{ id = 'satan', name = 'The Satan' },
	{ id = 'nephilim', name = 'Nephilim' },
	{ id = 'angel', name = 'Angel of Death' },
	{ id = 'theodore', name = 'General Theodore' },
	{ id = 'michael', name = 'Archangel Michael' },
	{ id = 'gabriel', name = 'Archangel Gabriel' },
	{ id = 'raphael', name = 'Archangel Raphael' },
	{ id = 'uriel', name = 'Archangel Uriel' },
	{ id = 'metatron', name = 'Metatron' },
	{ id = 'lilith', name = 'Lilith' },
	{ id = 'cain', name = 'Cain' },
	{ id = 'noah', name = 'Noah' },
	{ id = 'ramses', name = 'Pharaoh Ramses' },
	{ id = 'titus', name = 'General Titus' },
	{ id = 'nimrod', name = 'King Nimrod' },
	{ id = 'moses', name = 'Moses' },
	{ id = 'david', name = 'King David' },
	{ id = 'goliath', name = 'Goliath The Philistine' },
	{ id = 'samael', name = 'Samael The Fallen Angel' },
	{ id = 'shemyaza', name = 'Shemyaza The Fallen Angel' },
	{ id = 'kokabiel', name = 'Kokabiel' },
	{ id = 'azazel', name = 'Azazel The Fallen Angel' },
	{ id = 'armilus', name = 'Armilus' },
	{ id = 'makeda', name = 'Queen Makeda' },
	{ id = 'samson', name = 'Samson' },
	{ id = 'jeroboam', name = 'King Jeroboam' },
	{ id = 'cush', name = 'King of Cush' },
	{ id = 'achish', name = 'King Achish' },
	{ id = 'shaul', name = 'King Shaul' },
	{ id = 'maccabee', name = 'Yehuda Maccabee' },
	{ id = 'antiochus', name = 'King Antiochus IV Epiphanes' },
	{ id = 'solomon', name = 'King Solomon' },
	{ id = 'ashmedai', name = 'Ashmedai' },
	{ id = 'agag', name = 'King Agag' },
	{ id = 'lot', name = 'Lot' },
	{ id = 'delilah', name = 'Delilah' },
	{ id = 'shoshana', name = 'Shoshana', look = true },   -- look: her editions have their own drawings and portrait. She was called Rossella up to v0.1.4
}
-- look ids match charforge SKINS / EDITION_FX (0 Plain, 1 QuantumAI Edition, 2 Divine Edition, 7 own NFT)
vault.SKINS = {
	{ id = 1, name = 'QuantumAI Edition', cost = 0 },
	{ id = 2, name = 'Divine Edition', cost = 500 },
}
vault.DEFAULT_SKIN = 1
-- what the retired colour skins cost, refunded once to players who bought them
local OLD_SKIN_COST = { [1] = 100, [2] = 400, [3] = 200, [4] = 150, [5] = 250, [6] = 600 }
vault.REWARDS = { match = 10, win = 40, perfect = 25, finisher = 25, parry = 2, parryCap = 20,
	chapter = 60, tower = 250, bossrush = 400 }

local function blank()
	return { credits = 0, owned = {}, equipped = {}, equippedNft = {}, tower = {}, editions = 2, shoshana = true,
		stats = { matches = 0, wins = 0, perfects = 0, finishers = 0, parries = 0, earned = 0 } }
end
vault.state = blank()

-- ── save file (a plain Lua table) ──
local function ser(v, ind)
	ind = ind or ''
	if type(v) == 'table' then
		local keys = {}
		for k in pairs(v) do keys[#keys + 1] = k end
		table.sort(keys, function(a, b) return tostring(a) < tostring(b) end)
		local out = { '{' }
		for _, k in ipairs(keys) do
			local key = type(k) == 'number' and ('[' .. k .. ']') or string.format('[%q]', k)
			out[#out + 1] = ind .. '\t' .. key .. ' = ' .. ser(v[k], ind .. '\t') .. ','
		end
		out[#out + 1] = ind .. '}'
		return table.concat(out, '\n')
	elseif type(v) == 'string' then
		return string.format('%q', v)
	else
		return tostring(v)
	end
end

function vault.load()
	local f = loadfile and loadfile(FILE)
	local s = blank()
	local migrated = false
	if f then
		local ok, t = pcall(f)
		if ok and type(t) == 'table' then
			s.credits = tonumber(t.credits) or 0
			for _, k in ipairs({ 'owned', 'equipped', 'equippedNft', 'tower', 'bossrush' }) do
				if type(t[k]) == 'table' then s[k] = t[k] end
			end
			if type(t.stats) == 'table' then
				for k, v in pairs(t.stats) do s.stats[k] = tonumber(v) or 0 end
			end
			s.editions = t.editions
			s.shoshana = t.shoshana
			if not s.editions then
				-- the colour skins were retired for the two editions: refund what was bought
				local refund = 0
				for key, v in pairs(s.owned) do
					local sk = tonumber(tostring(key):match(':(%d+)$'))
					if v and sk and OLD_SKIN_COST[sk] then refund = refund + OLD_SKIN_COST[sk] end
				end
				s.credits = s.credits + refund
				s.owned = {}
				for fid, sk in pairs(s.equipped) do
					sk = tonumber(sk)
					s.equipped[fid] = (sk == 0 or sk == 7) and sk or vault.DEFAULT_SKIN   -- imported NFTs stay equipped
				end
				s.editions = 2
				s.refunded = refund
				migrated = true
			end
			if not s.shoshana then
				-- up to v0.1.4 Shoshana was called Rossella: what was bought and chosen for her then belongs to both now
				if s.owned['rossella:2'] then s.owned['shoshana:2'] = true end
				if s.equipped.shoshana == nil then s.equipped.shoshana, s.equippedNft.shoshana = s.equipped.rossella, s.equippedNft.rossella end
				s.shoshana = true
				migrated = true
			end
		end
	end
	vault.state = s
	if migrated then vault.save() end   -- so the refund happens only once
end

function vault.save()
	pcall(main.f_fileWrite, FILE, '-- QuantumAI Arena Vault (QAI Credits are in-game only)\nreturn ' .. ser(vault.state) .. '\n')
end

local function notify(msg)
	if arena and arena.notify then arena.notify(msg) end
end

function vault.award(n, why)
	if n <= 0 then return end
	vault.state.credits = vault.state.credits + n
	vault.state.stats.earned = (vault.state.stats.earned or 0) + n
	vault.save()
	notify(string.format('+%d QAI Credits · %s', n, why))
end

local function fighterByName(name)
	name = tostring(name or ''):lower()
	for _, f in ipairs(vault.FIGHTERS) do
		if f.name:lower() == name or f.id == name then return f end
	end
end

function vault.owned(fid, skin) return vault.state.owned[fid .. ':' .. skin] == true end
function vault.equippedSkin(fid)
	local v = vault.state.equipped[fid]
	if v == nil then return vault.DEFAULT_SKIN end
	return tonumber(v) or vault.DEFAULT_SKIN
end

-- ── wallet (engine patch 0004) ──
local HAS_WALLET = type(arenaWalletState) == 'function'
local walletCache, walletAt = nil, -1000
function vault.wallet(force)
	if not HAS_WALLET then return nil end
	local now = os.clock()
	if force or walletCache == nil or now - walletAt > 0.5 then
		local ok, w = pcall(arenaWalletState)
		if ok then walletCache, walletAt = w, now end
	end
	return walletCache
end

local function tierSkins(w)
	-- every holder-tier skin the linked wallet qualifies for
	local out = {}
	for _, tr in ipairs((w and w.tiers) or {}) do
		out[#out + 1] = { skin = tr.skin, tier = tr, ok = w.linked and (w.qaiNum or 0) >= tr.min_qai }
	end
	return out
end

local function ownsEdition(w, fid, edition)
	for _, e in ipairs((w and w.editions) or {}) do
		if e.fighter == fid and e.edition == edition then return true end
	end
	return false
end

local function importedById(w, id)
	for _, n in ipairs((w and w.imported) or {}) do
		if n.id == id then return n end
	end
end

-- does the linked wallet unlock the Divine Edition for this fighter? (a $QAI holder tier,
-- or one of the fighter's Arena edition NFTs from before the editions were reworked)
local function walletDivine(w, fid)
	if not (w and w.linked) then return false end
	for _, t in ipairs(tierSkins(w)) do
		if t.ok then return true end
	end
	for _, e in ipairs(w.editions or {}) do
		if e.fighter == fid then return true end
	end
	return false
end
vault.walletDivine = function(fid) return walletDivine(vault.wallet(), fid) end

-- can this fighter wear this look right now?
function vault.skinAvailable(fid, skin, nftId)
	skin = tonumber(skin) or 0
	if skin == 0 or skin == 1 then return true end
	if skin == 2 then return vault.owned(fid, 2) or walletDivine(vault.wallet(), fid) end
	if skin == 7 then
		local n = importedById(vault.wallet(), nftId)
		return n ~= nil and n.owned == true
	end
	return false
end

-- a glow colour from one of the NFT's colours, bright enough to see (a dark picture would give
-- an aura nobody can see); nil when the colour is close to grey
local function glowOf(r, g, b)
	r, g, b = tonumber(r) or 0, tonumber(g) or 0, tonumber(b) or 0
	local mx, mn = math.max(r, g, b), math.min(r, g, b)
	if mx < 1 or (mx - mn) / mx < .15 then return nil end
	local cut = mn * .7
	local k = 255 / (mx - cut)
	local c = { (r - cut) * k, (g - cut) * k, (b - cut) * k }
	local luma = .3 * c[1] + .59 * c[2] + .11 * c[3]
	local t = luma < 125 and (125 - luma) / (255 - luma) or 0
	for i = 1, 3 do c[i] = c[i] + (255 - c[i]) * t end
	return c
end

-- numbers for an NFT skin, from the two colours the engine picked from its picture:
-- x* the aura (charforge edition_aura), m* a* s* the body glow, which pulses towards the
-- second colour (charforge SKINS 7). A black-and-white NFT glows silver.
local function nftTint(n)
	local c1, c2 = glowOf(n.r, n.g, n.b), glowOf(n.r2, n.g2, n.b2)
	c1 = c1 or c2 or { 215, 225, 245 }
	c2 = c2 or c1
	local out = { sat = 225 }
	for i, k in ipairs({ 'r', 'g', 'b' }) do
		out['x' .. k] = math.floor(c1[i] * 1.45 + .5)   -- 1.45: the aura art is about 70% bright once turned grey
		out['m' .. k] = math.floor(215 + c1[i] * .16)
		out['a' .. k] = math.floor(c1[i] * .22)
		out['s' .. k] = math.floor(c2[i] * .14)
	end
	return out
end

-- ── editions with their own look: portraits ──
-- Sprites 9010,0 and 9010,1 of such a fighter are the face and big portrait of the edition look. In a fight the
-- fighter swaps its own sprites (charforge edition_look); here every menu picture follows the same rule as
-- prepareMatch: people wear what they equipped, CPU fighters the default edition, and online everyone is plain.
-- vault.viewer says whose fighter is being drawn: nil = a person's, 'cpu', or 'mirror' (the second of two alike).
if preloadListChar then
	preloadListChar(9010, 0)
	preloadListChar(9010, 1)
end
local plainPicture = animGetPreloadedCharData

function vault.lookOn(ref, viewer)
	local ok, nm = pcall(getCharName, ref)
	local f = ok and fighterByName(nm) or nil
	if not f or not f.look then return false end
	local okn, online = pcall(netPlay)
	if okn and online then return false end
	if viewer == 'mirror' then return true end
	local skin = vault.DEFAULT_SKIN
	if viewer ~= 'cpu' then
		skin = vault.equippedSkin(f.id)
		if not vault.skinAvailable(f.id, skin, vault.state.equippedNft[f.id]) then skin = vault.DEFAULT_SKIN end
	end
	return skin == 1 or skin == 2
end

function animGetPreloadedCharData(ref, group, number, ...)
	if group == 9000 and (number == 0 or number == 1) then
		local ok, on = pcall(vault.lookOn, ref, vault.viewer)
		if ok and on then
			local a = plainPicture(ref, 9010, number, ...)
			if a then return a end
		end
	end
	return plainPicture(ref, group, number, ...)
end

-- select, Versus and victory screens: the side tells who is playing
if type(start) == 'table' and type(start.f_animGet) == 'function' then
	local orig = start.f_animGet
	start.f_animGet = function(ref, side, ...)
		local prev = vault.viewer
		vault.viewer = nil
		if main.cpuSide and main.cpuSide[side] then
			vault.viewer = 'cpu'
		elseif side == 2 and start.p and start.p[1] and start.p[1].t_selected and start.p[1].t_selected[1]
			and start.p[1].t_selected[1].ref == ref then
			vault.viewer = 'mirror'
		end
		local r = { pcall(orig, ref, side, ...) }
		vault.viewer = prev
		if not r[1] then error(r[2], 0) end
		return r[2]
	end
end

-- the win screen's big portrait is made by the engine: just before, tell it which picture the winner needs
-- (a list: the first one the fighter has is used, so other fighters keep their own)
hook.add('game.victory_init', 'arena.look', function()
	local worn = false
	pcall(function()
		for i = 1, 8 do
			if player(i) and win() then
				local f, sk = fighterByName(name()), tonumber(map('arena_skin'))
				if f and f.look and (sk == 1 or sk == 2) then worn = true end
			end
		end
	end)
	pcall(player, 1)
	pcall(modifyMotif, 'victory_screen.p1.spr', worn and '9010, 1, 9000, 1' or '9000, 1')
end)

-- the faces in the select screen's strip are made once by the engine: make them again when the look changes
local lookRows, lookCount = {}, -1
local function refreshCells()
	local rows = main.t_selChars or {}
	if #rows ~= lookCount then
		lookCount, lookRows = #rows, {}
		for row, ch in ipairs(rows) do
			if ch.char_ref ~= nil then
				local ok, nm = pcall(getCharName, ch.char_ref)
				local f = ok and fighterByName(nm) or nil
				if f and f.look then lookRows[#lookRows + 1] = { row = row, ch = ch } end
			end
		end
	end
	for _, r in ipairs(lookRows) do
		local on = vault.lookOn(r.ch.char_ref)
		if r.on ~= on and r.ch.cell_data_ready then
			r.ch.cell_data_ready = false
			if main.f_materializeCharCell(r.row) then
				r.on = on
				start.needUpdateDrawList = true
			end
		end
	end
end

-- ── during matches: apply skins, count results ──
local EXCLUDED = { training = true, watch = true, demo = true, replay = true, brawl = true }   -- brawl pays out in brawl.lua
local match = { prepared = false, awarded = false }

local function sideOf(i)
	local ok, s = pcall(teamSide)
	return ok and s or ((i % 2 == 1) and 1 or 2)
end

local function eachPlayer(fn)
	for i = 1, 8 do
		if player(i) then fn(i) end
	end
	player(1)
end

local function prepareMatch()
	vault.badgeFrames = 0
	-- people wear the look equipped in the Vault; CPU fighters wear the QuantumAI Edition.
	-- Online, nothing is set from Lua (a value set outside the fighters' own code can be lost when
	-- rollback rewinds a frame on one machine only), so everyone fights in the plain look there.
	local okn, online = pcall(netPlay)
	if okn and online then return end
	local human = {}
	eachPlayer(function(i)
		local ok, ai = pcall(aiLevel)
		if ok and ai == 0 then human[i] = true end
	end)
	local looks = {}
	eachPlayer(function(i)
		mapSet('arena_finko', 0)
		mapSet('arena_parries', 0)
		local skin, nft = vault.DEFAULT_SKIN, nil
		local okn, nm = pcall(name)
		local f = okn and fighterByName(nm) or nil
		if human[i] and f then
			skin = vault.equippedSkin(f.id)
			nft = vault.state.equippedNft[f.id]
			if not vault.skinAvailable(f.id, skin, nft) then skin = vault.DEFAULT_SKIN end   -- wallet unlinked / NFT sold
		end
		looks[i] = { skin = skin, nft = nft, name = okn and nm or '', side = sideOf(i) }
	end)
	-- mirror match: the same fighter in the same look on both sides -> the second side switches
	for i, a in pairs(looks) do
		if a.side == 2 then
			for j, b in pairs(looks) do
				if b.side == 1 and b.name == a.name and b.skin == a.skin then
					a.skin = (a.skin == 2 or a.skin == 7) and 1 or 2
				end
			end
		end
	end
	eachPlayer(function(i)
		local l = looks[i]
		if not l then return end
		if l.skin == 7 then   -- the NFT's colours, read by the fighter's "skin 7" state
			local n = importedById(vault.wallet(true), l.nft)
			for k, v in pairs(nftTint(n or {})) do mapSet('arena_' .. k, v) end
		end
		mapSet('arena_skin', l.skin)
	end)
end

local function settleMatch()
	if EXCLUDED[gameMode()] then return end
	local okn, online = pcall(netPlay)
	if okn and online then return end   -- online matches don't pay credits (each machine would count P1's result)
	player(1)
	local ok, ai = pcall(aiLevel)
	if not ok or ai ~= 0 then return end   -- P1 side is not a person
	local R, s = vault.REWARDS, vault.state.stats
	local won = win()
	local perfect = won and winPerfect()
	local fin, parries = 0, 0
	eachPlayer(function(i)
		if sideOf(i) == 1 then
			local okf, v = pcall(map, 'arena_finko'); if okf and (tonumber(v) or 0) > 0 then fin = 1 end
			local okp, p = pcall(map, 'arena_parries'); if okp then parries = parries + (tonumber(p) or 0) end
		end
	end)
	local total, parts = R.match, {}
	s.matches = s.matches + 1
	if won then total = total + R.win; s.wins = s.wins + 1; parts[#parts + 1] = 'win' end
	if perfect then total = total + R.perfect; s.perfects = s.perfects + 1; parts[#parts + 1] = 'perfect' end
	if won and fin > 0 then total = total + R.finisher; s.finishers = s.finishers + 1; parts[#parts + 1] = 'finisher KO' end
	if parries > 0 then
		total = total + math.min(R.parryCap, parries * R.parry); s.parries = s.parries + parries
		parts[#parts + 1] = parries .. ' parr' .. (parries == 1 and 'y' or 'ies')
	end
	vault.award(total, #parts > 0 and table.concat(parts, ', ') or 'match played')
end

-- ── badges: shown in the fight, on the select and Versus screens, and in the Vault ──
-- The Divine Edition gets a labelled badge (the QuantumAI Edition is everyone's default). Text only.
vault.BADGES = {
	[2] = { 'DIVINE EDITION', 255, 205, 70 },
}
local bd = {}
local function badgeInit()
	if bd.ready ~= nil then return bd.ready end
	local ok, f = pcall(fontNew, 'Cinzel_Black.def', -1)
	if not ok or not f then bd.ready = false return false end
	local function mk(al)
		local ti = textImgNew()
		textImgSetFont(ti, f)
		textImgSetLocalcoord(ti, arena.W or 427, 240)
		textImgSetAlign(ti, al)
		return ti
	end
	bd.l, bd.r, bd.c = mk(1), mk(-1), mk(0)
	bd.ready = true
	return true
end

local function drawBadge(skin, x, y, align, alpha, label)
	local b = vault.BADGES[skin]
	if not b or not badgeInit() then return end
	local ti = align < 0 and bd.r or (align > 0 and bd.l or bd.c)
	local a = math.floor(255 * (alpha or 1))
	textImgSetText(ti, '[ ' .. (label or b[1]) .. ' ]')
	textImgSetScale(ti, .34, .34)
	textImgSetColor(ti, 8, 10, 18, a)
	for _, o in ipairs({ { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 } }) do
		textImgSetPos(ti, x + o[1] * .7, y + o[2] * .7)
		textImgDraw(ti)
	end
	textImgSetPos(ti, x, y)
	textImgSetColor(ti, b[2], b[3], b[4], a)
	textImgDraw(ti)
end

-- the holder tier of the linked wallet, if any
local function walletTierSkin()
	local w = vault.wallet()
	if w and w.linked and type(w.tier) == 'table' then return tonumber(w.tier.skin) end
end

-- the skin this fighter would wear right now (only skins that have a badge)
local function badgeSkinFor(name)
	local f = fighterByName(name)
	if not f then return 0 end
	local sk = vault.equippedSkin(f.id)
	if vault.BADGES[sk] and vault.skinAvailable(f.id, sk) then return sk end
	return 0
end

-- select screen and Versus screen (called from arena.lua while those screens are up)
function vault.drawScreenBadges(tag)
	local W = arena.W or 427
	if tag == 'select' then
		pcall(refreshCells)
		local sk = walletTierSkin()
		if sk then drawBadge(sk, W - 8, 10, -1, 1) end
	elseif tag == 'versus' then
		local okm, mode = pcall(gameMode)
		for side = 1, 2 do
			if side == 1 or (okm and mode == 'versus') then
				local ps = start and start.p and start.p[side]
				local sel = ps and ps.t_selected and ps.t_selected[1]
				if sel and sel.ref ~= nil then
					local okn, nm = pcall(getCharName, sel.ref)
					local sk = okn and badgeSkinFor(nm) or 0
					if sk > 0 then drawBadge(sk, side == 1 and 8 or (W - 8), 226, side == 1 and 1 or -1, 1) end
				end
			end
		end
	end
end

-- in the fight: a badge under each life bar for the first seconds
vault.badgeFrames = 9999
hook.add('loop', 'arena.badges', function()
	pcall(function()
		vault.badgeFrames = vault.badgeFrames + 1
		if vault.badgeFrames > 420 then return end
		local W = arena.W or 427
		local a = math.min(1, (420 - vault.badgeFrames) / 60)
		for i = 1, 8 do
			if player(i) then
				local ok, sk = pcall(map, 'arena_skin')
				sk = ok and tonumber(sk) or 0
				if vault.BADGES[sk] then
					local side = sideOf(i)
					drawBadge(sk, side == 1 and 8 or (W - 8), 58, side == 1 and 1 or -1, a)
				end
			end
		end
		player(1)
	end)
	pcall(player, 1)
end)

hook.add('loop', 'arena.vault', function()
	local ok, err = pcall(function()
		local rs, rn = roundState(), roundNo()
		if rs <= 1 and rn <= 1 then
			-- round state 0 always prepares: a match left during its intro (skipping the title demo) must not
			-- leave this flag set and the next match without its looks
			if rs == 0 or not match.prepared then
				prepareMatch()
				match.prepared, match.awarded = true, false
			end
		elseif rs == 2 then
			match.prepared = false
		end
		if not match.awarded and matchOver() then
			match.awarded = true
			settleMatch()
		end
	end)
end)

-- ── the Vault screen ──
local function commas(n)
	local s = tostring(math.floor(tonumber(n) or 0))
	local out = s:reverse():gsub('(%d%d%d)', '%1,'):reverse()
	return (out:gsub('^,', ''))
end

local function fmtQAI(w)
	if not w or not w.linked then return '' end
	if w.qai == '' then return '…' end
	return w.qai .. ' QAI'
end

local function vaultItems(fi)
	local f = vault.FIGHTERS[fi]
	local w = vault.wallet(true)
	local eq, eqNft = vault.equippedSkin(f.id), vault.state.equippedNft[f.id]
	local t = {}
	local function row(r) t[#t + 1] = r end
	row({ itemname = 'fighter', displayname = 'Fighter', vardisplay = '< ' .. f.name .. ' >' })
	row({ plain = true, itemname = 'skin0', displayname = 'Plain', vardisplay = (eq == 0) and 'Equipped' or 'Owned', skin = 0, cost = 0 })
	for _, sk in ipairs(vault.SKINS) do
		local have = vault.skinAvailable(f.id, sk.id)
		local status
		if eq == sk.id and have then status = 'Equipped'
		elseif have then status = (sk.id == 2 and not vault.owned(f.id, 2)) and 'Holder' or 'Owned'
		else status = sk.cost .. ' credits' end
		row({ plain = true, itemname = 'skin' .. sk.id, displayname = sk.name, vardisplay = status, skin = sk.id, cost = sk.cost })
	end
	if w then
		for _, n in ipairs(w.imported or {}) do
			local status = (eq == 7 and eqNft == n.id and n.owned) and 'Equipped' or (n.owned and 'Your NFT' or 'Not in wallet')
			local label = #n.name > 22 and (n.name:sub(1, 20) .. '...') or n.name
			row({ plain = true, itemname = 'nft', displayname = label, vardisplay = status, skin = 7, nft = n, wallet = 'nft', ok = n.owned })
		end
		local wl
		if w.busy ~= '' then wl = 'Reading…'
		elseif w.linked then wl = fmtQAI(w) .. (w.tier and (' · ' .. w.tier.name) or '')
		elseif w.eth ~= '' then wl = 'Ethereum linked'
		else wl = 'Link' end
		row({ plain = true, itemname = 'wallet', displayname = 'Wallet & NFTs', vardisplay = wl })
		if w.linked or w.eth ~= '' then
			row({ itemname = 'walletrefresh', displayname = 'Refresh Wallet', vardisplay = '' })
		end
	end
	row({ itemname = 'record', displayname = 'Your Record', vardisplay = '' })
	row({ itemname = 'about', displayname = 'About Editions & Credits', vardisplay = '' })
	row({ itemname = 'back', displayname = 'Back', vardisplay = '' })
	return t
end

local function message(title, lines) return arena.neon.message(title, lines) end

-- the picture of a player's NFT, shown beside its row
local emblems = {}
local function drawEmblem(n)
	if not n or not n.sff or n.sff == '' then return end
	local e = emblems[n.sff]
	if e == nil then
		local ok, sff = pcall(sffNew, n.sff)
		e = false
		if ok and sff then
			e = animNew(sff, '0,0, 0,0, -1')
			animSetScale(e, .34, .34)
		end
		emblems[n.sff] = e
	end
	if e then
		animSetPos(e, 222, 50)   -- anims: 320x240 frame centred on the screen
		animUpdate(e)
		animDraw(e)
	end
end

-- the fighter in the look the cursor is on, beside the list
local previews = {}
local function drawPreview(f, skin)
	local key = f.id .. ((f.look and (skin == 1 or skin == 2)) and ':edition' or '')
	local e = previews[key]
	if e == nil then
		for _, ch in ipairs(main.t_selChars or {}) do
			local ok, nm = pcall(getCharName, ch.char_ref)
			if ok and fighterByName(nm) == f then
				local a = plainPicture(ch.char_ref, key == f.id and 9000 or 9010, 1)
				if a then
					local k = 1.05 * (ch.portraitscale or 1) * 320 / (ch.localcoord or 320)
					animSetScale(a, k, k)
					e = a
				end
				break
			end
		end
		if e == nil then return end   -- still loading: try again on the next frame
		previews[key] = e
	end
	animSetPos(e, 224.5, 44)   -- on the card beside the list (anims: 320x240 frame centred on the screen)
	animUpdate(e)
	animDraw(e)
end

local function openWallet(frag)
	if not HAS_WALLET then
		message('WALLET', { 'Linking a wallet needs the Arena engine build (patch 0004).' })
		return
	end
	local url, err = arenaWalletOpen(true)
	if url == '' then
		message('WALLET', { 'The wallet page could not start:', tostring(err) })
		return
	end
	local w = vault.wallet(true)
	message('WALLET & NFTs', {
		'The wallet page has opened in your web browser.',
		'',
		'There you can link your Cardano or Ethereum wallet and turn your',
		'own NFTs into fighter skins. A wallet that holds a $QAI holder',
		'tier unlocks the Divine Edition for every fighter' .. ((w and w.network ~= 'mainnet') and (' (' .. w.network .. ' testnet).') or '.'),
		'',
		'If nothing opened, type this address into your browser',
		'(it only works while the game is open):',
		url,
		'',
		'Come back here when you are done: changes appear right away.',
	})
	vault.wallet(true)
end

local CARD = { x = 270, y = 41, w = 142, h = 167 }
-- how the list is set out (arena.lua draws it): on the left, the fighter on a card beside it
local function page(row)
	local hints = { { 'ud', 'Navigate' }, { 'ok', row and row.skin and 'Equip or unlock' or 'Select' } }
	if row and row.itemname == 'fighter' then hints[2] = { 'lr', 'Next fighter' } end
	hints[#hints + 1] = { 'back', 'Back' }
	return { neon = { title = 'THE VAULT', sub = vault.state.credits .. ' QAI Credits', x = 14, w = 236, hints = hints,
		before = function(N) N.tex(row and row.skin == 2 and 'bg_p2' or 'bg_p1', CARD.x, CARD.y, CARD.w, CARD.h) end } }
end

function vault.screen()
	vault.load()
	local fi, item, cursorPosY, moveTxt = 1, 1, 1, 0
	local t = vaultItems(fi)
	local title = motif.option_info.title.TextSpriteData
	local oldTitle = motif.option_info.title.text
	local seenVersion = -1
	bgReset(motif.optionbgdef.BGDef)
	fadeInInit(motif.option_info.fadein.FadeData)
	resetKey(); esc(false)
	local done = motif.option_info.menu.done.key
	local snd = function(s) sndPlay(motif.Snd, s[1], s[2]) end
	while true do
		-- the wallet page works in the background: pick up its changes
		local w = vault.wallet()
		if w and w.version ~= seenVersion then
			seenVersion = w.version
			local keep = t[item] and t[item].itemname
			t = vaultItems(fi)
			if item > #t then item = #t end
			if keep and t[item].itemname ~= keep then
				for i, r in ipairs(t) do if r.itemname == keep then item = i break end end
			end
		end
		local bg = motif.optionbgdef
		clearColor(bg.bgclearcolor[1], bg.bgclearcolor[2], bg.bgclearcolor[3])
		main.f_menuCommonDraw(t, item, cursorPosY, moveTxt, motif.option_info, bg, true, page(t[item]))
		if t[item] and t[item].nft then drawEmblem(t[item].nft)
		elseif t[item] and t[item].skin then pcall(drawPreview, vault.FIGHTERS[fi], t[item].skin)
		else pcall(drawPreview, vault.FIGHTERS[fi], vault.equippedSkin(vault.FIGHTERS[fi].id)) end
		do      -- the card's name bar and frame, over the picture
			local N, f = arena.neon, vault.FIGHTERS[fi]
			local gold = t[item] and t[item].skin == 2
			N.tex(gold and 'name_p2' or 'name_p1', CARD.x, CARD.y + CARD.h - 17, CARD.w, 17)
			N.say(f.name:upper(), CARD.x + CARD.w / 2, CARD.y + CARD.h - 5.4, 9.2, { font = 'title', align = 0, c = { 236, 242, 247 }, max = CARD.w - 12 })
			N.frame(CARD.x, CARD.y, CARD.w, CARD.h, gold and 'p2' or 'p1')
		end
		if t[item] and t[item].skin and vault.BADGES[t[item].skin] then drawBadge(t[item].skin, CARD.x + CARD.w / 2, CARD.y + 12, 0, 1) end
		local wsk = walletTierSkin()
		if wsk then drawBadge(wsk, (arena.W or 427) - 8, 12, -1, 1) end
		if arena.tick then arena.tick() else arena.drawToast() end
		refresh()
		cursorPosY, moveTxt, item = main.f_menuCommonCalc(t, item, cursorPosY, moveTxt, motif.option_info, motif.option_info.cursor)
		local it = t[item]
		local left = it.itemname == 'fighter' and getInput(-1, {'L'})      -- read once: a second look at the same press sees nothing
		if esc() or getInput(-1, motif.option_info.menu.cancel.key) or (it.itemname == 'back' and getInput(-1, done)) then
			esc(false)
			snd(motif.option_info.cancel.snd)
			break
		elseif it.itemname == 'fighter' and (left or getInput(-1, {'R'}) or getInput(-1, done)) then
			fi = left and ((fi - 2) % #vault.FIGHTERS + 1) or (fi % #vault.FIGHTERS + 1)
			snd(motif.option_info.cursor.move.snd)
			t = vaultItems(fi)
		elseif getInput(-1, done) then
			local f = vault.FIGHTERS[fi]
			if it.wallet then
				if it.ok then
					vault.state.equipped[f.id] = it.skin
					vault.state.equippedNft[f.id] = it.nft and it.nft.id or nil
					vault.save()
					snd(motif.option_info.cursor.done.snd)
				elseif it.wallet == 'tier' then
					local w = vault.wallet(true)
					message('$QAI HOLDER SKIN', {
						string.format('%s: hold at least %s QAI in your linked', it.tier.name, commas(it.tier.min_qai)),
						'Cardano wallet to unlock it for every fighter.',
						'',
						(w and w.linked) and string.format('Your linked wallet holds %s.', fmtQAI(w)) or 'Link a wallet from "Wallet & NFTs".',
					})
				elseif it.wallet == 'edition' then
					openWallet('shop')
				else
					message('NOT IN WALLET', {
						'This NFT was not found in your linked wallet the last',
						'time it was read. Link the wallet that holds it, or',
						'choose "Refresh Wallet".',
					})
				end
				t = vaultItems(fi)
			elseif it.skin ~= nil then
				if vault.skinAvailable(f.id, it.skin) then
					vault.state.equipped[f.id] = it.skin
					vault.save()
					snd(motif.option_info.cursor.done.snd)
				elseif vault.state.credits >= it.cost then
					vault.state.credits = vault.state.credits - it.cost
					vault.state.owned[f.id .. ':' .. it.skin] = true
					vault.state.equipped[f.id] = it.skin
					vault.save()
					snd(motif.option_info.cursor.done.snd)
					notify(string.format('Unlocked %s %s', f.name, it.displayname))
				else
					message('NOT ENOUGH CREDITS', {
						string.format('%s costs %d QAI Credits. You have %d.', it.displayname, it.cost, vault.state.credits),
						'',
						'Earn credits by playing:',
						string.format('  match %d · win +%d · perfect +%d · Finisher KO +%d', vault.REWARDS.match, vault.REWARDS.win, vault.REWARDS.perfect, vault.REWARDS.finisher),
						string.format('  parry +%d each · story chapter +%d', vault.REWARDS.parry, vault.REWARDS.chapter),
					})
				end
				t = vaultItems(fi)
			elseif it.itemname == 'wallet' then
				openWallet('')
				t = vaultItems(fi)
			elseif it.itemname == 'walletrefresh' then
				if HAS_WALLET then arenaWalletRefresh() end
				snd(motif.option_info.cursor.done.snd)
				t = vaultItems(fi)
			elseif it.itemname == 'record' then
				local s = vault.state.stats
				local cleared = 0
				for k in pairs(vault.state.tower) do if tostring(k):match('^s_') then cleared = cleared + 1 end end
				message('YOUR RECORD', {
					string.format('Matches %d  ·  Wins %d  ·  Perfects %d', s.matches, s.wins, s.perfects),
					string.format('Finisher KOs %d  ·  Parries %d', s.finishers, s.parries),
					string.format('Story chapters cleared %d / %d%s', cleared, vault.CHAPTERS, vault.state.tower.champion and '  ·  TOWER CHAMPION' or ''),
					(vault.state.bossrush and vault.state.bossrush.best) and string.format('Boss Rush best time %d:%02d  ·  HOST OF HEAVEN',
						math.floor(vault.state.bossrush.best / 60), vault.state.bossrush.best % 60) or 'Boss Rush not cleared yet',
					'',
					string.format('QAI Credits earned %d  ·  balance %d', s.earned or 0, vault.state.credits),
				})
			elseif it.itemname == 'about' then
				message('EDITIONS & QAI CREDITS', {
					'QuantumAI Edition: a blue power-up aura the whole match (free).',
					string.format('Divine Edition: a gold power-up aura, %d credits per fighter,', vault.SKINS[2].cost),
					'or free for every fighter with a linked $QAI holder wallet.',
					'Shoshana also has her own look in both editions; Plain keeps the original.',
					'Your own NFTs: import them from "Wallet & NFTs".',
					'',
					'QAI Credits are earned by playing and saved on this computer.',
					'They are not tokens, have no cash value and are not on-chain.',
				})
			end
		end
	end
	textImgSetText(title, oldTitle or '')
	bgReset(motif[main.background].BGDef)
	fadeInInit(motif[main.group].fadein.FadeData)
end

-- ── Story helpers (data/arena/tower.lua) ──
function vault.storyPanel(title, lines)
	return message(title, lines)
end

vault.CHAPTERS = 37          -- data/arena/story.lua
-- progress is kept by the chapter's own id ('s_field' ...), so chapters can be added in between later without moving anybody
-- back ('ch1' ... was the first Story Tower)
function vault.chapterCleared(n, name, id)
	n = '_' .. tostring(id or n)
	vault.load()
	if not vault.state.tower['s' .. n] then
		vault.state.tower['s' .. n] = true
		vault.award(vault.REWARDS.chapter, 'Story: ' .. name)
	end
end

function vault.towerConquered()
	vault.load()
	if not vault.state.tower.told then
		vault.state.tower.told = true
		vault.state.tower.champion = true
		vault.award(vault.REWARDS.tower, 'The whole story told')
	end
end

-- ── Boss Rush helpers (data/arena/bossrush.lua) ──
local ARCHANGELS = { 'michael', 'gabriel', 'raphael', 'uriel', 'metatron' }

function vault.bossRushBest()
	vault.load()
	local b = vault.state.bossrush
	return b and b.best or nil
end

-- returns firstClear, newBest
function vault.bossRushCleared(secs)
	vault.load()
	local b = vault.state.bossrush or {}
	vault.state.bossrush = b
	local first = not b.cleared
	local newBest = b.best == nil or secs < b.best
	if newBest then b.best = secs end
	b.clears = (b.clears or 0) + 1
	if first then
		b.cleared = true
		for _, id in ipairs(ARCHANGELS) do vault.state.owned[id .. ':2'] = true end
		vault.award(vault.REWARDS.bossrush, 'Boss Rush cleared')   -- award() saves
	else
		vault.save()
	end
	return first, newBest
end

vault.load()
main.t_itemname['vault'] = function(t, item)
	hook.run("main.t_itemname", t, item)
	return vault.screen
end

return vault
