-- QuantumAI Arena — the tutorial's fight (started from data/arena/tutorial.lua).
local ok, err = pcall(launchFight, {
	p1char = { 'yosef' }, p2char = { 'israel' }, p1numchars = 1, p2numchars = 1,
	p1teammode = 'single', p2teammode = 'single', p1rounds = 1, p2rounds = 1, time = -1, ai = 0,
	stage = 'stages/third-heights/third-heights.def',
	vsscreen = false, victoryscreen = false, winscreen = false, continue = false,
})
if not ok then print('tutorial: ' .. tostring(err)) end
setMatchNo(-1)
