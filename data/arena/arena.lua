--[[ QuantumAI Arena — controls module
Loaded by the engine because data/arena/system.def sets  [Files] module = arena.lua

What it adds on top of Ikemen GO's built-in rebinding screens:
  • A "Controls" item on the title menu that opens the controls screen directly
    and saves to save/config.ini when you leave it (the stock Options menu only
    saves on "Save and Return").
  • Extra rows in Controls:
      Stick + D-pad      both move you, whichever one a direction is bound to (engine patch 0001)
      Button Assist      1-frame input buffer for easier two-button presses
      Opposite dirs      what holding left+right (or up+down) does (SOCD)
      Stick Sensitivity  how far the stick must travel before it counts
      Trigger Sens.      how far LT/RT must be pressed
  • "Reset to Arena Layout" restores the Arena's own keyboard and controller
    bindings instead of the engine's generic ones.
Nothing here touches the network, files outside save/, or other players' input.
]]

local arena = {}
-- the motif is 16:9: localcoord 427x240 (1920x1080 = 4.5 px per unit); Lua screens lay out from this width
arena.W = 427

-- the interface kit (frames, titles, lists, hints): every screen below is drawn with it
do
	local f, err = loadfile('data/arena/neon.lua')
	local ok, n
	if f then ok, n = pcall(f, arena) end
	if ok and type(n) == 'table' and n.ready() then arena.neon = n arenaNeon = n
	else print('neon.lua: ' .. tostring(err or n)) end
end

-- Fighters' small faces (25 units, drawn for a 320-wide screen) fill their cell exactly. Without this they came out a third
-- larger, and in the Brawl Room and Arcade's opponent pick they hid the selection frame and the players' colour bars.
do
	local p = motif and motif.select_info and motif.select_info.portrait
	if p and p.scale and p.scale[1] then
		local k = 27 / 25 * 320 / arena.W
		p.scale = { p.scale[1] * k, p.scale[2] * k }
	end
end

-- ── The Arena layout ───────────────────────────────────────────────────────
-- Button roles (characters' CMD files): x/y/z = light/medium/heavy punch,
-- a/b/c = light/medium/heavy kick, d = throw, s = start, m = pause menu.
-- w = Special (Modern controls: one-button specials; Throw + Special = tag switch).
local NOKEY = 'Not used'
arena.keys = {
	[1] = { up = 'w', down = 's', left = 'a', right = 'd',
	        x = 'u', y = 'i', z = 'o', a = 'j', b = 'k', c = 'l',
	        d = 'SPACE', start = 'RETURN', w = 'p', menu = NOKEY },
	[2] = { up = 'UP', down = 'DOWN', left = 'LEFT', right = 'RIGHT',
	        x = 'KP_7', y = 'KP_8', z = 'KP_9', a = 'KP_4', b = 'KP_5', c = 'KP_6',
	        d = 'KP_0', start = 'KP_ENTER', w = 'KP_PLUS', menu = NOKEY },
}
-- Every controller gets the same fight-pad layout (Street Fighter convention on an
-- Xbox-style pad: punches on the top row + RB, kicks on the bottom row + RT).
arena.pad = { up = 'DP_U', down = 'DP_D', left = 'DP_L', right = 'DP_R',
              x = 'X', y = 'Y', z = 'RB', a = 'A', b = 'B', c = 'RT',
              d = 'LB', start = 'START', w = 'LT', menu = 'BACK' }

local FIELDS = { 'up', 'down', 'left', 'right', 'a', 'b', 'c', 'x', 'y', 'z', 'start', 'd', 'w', 'menu' }

local function applyLayout()
	for i = 1, gameOption('Config.Players') do
		local k = arena.keys[i]
		modifyGameOption('Keys_P' .. i .. '.Joystick', -1)
		modifyGameOption('Keys_P' .. i .. '.GUID', '')
		for _, f in ipairs(FIELDS) do
			modifyGameOption('Keys_P' .. i .. '.' .. f, k and k[f] or NOKEY)
		end
		modifyGameOption('Joystick_P' .. i .. '.Joystick', i - 1)
		modifyGameOption('Joystick_P' .. i .. '.GUID', '')
		for _, f in ipairs(FIELDS) do
			modifyGameOption('Joystick_P' .. i .. '.' .. f, arena.pad[f])
		end
	end
	modifyGameOption('Input.StickAndDpad', true)
	modifyGameOption('Input.ButtonAssist', true)
	modifyGameOption('Input.SOCDResolution', 4)
	modifyGameOption('Input.ControllerStickSensitivity', 0.5)
	modifyGameOption('Input.XinputTriggerSensitivity', 0.5)
	resetRemapInput()
	-- refresh the values shown in the Controls rows (Stick + D-pad etc.)
	for _, v in ipairs(options.t_vardisplayPointers or {}) do
		v.vardisplay = options.f_vardisplay(v.itemname)
	end
end
arena.applyLayout = applyLayout

-- One-time upgrade: earlier versions left the Special button (w) unbound.
-- Give it the Arena default unless that key is already taken.
do
	local changedCfg = false
	for i = 1, 2 do
		for _, set in ipairs({ { 'Keys_P' .. i, arena.keys[i] }, { 'Joystick_P' .. i, arena.pad } }) do
			local sec, layout = set[1], set[2]
			local okGet, cur = pcall(gameOption, sec .. '.w')
			if okGet and (cur == nil or cur == '' or cur == NOKEY) and layout and layout.w ~= NOKEY then
				local taken = false
				for _, f in ipairs(FIELDS) do
					if f ~= 'w' and gameOption(sec .. '.' .. f) == layout.w then taken = true end
				end
				if not taken then
					modifyGameOption(sec .. '.w', layout.w); changedCfg = true
				end
			end
		end
	end
	if changedCfg then
		resetRemapInput()
		pcall(options.f_saveCfg, false)
	end
end

-- "Reset to Arena Layout" (the stock "Default" row) uses our layout.
options.f_keyDefault = applyLayout

-- ── Extra rows in the Controls menu ────────────────────────────────────────
local function changed(t, item, name)
	t.items[item].vardisplay = options.t_vardisplay[name]()
	options.modified = true
end
local function addSubtract()
	if getInput(-1, motif.option_info.menu.add.key) then return 1 end
	if getInput(-1, motif.option_info.menu.subtract.key) then return -1 end
	if getInput(-1, motif.option_info.menu.done.key) then return 1 end
	return 0
end
local function moveSnd()
	sndPlay(motif.Snd, motif.option_info.cursor.move.snd[1], motif.option_info.cursor.move.snd[2])
end

local function boolRow(name, opt)
	options.t_itemname[name] = function(t, item)
		if addSubtract() ~= 0 then
			moveSnd()
			modifyGameOption(opt, not gameOption(opt))
			changed(t, item, name)
		end
		return true
	end
	options.t_vardisplay[name] = function()
		return options.f_boolDisplay(gameOption(opt))
	end
end
boolRow('stickanddpad', 'Input.StickAndDpad')
boolRow('buttonassist', 'Input.ButtonAssist')

local SOCD = { [0] = 'Both count', [1] = 'Last pressed', [2] = 'Fwd/Up wins', [3] = 'First pressed', [4] = 'Cancel out' }
options.t_itemname['socd'] = function(t, item)
	local d = addSubtract()
	if d ~= 0 then
		moveSnd()
		modifyGameOption('Input.SOCDResolution', (gameOption('Input.SOCDResolution') + d) % 5)
		changed(t, item, 'socd')
	end
	return true
end
options.t_vardisplay['socd'] = function()
	return SOCD[gameOption('Input.SOCDResolution')] or tostring(gameOption('Input.SOCDResolution'))
end

local function sensRow(name, opt)
	options.t_itemname[name] = function(t, item)
		local d = addSubtract()
		if d ~= 0 then
			moveSnd()
			local v = gameOption(opt) + d * 0.05
			if v > 0.95 then v = 0.95 elseif v < 0.1 then v = 0.1 end
			modifyGameOption(opt, options.f_precision(v, '%.2f'))
			changed(t, item, name)
		end
		return true
	end
	options.t_vardisplay[name] = function()
		return string.format('%d%%', math.floor(gameOption(opt) * 100 + 0.5))
	end
end
sensRow('sticksens', 'Input.ControllerStickSensitivity')
sensRow('triggersens', 'Input.XinputTriggerSensitivity')

-- ── Controller auto-detection (needs engine patch 0002) ────────────────────
-- Xbox, PlayStation and Nintendo controllers, over USB or Bluetooth, are told
-- apart with getJoystickInfo(). When a controller of a different family than
-- last time shows up for a player, that player gets the family's profile:
--   • bindings by button POSITION (same fight-pad layout on every pad)
--   • the family's button names in the Controllers screen (Cross / Circle …)
--   • light bar in the player's colour (DualShock 4 / DualSense) and the
--     player number on the controller's player LEDs
--   • rumble on when the pad has motors (off for arcade sticks)
-- Plugging the SAME family back in keeps that player's custom bindings.
-- Profiles are remembered per player in save/arena-controllers.lua.

local STATE_FILE = 'save/arena-controllers.lua'
local HAS_DETECT = type(getJoystickInfo) == 'function' -- false on an unpatched engine

local COMMON_LABELS = {
	DP_U = 'D-pad Up', DP_D = 'D-pad Down', DP_L = 'D-pad Left', DP_R = 'D-pad Right',
	['LS_Y-'] = 'Stick Up', ['LS_Y+'] = 'Stick Down', ['LS_X-'] = 'Stick Left', ['LS_X+'] = 'Stick Right',
	['RS_Y-'] = 'R-Stick Up', ['RS_Y+'] = 'R-Stick Down', ['RS_X-'] = 'R-Stick Left', ['RS_X+'] = 'R-Stick Right',
}
arena.profiles = {
	xbox = { title = 'Xbox', rumble = true,
		labels = { A = 'A', B = 'B', X = 'X', Y = 'Y', LB = 'LB', RB = 'RB', LT = 'LT', RT = 'RT',
		           BACK = 'View', START = 'Menu', LS = 'LS', RS = 'RS', HOME = 'Xbox' } },
	playstation = { title = 'PlayStation', rumble = true,
		labels = { A = 'Cross', B = 'Circle', X = 'Square', Y = 'Triangle', LB = 'L1', RB = 'R1', LT = 'L2', RT = 'R2',
		           BACK = 'Create', START = 'Options', LS = 'L3', RS = 'R3', HOME = 'PS' } },
	nintendo = { title = 'Nintendo', rumble = true,
		-- SDL is told to report Nintendo pads by position, so the south button (labelled B) is "A"
		labels = { A = 'B', B = 'A', X = 'Y', Y = 'X', LB = 'L', RB = 'R', LT = 'ZL', RT = 'ZR',
		           BACK = 'Minus', START = 'Plus', LS = 'L-Stick', RS = 'R-Stick', HOME = 'Home' } },
	generic = { title = 'Generic', rumble = true,
		labels = { A = 'A', B = 'B', X = 'X', Y = 'Y', LB = 'LB', RB = 'RB', LT = 'LT', RT = 'RT',
		           BACK = 'Back', START = 'Start', LS = 'LS', RS = 'RS', HOME = 'Home' } },
}
-- per-model tweaks of the family names
local MODEL = {
	xbox360 = { family = 'xbox', model = 'Xbox 360 Controller', labels = { BACK = 'Back', START = 'Start' } },
	xboxone = { family = 'xbox', model = 'Xbox Controller' },
	ps3     = { family = 'playstation', model = 'DualShock 3', labels = { BACK = 'Select', START = 'Start' } },
	ps4     = { family = 'playstation', model = 'DualShock 4', labels = { BACK = 'Share' } },
	ps5     = { family = 'playstation', model = 'DualSense' },
	switch  = { family = 'nintendo', model = 'Switch Controller' },
	generic = { family = 'generic' },
}
-- arcade sticks and hitboxes report as Xbox/PlayStation pads; spot them by name
local STICK_NAMES = { 'fight ?stick', 'fighting ?stick', 'fighting ?edge', 'arcade', 'hit ?box', 'snack ?box', 'qanba', 'victrix', 'panthera',
	'kitsune', 'mixbox', 'flatbox', 'crossup', 'real arcade pro', 'rap[ %d]', 'te2', 'te%-s', 'obsidian', 'p5 ?hori' }
arena.ledColors = { {0, 150, 255}, {255, 190, 40}, {60, 220, 120}, {190, 90, 255} }

local state = { auto = true, players = {}, names = 'auto' }
do
	local f = loadfile and loadfile(STATE_FILE)
	if f then
		local ok, t = pcall(f)
		if ok and type(t) == 'table' then
			state.auto = (t.auto ~= false)
			state.players = type(t.players) == 'table' and t.players or {}
			state.names = type(t.names) == 'string' and t.names or 'auto'
		end
	end
end
local function saveState()
	local lines = { 'return {', '\tauto = ' .. tostring(state.auto) .. ',', string.format('\tnames = %q,', state.names), '\tplayers = {' }
	for p = 1, 4 do
		if state.players[p] then lines[#lines + 1] = string.format('\t\t[%d] = %q,', p, state.players[p]) end
	end
	lines[#lines + 1] = '\t},'
	lines[#lines + 1] = '}'
	pcall(main.f_fileWrite, STATE_FILE, table.concat(lines, '\n') .. '\n')
end

-- Describe a connected controller: family, model name, stick?, merged labels
function arena.describe(info)
	local m = MODEL[info.kind] or MODEL.generic
	local fam = m.family
	local name = (info.name or ''):lower()
	local stick = false
	for _, pat in ipairs(STICK_NAMES) do
		if name:find(pat) then stick = true break end
	end
	local model = m.model or info.name or 'Controller'
	if info.kind == 'ps5' and info.product == 0x0df2 then model = 'DualSense Edge' end
	if info.kind == 'switch' and name:find('joy%-con') then model = 'Joy-Con' end
	if stick then model = info.name ~= '' and info.name or 'Arcade Stick' end
	local labels = {}
	for k, v in pairs(COMMON_LABELS) do labels[k] = v end
	for k, v in pairs(arena.profiles[fam].labels) do labels[k] = v end
	for k, v in pairs(m.labels or {}) do labels[k] = v end
	return { family = fam, stick = stick, model = model, labels = labels,
	         connection = info.connection, battery = info.battery, info = info }
end

-- player number (1-4) whose controller config uses joystick slot s (0-based)
local function playerForSlot(s)
	for p = 1, gameOption('Config.Players') do
		if gameOption('Joystick_P' .. p .. '.Joystick') == s then return p end
	end
	return nil
end
local function slotForPlayer(p)
	return gameOption('Joystick_P' .. p .. '.Joystick')
end

arena.connected = {} -- [player] = describe() result, nil when nothing connected
local seen = {}      -- [slot] = instance id last handled
local toast = { text = nil, timer = 0, queue = {} }

local function applyProfile(p, d)
	for _, f in ipairs(FIELDS) do
		modifyGameOption('Joystick_P' .. p .. '.' .. f, arena.pad[f])
	end
	modifyGameOption('Joystick_P' .. p .. '.RumbleOn', (arena.profiles[d.family].rumble and d.info.rumble and not d.stick) and true or false)
	modifyGameOption('Input.StickAndDpad', true) -- sticks with a LS/DP switch work in either mode
	options.f_setKeyConfig('Joystick') -- apply to the live input, not just the config file
	resetRemapInput()
end

-- RumbleOn is only read at start-up by the engine; push changes through right away
local function syncRumble()
	if type(setJoystickRumbleOn) ~= 'function' then return end
	for p = 1, gameOption('Config.Players') do
		setJoystickRumbleOn(p, gameOption('Joystick_P' .. p .. '.RumbleOn') and true or false)
	end
end

local function connectionText(d)
	if d.connection == 'bluetooth' then return 'Bluetooth' elseif d.connection == 'usb' then return 'USB' end
	return nil
end

function arena.pollControllers()
	if not HAS_DETECT then return end
	local changed, moved = false, false
	local seated = arena.seats and arena.seats.active      -- a two-player mode has given out the devices (seats.lua)
	for s = 0, 3 do
		local info = getJoystickInfo(s)
		local p = playerForSlot(s)
		if (info and info.instance) ~= seen[s] then moved = true end
		if info ~= nil and p == nil and not seated then
			-- a controller on a slot no player uses (e.g. it connected after another
			-- device took the first slot): give it to the first player without one
			for q = 1, gameOption('Config.Players') do
				local qs = slotForPlayer(q)
				if qs == nil or qs < 0 or getJoystickInfo(qs) == nil then
					modifyGameOption('Joystick_P' .. q .. '.Joystick', s)
					options.f_setKeyConfig('Joystick')
					resetRemapInput()
					changed = true
					p = q
					break
				end
			end
		end
		if info == nil then
			if seen[s] ~= nil and p then arena.connected[p] = nil end
			seen[s] = nil
		elseif seen[s] ~= info.instance then
			seen[s] = info.instance
			if p then
				local d = arena.describe(info)
				arena.connected[p] = d
				-- player colour on the light bar, player number on the LEDs
				local c = arena.ledColors[p] or arena.ledColors[1]
				setJoystickLED(s, c[1], c[2], c[3])
				setJoystickPlayerIndex(s, p - 1)
				local kind = d.family .. (d.stick and '-stick' or '')
				local how = connectionText(d)
				local msg = string.format('P%d: %s%s connected', p, d.model, how and (' (' .. how .. ')') or '')
				if state.auto and state.players[p] ~= kind then
					applyProfile(p, d)
					state.players[p] = kind
					changed = true
					msg = msg .. ' · ' .. arena.profiles[d.family].title .. (d.stick and ' arcade stick' or '') .. ' layout set'
				end
				table.insert(toast.queue, msg)
			end
		end
	end
	-- one controller connected and it isn't Player 1's: swap so the pad plays as P1
	local only, n = nil, 0
	for s = 0, 3 do
		if getJoystickInfo(s) ~= nil then n = n + 1; only = s end
	end
	if n == 1 and not seated then
		local owner = playerForSlot(only)
		if owner ~= nil and owner ~= 1 then
			local s1 = slotForPlayer(1)
			modifyGameOption('Joystick_P1.Joystick', only)
			modifyGameOption('Joystick_P' .. owner .. '.Joystick', s1)
			options.f_setKeyConfig('Joystick')
			resetRemapInput()
			arena.connected[1], arena.connected[owner] = arena.connected[owner], arena.connected[1]
			state.players[1], state.players[owner] = state.players[owner], state.players[1]
			table.insert(toast.queue, 'Controller set to Player 1')
			changed = true
		end
	end
	if changed then
		saveState()
		options.f_saveCfg(false)
	end
	if seated and moved then pcall(arena.seats.refresh) end
	syncRumble()
end

-- seats were given out or handed back: who is connected, whose colour is on the light bar
function arena.padsMoved()
	if not HAS_DETECT then return end
	arena.connected = {}
	for s = 0, 3 do
		local info = getJoystickInfo(s)
		local p = info and playerForSlot(s)
		if p then
			arena.connected[p] = arena.describe(info)
			local c = arena.ledColors[p] or arena.ledColors[1]
			setJoystickLED(s, c[1], c[2], c[3])
			setJoystickPlayerIndex(s, p - 1)
		end
	end
	syncRumble()
end

-- Small notice at the bottom of the screen when a controller connects
local toastFont, toastText
function arena.drawToast()
	if toast.timer <= 0 then
		toast.text = table.remove(toast.queue, 1)
		if toast.text == nil then return end
		toast.timer = 180 -- 3 seconds per notice
	end
	toast.timer = toast.timer - 1
	if toastText == nil then
		local ok, fnt = pcall(fontNew, 'Open_Sans.def', 9)
		if not ok or fnt == nil then return end
		toastFont = fnt
		toastText = textImgNew()
		textImgSetFont(toastText, toastFont)
		textImgSetLocalcoord(toastText, arena.W, 240)
		textImgSetAlign(toastText, 0)
	end
	local a = math.min(255, toast.timer * 8)
	if arena.neon then
		local N = arena.neon
		local w = math.min(arena.W - 20, N.width(toast.text, 7.4) + 26)
		if a > 120 then N.band(arena.W / 2 - w / 2, 207, w, 14) end
		N.say(toast.text, arena.W / 2, 216.6, 7.4, { align = 0, c = N.ICE, a = a / 255, max = w - 14 })
		return
	end
	textImgSetText(toastText, toast.text)
	textImgSetPos(toastText, arena.W / 2, 224)
	textImgSetColor(toastText, 120, 220, 255, a)
	textImgDraw(toastText)
end

local frame = 0
local function tick()
	frame = frame + 1
	if frame % 20 == 0 then arena.pollControllers() end
	if arena.seats then pcall(arena.seats.tick) end
	arena.drawToast()
end
arena.tick = HAS_DETECT and tick or nil
if HAS_DETECT then
	hook.add('loop', 'arena.controllers', tick) -- every frame of a match; menus tick from f_menuCommonDraw below
end

-- "Auto-detect Controllers" row
options.t_itemname['autodetect'] = function(t, item)
	if addSubtract() ~= 0 then
		moveSnd()
		state.auto = not state.auto
		saveState()
		if state.auto then
			-- re-check every controller now
			for k in pairs(seen) do seen[k] = nil end
			state.players = {}
			arena.pollControllers()
		end
		t.items[item].vardisplay = options.t_vardisplay['autodetect']()
	end
	return true
end
options.t_vardisplay['autodetect'] = function()
	if not HAS_DETECT then return 'N/A' end
	return options.f_boolDisplay(state.auto)
end

-- "Connected Controllers" row: list what is plugged in
options.t_itemname['detected'] = function(t, item)
	if getInput(-1, motif.option_info.menu.done.key) then
		sndPlay(motif.Snd, motif.option_info.cursor.done.snd[1], motif.option_info.cursor.done.snd[2])
		arena.pollControllers()
		local lines = {}
		for p = 1, gameOption('Config.Players') do
			local d = arena.connected[p]
			if d then
				local parts = { d.model }
				local how = connectionText(d)
				if how then parts[#parts + 1] = how end
				if d.battery ~= '' and d.battery ~= 'wired' then parts[#parts + 1] = 'battery ' .. d.battery end
				parts[#parts + 1] = arena.profiles[d.family].title .. (d.stick and ' stick' or '') .. ' layout'
				lines[#lines + 1] = string.format('P%d: %s', p, table.concat(parts, ' · '))
			else
				lines[#lines + 1] = string.format('P%d: no controller', p)
			end
		end
		if not HAS_DETECT then lines = { 'Controller detection needs the Arena engine build.' } end
		local title = motif.warning_info.title.TextSpriteData
		textImgSetText(title, 'CONNECTED CONTROLLERS')
		main.f_warning(table.concat(lines, '\\n'), motif.option_info, motif.optionbgdef)
		textImgSetText(title, motif.warning_info.title.text or 'WARNING')
	end
	return true
end

-- Show the detected controller's own button names in the Controllers screen
local keyCfgType

-- Button Names: Auto (the player's detected controller) or forced to one family
local NAME_KINDS = { 'auto', 'playstation', 'xbox', 'nintendo' }
local NAME_TITLES = { auto = 'Auto', playstation = 'PlayStation', xbox = 'Xbox', nintendo = 'Nintendo' }
local FAMILY_KIND = { playstation = 'ps5', xbox = 'xboxone', nintendo = 'switch', generic = 'generic' }
local labelCache = {}
local function familyLabels(fam)
	labelCache[fam] = labelCache[fam] or arena.describe({ kind = FAMILY_KIND[fam] or 'generic', name = '' }).labels
	return labelCache[fam]
end
function arena.buttonLabels(pn)
	if state.names ~= 'auto' then return familyLabels(state.names) end
	local d = pn and arena.connected[pn]
	if d then return d.labels end
	-- this player has no controller of their own: if every connected controller is
	-- the same family (one PS4 pad, say), name the buttons after it
	local fam
	for _, c in pairs(arena.connected) do
		if fam == nil then fam = c.family elseif fam ~= c.family then fam = 'generic' break end
	end
	return familyLabels(fam or 'generic')
end
options.t_itemname['buttonnames'] = function(t, item)
	local dv = addSubtract()
	if dv ~= 0 then
		moveSnd()
		local i = 1
		for k, v in ipairs(NAME_KINDS) do if v == state.names then i = k end end
		state.names = NAME_KINDS[(i - 1 + dv) % #NAME_KINDS + 1]
		saveState()
		t.items[item].vardisplay = options.t_vardisplay['buttonnames']()
	end
	return true
end
options.t_vardisplay['buttonnames'] = function()
	return NAME_TITLES[state.names] or 'Auto'
end

-- ── The title menu: metal hexagons ─────────────────────────────────────────
-- The title menu (and its submenus) is a zigzag of metal hexagons from data/arena/menu.sff (tools/neonforge.py: MENU,
-- the numbers below are its order) instead of the engine's text list. Navigation is unchanged: Up/Left = previous,
-- Down/Right = next, any attack button = select.
local HEX = { arcade = 1, menuversus = 2, versus = 3, teamversus = 4, survival = 5, training = 6, watch = 7,
	addfighters = 8, menusettings = 9, controls = 10, options = 11, exit = 12, back = 13,
	storymode = 14, tower = 15, vault = 16, extras = 17, brawl = 18, menunetwork = 19, serverhost = 20, serverjoin = 21,
	bossrush = 22, timeattack = 23, netplayversus = 24, netplayteamcoop = 25, netplaysurvivalcoop = 26 }
local HEX_STEP, HEX_Y, HEX_ZIG = 38, 148, 23
local menuSff, hexAnims
local VERSION = 'v0.1.5-beta'
function arena.drawHexMenu(t, item)
	if menuSff == nil then
		local ok, sff = pcall(sffNew, 'data/arena/menu.sff')
		menuSff = (ok and sff) or false
		hexAnims = {}
	end
	if not menuSff then return false end
	local N = arena.neon
	local n = #t
	local x0 = 160 - (n - 1) * HEX_STEP / 2   -- Lua anims are placed in a 320x240 frame centred on the screen
	for pass = 1, 2 do   -- the others first, the chosen one on top
		for i, it in ipairs(t) do
			local active = (i == item)
			if (pass == 2) == active then
				local x = x0 + (i - 1) * HEX_STEP
				local y = HEX_Y + ((i % 2 == 0) and HEX_ZIG or 0) + (i - 1) * 1.5
				local idx = HEX[it.itemname] or 0
				local key = (active and 52 or 51) * 100 + idx
				if hexAnims[key] == nil then
					hexAnims[key] = animNew(menuSff, (active and 52 or 51) .. ',' .. idx .. ', 0,0, -1')
				end
				local a = hexAnims[key]
				animSetScale(a, 1 / 4.5, 1 / 4.5) animSetPos(a, x, y) animUpdate(a) animDraw(a)
				if idx == 0 and N then   -- an item without its own hexagon (a saved address, say): its name, live
					local lines = N.wrap(string.upper(it.displayname or it.itemname), 34, 6)
					for k, l in ipairs(lines) do
						if k <= 3 then N.say(l, x + (arena.W - 320) / 2, y + 2 + (k - (math.min(3, #lines) + 1) / 2) * 6.4, 6, { align = 0, font = 'bold', c = active and N.GOLD or N.WHITE, max = 36 }) end
					end
				end
			end
		end
	end
	return true
end
-- the foot of the title screen: the game and its version, what it is, the token
function arena.drawTitleFoot()
	local N = arena.neon
	if not N then return end
	N.veil(0, 227, arena.W, 13, .42)
	N.tex('foot_l', 0, 219) N.tex('foot_r', arena.W - 66, 219)
	N.say('QuantumAI Arena', 6.5, 229.6, 8.4, { font = 'bold', c = { 150, 232, 250 } })
	N.say(VERSION .. '  ·  Beta Mode', 6.6, 236.6, 5.4, { c = N.SOFT })
	N.say('mature content, 17+   ·   free to play   ·   offline', arena.W / 2, 236, 7.2, { align = 0, c = { 206, 220, 232 } })
	N.tex('coin', arena.W - 45, 224.6)
	N.say('$QAI', arena.W - 32, 233.2, 9, { font = 'bold', c = { 150, 232, 250 } })
end

-- ── Options, Controls, the pause menus, replays: panels and rows in the same style ─
-- what the line at the foot says; a screen can bring its own (opts.neon = { title, sub, right, hints, x, w, ... })
local LIST_HINTS = { { 'ud', 'Navigate' }, { 'ok', 'Select' }, { 'lr', 'Adjust setting' }, { 'back', 'Back' } }
local PLAIN_HINTS = { { 'ud', 'Navigate' }, { 'ok', 'Select' }, { 'back', 'Back' } }
local KEY_HINTS = { { 'all', 'Navigate' }, { 'ok', 'Press a new key or button' }, { 'back', 'Back' } }
local function drawKeyPane(N, t, item, cursorPosY, opts, pane, pn)
	local top, w = 50, 200
	local x = pane == 1 and 9 or arena.W - 9 - w
	local c = N.PLAYER[((pn or pane) - 1) % 4 + 1]
	if pane == 1 then N.headline(N.titleOf(motif.option_info.title.TextSpriteData)) end
	local d = pn and arena.connected[pn]
	local what = keyCfgType == 'Joystick' and (d and d.model or 'No controller') or 'Keyboard'
	local lw = N.say('PLAYER ' .. (pn or pane), x + 4, 46.4, 8.4, { font = 'bold', c = c })
	N.say(what, x + 10 + lw, 46.4, 7, { c = N.SOFT, max = w - lw - 16 })
	N.list(t, item, cursorPosY, { x = x, w = w, top = top, pitch = math.min(10.4, 158 / #t), size = 7, icons = false, flat = true, active = not opts.forceInactive })
	if pane == 2 then N.hints(KEY_HINTS) end
end
local NO_ITEMS = {}
local origDraw = main.f_menuCommonDraw
main.f_menuCommonDraw = function(t, item, cursorPosY, moveTxt, sec, bg, skipClear, opts)
	local N = arena.neon
	local keyPane, keyPn
	if keyCfgType ~= nil and opts and opts.offx ~= nil and sec == motif.option_info.keymenu then
		local pane = (opts.offx == motif.option_info.keymenu.p2.menuoffset[1]) and 2 or 1
		local pn
		for _, row in ipairs(t) do
			if row.itemname == 'configall' and row.infodisplay then
				pn = tonumber(tostring(row.infodisplay):match('(%d+)'))
				break
			end
		end
		keyPane, keyPn = pane, pn
		local pno = motif.option_info.keymenu['p' .. pane].playerno
		arena.playernoText = arena.playernoText or {}
		arena.playernoText[pane] = arena.playernoText[pane] or pno.text
		local d = pn and arena.connected[pn]
		if keyCfgType == 'Joystick' then
			local labels = arena.buttonLabels(pn)
			for _, row in ipairs(t) do
				if row.vardisplay ~= nil and labels[row.vardisplay] then
					row.vardisplay = labels[row.vardisplay]
				end
			end
			pno.text = arena.playernoText[pane] .. (d and (' · ' .. d.model:gsub('%%', '%%%%')) or '')
		else
			pno.text = arena.playernoText[pane]
		end
		if N then pno.text = '' end      -- written by drawKeyPane
	end
	if N then N.tick() end
	-- title menu: hexagons instead of the text list
	if sec == motif.title_info then
		local hex = menuSff ~= false
		if not skipClear then clearColor(bg.bgclearcolor[1], bg.bgclearcolor[2], bg.bgclearcolor[3]) end
		origDraw(hex and NO_ITEMS or t, item, cursorPosY, moveTxt, sec, bg, true, opts)
		if hex and not arena.drawHexMenu(t, item) then
			origDraw(t, item, cursorPosY, moveTxt, sec, bg, true, opts)   -- menu.sff missing: plain list
		end
		pcall(arena.drawTitleFoot)
		if not skipClear then
			if HAS_DETECT then tick() else arena.drawToast() end
			if arena.seats then pcall(arena.seats.title) end
			refresh()
		end
		return
	end
	if not skipClear then clearColor(bg.bgclearcolor[1], bg.bgclearcolor[2], bg.bgclearcolor[3]) end
	if N then
		opts = opts or {}
		N.layer = (main.pauseMenuActive or (skipClear and sec ~= motif.option_info and not keyPane)) and 2 or 0
		if main.f_preloadTick then main.f_preloadTick(2) end
		if not opts.skipBG0 then bgDraw(bg.BGDef, 0) end
		if keyPane then
			drawKeyPane(N, t, item, cursorPosY, opts, keyPane, keyPn)
		else
			local o = opts.neon or {}
			local ti = sec.title and sec.title.TextSpriteData
			N.watch(ti, sec.title and sec.title.text)
			N.headline(o.title or N.titleOf(ti), o.sub, o.right)
			if o.before then o.before(N) end
			N.list(t, item, cursorPosY, { x = o.x, w = o.w, top = o.top or 39, rows = sec.menu and sec.menu.window and sec.menu.window.visibleitems or 12 })
			local turns = false
			for _, row in ipairs(t) do
				local _, kind = N.rowValue(row)
				if kind == 'turn' then turns = true break end
			end
			N.hints(o.hints or (turns and LIST_HINTS or PLAIN_HINTS))
		end
		N.layer = 0
		if not opts.skipBG1 then bgDraw(bg.BGDef, 1) end
	else
		origDraw(t, item, cursorPosY, moveTxt, sec, bg, true, opts)
	end
	if not skipClear then
		if HAS_DETECT then tick() else arena.drawToast() end
		refresh()
	elseif HAS_DETECT and keyPane == 2 then
		tick()      -- key screens draw two panes per frame: once, after the right one
	end
end
if arena.neon then
	arena.neon.watch(motif.option_info.title.TextSpriteData, motif.option_info.title.text)
	arena.neon.watch(motif.select_info.title.TextSpriteData, '')
	-- every notice of the engine and of our screens: the same page of text
	local origWarning = main.f_warning
	main.f_warning = function(text, sec, background, overlay, titleData, textData, ...)
		if titleData ~= nil or textData ~= nil then return origWarning(text, sec, background, overlay, titleData, textData, ...) end
		local ti = motif.warning_info.title.TextSpriteData
		arena.neon.watch(ti, motif.warning_info.title.text)
		local lines = {}
		local body = tostring(text):gsub('\\n', '\n')      -- on a line of its own: gsub gives two values, and this Lua stumbles over them in a ..
		body = body .. '\n'
		for l in body:gmatch('(.-)\n') do lines[#lines + 1] = l end
		local r = arena.neon.message(arena.neon.titleOf(ti), lines, { bg = background })
		if resetTokenGuard then pcall(resetTokenGuard) end
		return r
	end
	arena.neon.watch(motif.warning_info.title.TextSpriteData, motif.warning_info.title.text)
	-- typing something (an address, a port, a resolution): the engine's keys, our panel and a field with a cursor in it
	main.f_drawInput = function(textData, text, sec, background, overlay, defaultInput)
		local N, input, frame = arena.neon, defaultInput or '', 0
		local body = tostring(text):gsub('\\n', '\n')
		local lines = {}
		for l in (body .. '\n'):gmatch('(.-)\n') do
			if l ~= '' then for _, part in ipairs(N.wrap(l, 260, 8.4)) do lines[#lines + 1] = part end end
		end
		local h = #lines * 12 + 44
		local y = 118 - h / 2
		resetKey()
		while true do
			if esc() then input = '' break end
			if getKey(sec.textinput.confirm.keycode) then break
			elseif getKey(sec.textinput.trim.keycode) then input = input:sub(2)
			elseif getKey(sec.textinput.truncate.keycode) then input = input:sub(1, -2)
			elseif getKey(sec.textinput.paste.keycode) then input = input .. getClipboardString()
			else input = input .. getKeyText() end
			resetKey()
			frame = frame + 1
			N.tick()
			clearColor(background.bgclearcolor[1], background.bgclearcolor[2], background.bgclearcolor[3])
			bgDraw(background.BGDef, 0)
			N.veil(0, 0, arena.W, 240, .62)
			N.panel(arena.W / 2 - 150, y, 300, h, 'cyan', .60)
			for i, l in ipairs(lines) do N.say(l, arena.W / 2, y + 8 + i * 12 - 2, 8.4, { align = 0, max = 276 }) end
			local fy = y + h - 29
			N.veil(arena.W / 2 - 130, fy, 260, 17, .7, 2, 6, 11)
			N.frame(arena.W / 2 - 130, fy, 260, 17, 'p1')
			local w = math.min(244, N.say(input, arena.W / 2 - 123, fy + 12, 9.4, { max = 244 }) or 0)
			if frame % 50 < 30 then N.box(arena.W / 2 - 122 + w, fy + 4, .9, 9.5, N.CYAN[1], N.CYAN[2], N.CYAN[3]) end
			N.hints({ { 'key_enter', 'Done' }, { 'key_esc', 'Cancel' }, 'Insert: paste' })
			bgDraw(background.BGDef, 1)
			if main.f_preloadTick then main.f_preloadTick(2) end
			refresh()
		end
		resetKey()
		if resetTokenGuard then pcall(resetTokenGuard) end
		return input
	end
	-- the command list of the pause menus: the same head, panel and foot round the engine's list
	if type(menu) == 'table' and type(menu.f_commandlistRender) == 'function' then
		local origRender = menu.f_commandlistRender
		menu.f_commandlistRender = function(sec, t, ...)
			local N = arena.neon
			N.layer = 2
			pcall(function()
				local m = sec.movelist
				N.headline(t.name or '', 'Command list')
				N.panel(m.pos[1] - 14, 38, m.window.width + 28, 184, 'cyan', .66)
				N.hints({ { 'ud', 'Scroll' }, { 'lr', 'Other fighter' }, { 'back', 'Back' } })
			end)
			N.layer = 0
			return origRender(sec, t, ...)
		end
	end
end

-- ── Enter in the pause menu ───────────────────────────────────────────────
-- Options / Start closes the pause menu on a controller, and the keyboard's Enter is the same button. But on a
-- keyboard Enter means "choose this", so while the pause menu is open a press that comes from the keyboard chooses.
do
	local orig = getInput
	local ENTER = { RETURN = true, KP_ENTER = true }
	local function has(k, c)
		if type(k) ~= 'table' then return k == c end
		for _, v in ipairs(k) do if v == c then return true end end
		return false
	end
	function getInput(p, ...)
		if not main.pauseMenuActive or not ENTER[getKey() or ''] then return orig(p, ...) end
		for _, k in ipairs({ ... }) do
			if has(k, 'a') or has(k, 'x') then      -- the "choose" keys
				if orig(p, 's') or orig(p, k) then return true end
			elseif not has(k, 's') and orig(p, k) then return true end
		end
		return false
	end
end

-- ── Save rebinding done from the in-match pause menu ───────────────────────
-- The pause menu (Controls → Keyboard / Controllers) applies changes live but
-- the engine never writes them to disk; save them when that screen closes.
local origKeyCfg = options.f_keyCfg
options.f_keyCfg = function(cfgType, controller, bg, skipClear)
	keyCfgType = cfgType
	local r = origKeyCfg(cfgType, controller, bg, skipClear)
	if r == false then keyCfgType = nil end
	if r == false and skipClear and options.modified then
		options.f_saveCfg(false)
		options.modified = false
	end
	return r
end

-- ── "Controls" on the title menu ───────────────────────────────────────────
function arena.controlsLoop()
	local sub = options.menu and options.menu.submenu and options.menu.submenu.menuinput
	if sub == nil or sub.loop == nil then return end
	bgReset(motif.optionbgdef.BGDef)
	fadeInInit(motif.option_info.fadein.FadeData)
	options.modified = false
	sub.loop()
	if options.modified then
		options.f_saveCfg(false)
		options.modified = false
	end
	bgReset(motif[main.background].BGDef)
	fadeInInit(motif[main.group].fadein.FadeData)
end
main.t_itemname['controls'] = function(t, item)
	hook.run("main.t_itemname", t, item)
	return arena.controlsLoop
end

-- ── Imported fighters (needs engine patch 0003) ────────────────────────────
-- The engine installs anything in the import/ folder at start-up (before the
-- roster loads). Here we tell the player what happened and offer an
-- "Add Fighters" screen that explains how. MUGEN fighters are free to add.
arena.imports = (type(arenaImportResults) == 'function') and arenaImportResults() or {}
do
	local fighters, stages, updated, failed, names = 0, 0, 0, 0, {}
	for _, r in ipairs(arena.imports) do
		if r.status == 'failed' then
			failed = failed + 1
		else
			if r.status == 'updated' then updated = updated + 1 end
			for _, n in ipairs(r.names) do
				local stage = n:match('^stage: (.*)$')
				if stage then stages = stages + 1 else fighters = fighters + 1 end
				names[#names + 1] = stage and ('New stage: ' .. stage) or ('New fighter: ' .. n)
			end
		end
	end
	if #names <= 3 then
		for _, m in ipairs(names) do table.insert(toast.queue, m) end
	else   -- a big import gets one summary line, not one notice per fighter
		local parts = {}
		if fighters > 0 then parts[#parts + 1] = fighters .. ' fighter' .. (fighters > 1 and 's' or '') end
		if stages > 0 then parts[#parts + 1] = stages .. ' stage' .. (stages > 1 and 's' or '') end
		table.insert(toast.queue, 'Added ' .. table.concat(parts, ' and ') .. ' · cells with a + badge: press Throw to cycle')
	end
	if failed > 0 then
		table.insert(toast.queue, failed .. ' import' .. (failed > 1 and 's' or '') .. ' failed · see Add Fighters')
	end
end

local function importReport()
	local lines = {}
	if #arena.imports == 0 then
		lines = {
			'Put a downloaded MUGEN / Ikemen fighter or stage',
			'(.zip or folder)',
			'in the "import" folder next to the game, then restart.',
			'',
			'Arena fixes file-name case, resets extreme life / attack /',
			'defence to Arena standard, sets power to 3 bars and builds',
			'a command list if the fighter has none. Free, no fee.',
			'',
			'Details: import/HOW TO ADD FIGHTERS.txt',
		}
	elseif #arena.imports > 6 then   -- big import: counts, then only the failures
		local ok, bad = 0, {}
		for _, r in ipairs(arena.imports) do
			if r.status == 'failed' then bad[#bad + 1] = r else ok = ok + #r.names end
		end
		lines[#lines + 1] = string.format('Added or updated %d fighters / stages.', ok)
		lines[#lines + 1] = 'Cells with a + badge hold several: press Throw to cycle.'
		if #bad > 0 then
			lines[#lines + 1] = ''
			lines[#lines + 1] = string.format('%d failed:', #bad)
			for i = 1, math.min(5, #bad) do
				lines[#lines + 1] = '  ' .. bad[i].item .. ': ' .. (bad[i].notes[1] or '')
			end
		end
		for i, l in ipairs(lines) do
			if #l > 62 then lines[i] = l:sub(1, 59) .. '...' end
		end
		lines[#lines + 1] = ''
		lines[#lines + 1] = 'Full report: import/import-log.txt'
	else
		for _, r in ipairs(arena.imports) do
			if r.status == 'failed' then
				lines[#lines + 1] = 'FAILED  ' .. r.item
				for i = 1, math.min(2, #r.notes) do lines[#lines + 1] = '   ' .. r.notes[i] end
			else
				lines[#lines + 1] = string.upper(r.status) .. '  ' .. table.concat(r.names, ', ')
				local shown = 0
				for _, n in ipairs(r.notes) do
					if shown < 3 then lines[#lines + 1] = '   ' .. n:gsub('^[^:]+%.def: ', ''); shown = shown + 1 end
				end
			end
		end
		-- keep it to one screen
		for i, l in ipairs(lines) do
			if #l > 62 then lines[i] = l:sub(1, 59) .. '...' end
		end
		while #lines > 11 do table.remove(lines) end
		lines[#lines + 1] = ''
		lines[#lines + 1] = 'Full report: import/import-log.txt'
	end
	return lines
end

function arena.addFightersLoop()
	local title = motif.warning_info.title.TextSpriteData
	textImgSetText(title, 'ADD FIGHTERS')
	main.f_warning(table.concat(importReport(), '\\n'), motif.option_info, motif.optionbgdef)
	textImgSetText(title, motif.warning_info.title.text or 'WARNING')
end
main.t_itemname['addfighters'] = function(t, item)
	hook.run("main.t_itemname", t, item)
	return arena.addFightersLoop
end

-- ── Arcade: choose your own opponents (data/arena/arcade.lua) instead of a random ladder ──
hook.add('start.f_selectMode.luaPath', 'arena.arcade', function(path)
	if gameMode() == 'arcade' and path == main.defaultLuaPath then
		return 'data/arena/arcade.lua'
	end
end)

-- ── Music guard ──
-- Every screen and every fight should have music. The engine starts the menu theme only on
-- some paths (not after our own screens), and a stage's track can fail to start in modes that
-- run outside the normal arcade flow (Brawl Room). So: on any screen, if nothing is playing,
-- start the title theme; in a fight, if nothing is playing shortly after it starts, start the
-- stage's own track (or a default battle track for a stage without one).
arena.music = { fightFrames = 0, fightTried = false, menuFrames = 0 }
local FIGHT_FALLBACK = 'sound/dark-knight.ogg'
local function bgmPlaying()
	local ok, f = pcall(bgmVar, 'filename')
	return ok and f ~= nil and f ~= ''
end
function arena.menuMusic()
	local m = arena.music
	m.menuFrames = m.menuFrames + 1
	if m.menuFrames % 30 ~= 0 then return end
	if not bgmPlaying() then
		pcall(playBgm, { source = 'motif.title', interrupt = true })
	end
end
hook.add('launchFight', 'arena.music', function()
	arena.music.fightFrames = 0
	arena.music.fightTried = false
end)
hook.add('loop', 'arena.music', function()
	local m = arena.music
	m.fightFrames = m.fightFrames + 1
	if m.fightTried or m.fightFrames < 45 then return end
	m.fightTried = true
	if bgmPlaying() then return end
	pcall(playBgm, { source = 'stagedef.', interrupt = true })
	if not bgmPlaying() then pcall(playBgm, { source = 'launchparams.', interrupt = true }) end
	if not bgmPlaying() then pcall(playBgm, { bgm = FIGHT_FALLBACK, interrupt = true }) end
end)

-- ── Stage Effects (Options > Video Settings > Stage Effects) ──
-- The stages' moving seas, skies, fire, light beams, mist and particles are drawn by the graphics card
-- (data/arena/stagefx). The engine loads them with each stage from [Common] Shaders1; with the setting off nothing is
-- loaded and every stage shows its painting with the simple glows, as before. The hit effects (dust, water, lens
-- streaks: data/arena/impact.zss and qfx) cost next to nothing and are always on.
-- The setting is kept in save/arena-effects.lua and put into the engine's options at every start, so players who
-- already have a save/config.ini get it too.
local FX_FILE = 'save/arena-effects.lua'
arena.effects = { on = true, chosen = false }
do
	local f = loadfile and loadfile(FX_FILE)
	local ok, t = false, nil
	if f then ok, t = pcall(f) end
	if ok and type(t) == 'table' then
		arena.effects.on = (t.on ~= false)
		arena.effects.chosen = (t.chosen == true)
	end
end
function arena.applyEffects(save)
	local e = arena.effects
	pcall(modifyGameOption, 'Common.States1', { 'data/arena/impact.zss' })
	pcall(modifyGameOption, 'Common.Fx1', { 'data/arena/qfx/qfx.def' })
	pcall(modifyGameOption, 'Common.Shaders1', e.on and { 'data/arena/stagefx/stagefx.def' } or {})
	if save then
		pcall(main.f_fileWrite, FX_FILE, 'return { on = ' .. tostring(e.on) .. ', chosen = ' .. tostring(e.chosen) .. ' }\n')
	end
end
arena.applyEffects(false)
options.t_itemname['stageeffects'] = function(t, item)
	if addSubtract() ~= 0 then
		moveSnd()
		arena.effects.on = not arena.effects.on
		arena.effects.chosen = true          -- the player decided: never switched off for them again
		arena.applyEffects(true)
		changed(t, item, 'stageeffects')
	end
	return true
end
options.t_vardisplay['stageeffects'] = function()
	return options.f_boolDisplay(arena.effects.on)
end
-- A PC that cannot keep up is helped once: after about ten slow seconds of fighting the effects are switched off
-- from the next match on, and the player is told where to switch them back.
local slow = 0
hook.add('launchFight', 'arena.effects', function()
	slow = 0
	local okn, online = pcall(netPlay)       -- the engine copies the host's options for an online match:
	if okn and online then arena.applyEffects(false) end   -- whether effects run stays this player's own choice
end)
hook.add('loop', 'arena.effects', function()
	local e = arena.effects
	if not e.on or e.chosen or slow < 0 then return end
	pcall(function()
		if roundState() ~= 2 or gameTime() % 60 ~= 0 or gameOption('Options.GameSpeed') < 0 then return end
		local okn, online = pcall(netPlay)
		if okn and online then return end
		local fps = getGameFPS()
		if fps > 0 and fps < 44 then slow = slow + 1 elseif slow > 0 then slow = slow - 1 end
		if slow >= 10 then
			slow = -1
			e.on = false
			arena.applyEffects(true)
			arena.notify('Stage effects are off from the next match: this PC was running slow')
			arena.notify('Turn them back on in Options > Video Settings > Stage Effects')
		end
	end)
end)

-- ── The Vault (QAI Credits, skins) and Story Tower helpers: data/arena/vault.lua ──
function arena.notify(msg) table.insert(toast.queue, msg) end
do
	-- Startup logo: pick the sharpest of its sizes for this screen (arenaScreenSize comes from engine patch 0009;
	-- without it, or without the sized files, the plain logo.def plays)
	local origStoryboard = main and main.f_storyboard
	if origStoryboard and type(arenaScreenSize) == 'function' then
		main.f_storyboard = function(path, ...)
			if type(path) == 'string' and path:match('logo%.def$') then
				local ok, _, h = pcall(arenaScreenSize)
				if ok and type(h) == 'number' and h > 0 then
					local tier = h <= 800 and '720' or (h <= 1200 and '1080' or (h <= 1700 and '1440' or '2160'))
					local sized = (path:gsub('logo%.def$', 'logo_' .. tier .. '.def'))
					local f = io.open(sized, 'r')
					if f then f:close() path = sized end
				end
			end
			return origStoryboard(path, ...)
		end
	end
	local tf, terr = loadfile('data/arena/training.lua')   -- Training overlay: inputs, frame data, combo
	if tf then
		local ok, t = pcall(tf, arena)
		if ok then arena.training = t else print('training.lua: ' .. tostring(t)) end
	else
		print('training.lua: ' .. tostring(terr))
	end
	for _, name in ipairs({ 'seats', 'tutorial' }) do      -- who plays with what, the first-start screen; the tutorial
		local sf, serr = loadfile('data/arena/' .. name .. '.lua')
		if sf then
			local ok, t = pcall(sf, arena)
			if ok then arena[name] = t else print(name .. '.lua: ' .. tostring(t)) end
		else
			print(name .. '.lua: ' .. tostring(serr))
		end
	end
	local bf, berr = loadfile('data/arena/brawl.lua')
	if bf then
		local ok, b = pcall(bf, arena)
		if ok then arena.brawl = b else print('brawl.lua: ' .. tostring(b)) end
	else
		print('brawl.lua: ' .. tostring(berr))
	end
	local f, err = loadfile('data/arena/vault.lua')
	if f then
		local ok, v = pcall(f, arena)
		if ok then arena.vault = v else print('vault.lua: ' .. tostring(v)) end
	else
		print('vault.lua: ' .. tostring(err))
	end
	-- Badges on the select and Versus screens: those loops live in start.lua, so tag them while they run and draw
	-- the badges from a wrapped refresh() (once per frame). Any failure just means no badge.
	if arena.vault and arena.vault.drawScreenBadges and type(start) == 'table' then
		local function tagged(name, tag)
			local orig = start[name]
			if type(orig) ~= 'function' then return end
			start[name] = function(...)
				local prev = arena.screenTag
				arena.screenTag = tag
				local r = { pcall(orig, ...) }
				arena.screenTag = prev
				if not r[1] then error(r[2], 0) end
				return (table.unpack or unpack)(r, 2, math.max(#r, 2))
			end
		end
		tagged('f_selectScreen', 'select')
		tagged('f_selectVersus', 'versus')
		local origRefresh = refresh
		if type(origRefresh) == 'function' then
			refresh = function(...)
				if arena.screenTag == 'versus' and arena.drawVersus then pcall(arena.drawVersus) end
				if arena.screenTag then pcall(arena.vault.drawScreenBadges, arena.screenTag) end
				return origRefresh(...)
			end
		end
	end
end

-- ── Fighter select with a keyboard ──
-- Every menu takes Enter and the arrows, but the engine's select screen only read the punch and
-- kick keys, and only WASD for player 1: someone who came in with the arrows and Enter was stuck.
-- On that screen now:
--  · Enter (Start) picks a fighter and a team, for both players;
--  · with one person choosing (Arcade, Story, Training, Survival ...) both key sets work, so WASD
--    or the arrows, and Enter, J or the numpad;
--  · with two people on one keyboard, once player 1 has picked, the main Enter also picks for
--    player 2, whose own Enter is on the numpad (many laptops have none).
do
	local rawInput, rawPal = getInput, main.f_btnPalNo
	local function here() return arena.screenTag == 'select' and not main.coop and not (gameMode() or ''):match('^netplay') end
	local function alone() return here() and main.cpuSide[2] end
	local function helpTwo() return here() and not main.cpuSide[1] and not main.cpuSide[2] and start.p[1].selEnd and not start.p[2].selEnd end
	local function only(p) return type(p) == 'table' and #p == 1 and p[1] or p end
	local function asks(key, ...)
		for _, v in ipairs({...}) do
			if v == key then return true end
			if type(v) == 'table' then for _, k in ipairs(v) do if k == key then return true end end end
		end
		return false
	end
	getInput = function(p, ...)
		local one = only(p)
		if one == 1 and alone() then return rawInput({1, 2}, ...) end
		local hit = rawInput(p, ...)
		if not hit and one == 2 and asks('s', ...) and helpTwo() then hit = rawInput(1, 's') end
		return hit
	end
	main.f_btnPalNo = function(p)
		local n = rawPal(p)
		if n == 0 and commandGetState(p, 's') then n = 1 end
		if n == 0 and p == 1 and alone() then
			n = rawPal(2)
			if n == 0 and commandGetState(2, 's') then n = 1 end
		elseif n == 0 and p == 2 and helpTwo() and commandGetState(1, 's') then
			n = 1
		end
		return n
	end
end

-- ── Fighter select and Versus screen ──
-- The engine draws the picture, the big portraits, the cells and the cursors; the title, the players' plates, the
-- FIGHTERS tab and the line with the keys are drawn here.
do
	local N = arena.neon
	local function nameOf(ref, side)
		local ok, n = pcall(start.f_getName, ref, side)
		return ok and n or ''
	end
	local function nameList(list, side)
		local out = {}
		for _, v in ipairs(list or {}) do if v.ref ~= nil then out[#out + 1] = tostring(nameOf(v.ref, side)):upper() end end
		return table.concat(out, '  ·  ')
	end
	local plate = N and N.plate
	local thumbs, byName
	local function stageCard(name)
		if thumbs == nil then
			thumbs, byName = {}, {}
			local f = loadfile('data/arena/arcade_stages.lua')
			local ok, list = pcall(f or function() end)
			local oks, sff = pcall(sffNew, 'data/arena/arcade.sff')
			if ok and type(list) == 'table' and oks and sff then
				for _, st in ipairs(list) do byName[st.name:lower()] = st.preview end
				thumbs.sff = sff
			end
		end
		local w, h = 104, 58.5
		local x, y = arena.W / 2 - w / 2, 41
		N.veil(x, y, w, h, .86)
		local p = byName[name:lower()]
		if p and thumbs.sff then
			if thumbs[p] == nil then thumbs[p] = animNew(thumbs.sff, '2,' .. p .. ', 0,0, -1') or false end
			local a = thumbs[p]
			if a then
				animSetScale(a, w / 672, h / 378) animSetPos(a, x - (arena.W - 320) / 2, y)
				animUpdate(a) animDraw(a)
			end
		else N.say('?', arena.W / 2, y + h / 2 + 12, 34, { font = 'title', align = 0, c = N.ICE }) end
		N.frame(x, y, w, h, 'p1')
		N.center('left', x - 9, y + h / 2, 1.5)
		N.center('right', x + w + 9, y + h / 2, 1.5)
		N.band(x - 12, y + h + 3, w + 24, 16)
		N.say(name:upper(), arena.W / 2, y + h + 14, 8, { font = 'bold', align = 0, c = { 236, 242, 247 }, max = w + 4 })
	end
	-- how the team fights (Team Versus and the like): the engine reads the keys, the list is drawn here
	local teams = {}
	do
		local orig = start.f_teamMenu
		if type(orig) == 'function' then
			start.f_teamMenu = function(side, t, ...)
				teams[side] = t
				return orig(side, t, ...)
			end
		end
	end
	local HOW = { single = 'one fighter', simul = 'all fight at the same time', tag = 'one fights, swap whenever you like', turns = 'the next one steps in when one falls' }
	local function teamList(side)
		local p, t = start.p[side], teams[side]
		if not p or p.teamEnd or type(t) ~= 'table' or #t < 2 then return false end
		local n = { simul = p.numSimul, tag = p.numTag, turns = p.numTurns }
		local rows = {}
		for i, it in ipairs(t) do
			rows[i] = { itemname = 'team', displayname = it.displayname, vardisplay = n[it.itemname] and ('< ' .. n[it.itemname] .. ' fighters >') or '1 fighter', plain = true }
		end
		local w = 142
		local x = side == 1 and 12 or arena.W - 12 - w
		local i = math.max(1, math.min(#t, p.teamMenu or 1))
		local y = N.list(rows, i, i, { x = x, w = w, top = 41, pitch = 13, icons = false })
		N.say(HOW[t[i].itemname] or '', x + w / 2, y - 3 + 8, 6.6, { align = 0, c = side == 1 and { 170, 226, 248 } or { 250, 206, 172 }, max = w - 8 })
		return true
	end
	local PICK = { { 'all', 'choose' }, { 'ok', 'pick' }, { 'back', 'back' } }
	hook.add('start.f_selectScreen', 'arena.select', function()
		if not N then return end
		N.tick()
		local si = motif.select_info
		local top = si.pos and tonumber(si.pos[2]) or 159
		-- the title on its shield
		N.veil(0, 0, arena.W, 30, .24)
		N.center('emblem', arena.W / 2, 19)
		N.metal(N.titleOf(si.title.TextSpriteData), arena.W / 2, 15.4, .74, 150)
		for _, k in ipairs({ 'active', 'active2', 'done' }) do if si.stage and si.stage[k] then N.watch(si.stage[k].TextSpriteData, '', 'stage') end end
		-- the players
		local cpu2 = main.cpuSide and main.cpuSide[2]
		for side = 1, 2 do
			local p = start.p[side]
			local picked = p and p.selEnd
			local name = p and nameList(p.t_selTemp, side) or ''
			local status
			if side == 2 and cpu2 and name == '' then
				status = (gameMode() or '') == 'arcade' and 'Your opponent: you choose next' or 'The computer'
			else status = picked and 'Ready to fight' or 'Choose your fighter' end
			if teamList(side) then status = (side == 2 and cpu2) and 'Choose the other team' or 'Choose your team' end
			plate(side, top - 46, name, status, side == 2 and name == '')
		end
		N.center('tab', arena.W / 2, top - 8)
		-- a fine line round every face
		local cols, rows, cell, gap = tonumber(si.columns) or 1, tonumber(si.rows) or 1, si.cell.size[1], si.cell.spacing[1]
		local faces = 0
		for _, ch in ipairs(main.t_selChars or {}) do if (ch.hidden or 0) < 2 and ch.char ~= 'randomselect' then faces = faces + 1 end end
		for k = 0, math.min(cols * rows, faces) - 1 do
			N.tex('cell_face', si.pos[1] + (k % cols) * (cell + gap), top + math.floor(k / cols) * (cell + gap), cell, cell)
		end
		-- the stage of a Versus fight: its picture, its name, arrows on both sides
		if main.stageMenu and start.p[1].selEnd and start.p[2].selEnd and start.p[1].teamEnd and start.p[2].teamEnd then
			local text = N.titleOf('stage')
			local name = text:match('^Stage%s*%d*:%s*(.+)$') or text
			if name ~= '' then stageCard(name) end
		end
		local who = arena.seats and arena.seats.hint()      -- two people: who has what
		if who then N.footnote(who) else N.hints(PICK) end
	end)
	-- Versus: the names on their plates (the engine has just drawn the portraits; called once per frame from refresh)
	function arena.drawVersus()
		if not N then return end
		for side = 1, 2 do
			local p = start.p[side]
			local name = p and nameList(p.t_selected, side) or ''
			if name ~= '' then plate(side, 184, name, side == 2 and main.cpuSide and main.cpuSide[2] and 'The computer' or 'Ready to fight') end
		end
	end
end

-- ── Announcer voice (data/arena/voice.snd, tools/voiceforge.py; Kenney CC0) ──
-- "Choose your character" on the select screen, "Prepare yourself" on the Versus screen,
-- and the mode's name when it starts. The round calls ("Round 1", "Fight", "K.O.", "Perfect")
-- are the fight screen's own (data/fight.snd).
do
	local vsnd, frame, seen = nil, 0, {}
	local function voice(n)
		if vsnd == nil then
			local ok, s = pcall(sndNew, 'data/arena/voice.snd')
			vsnd = (ok and s) or false
		end
		if vsnd then pcall(sndPlay, vsnd, 0, n) end
	end
	arena.voice = voice
	local SCREEN = { select = 0, versus = 1 }
	local origRefresh = refresh
	if type(origRefresh) == 'function' then
		refresh = function(...)
			frame = frame + 1
			local tag = arena.screenTag
			if tag and SCREEN[tag] then
				if frame - (seen[tag] or -1000) > 30 then voice(SCREEN[tag]) end   -- the screen just opened
				seen[tag] = frame
			end
			return origRefresh(...)
		end
	end
	local MODE = { arcade = 3, teamarcade = 3, survival = 5, survivalcoop = 5, tower = 4, bossrush = 1 }
	hook.add('main.t_itemname', 'arena.voice', function(t, item)
		local it = t and t[item]
		local n = it and MODE[it.itemname]
		if n then voice(n) end
	end)
end

-- every screen calls refresh() once per frame: keep the menu music going there
do
	local origRefresh = refresh
	if type(origRefresh) == 'function' then
		refresh = function(...)
			arena.menuMusic()
			return origRefresh(...)
		end
	end
end

return arena
