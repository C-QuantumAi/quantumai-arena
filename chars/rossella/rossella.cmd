; Rossella command file — charforge

[Remap]
x = x
y = y
z = z
a = a
b = b
c = c
s = s

[Defaults]
command.time = 15
command.buffer.time = 1

[Command]
name = "The Last Dance"
command = ~D, DF, F, D, DF, F, a
time = 30

[Command]
name = "The Last Dance"
command = ~D, DF, F, D, DF, F, b
time = 30

[Command]
name = "The Last Dance"
command = ~D, DF, F, D, DF, F, c
time = 30

[Command]
name = "Blue Sapphire"
command = ~D, DF, F, D, DF, F, x
time = 30

[Command]
name = "Blue Sapphire"
command = ~D, DF, F, D, DF, F, y
time = 30

[Command]
name = "Blue Sapphire"
command = ~D, DF, F, D, DF, F, z
time = 30

[Command]
name = "Curtain Up"
command = ~D, DF, F, x
time = 15

[Command]
name = "Curtain Up"
command = ~D, DF, F, y
time = 15

[Command]
name = "Curtain Up"
command = ~D, DF, F, z
time = 15

[Command]
name = "Three Steps Closer"
command = ~D, DB, B, a
time = 15

[Command]
name = "Three Steps Closer"
command = ~D, DB, B, b
time = 15

[Command]
name = "Three Steps Closer"
command = ~D, DB, B, c
time = 15

[Command]
name = "Under the Table"
command = ~D, DB, B, x
time = 15

[Command]
name = "Under the Table"
command = ~D, DB, B, y
time = 15

[Command]
name = "Under the Table"
command = ~D, DB, B, z
time = 15

[Command]
name = "One for Each of You"
command = ~D, DF, F, a
time = 15

[Command]
name = "One for Each of You"
command = ~D, DF, F, b
time = 15

[Command]
name = "One for Each of You"
command = ~D, DF, F, c
time = 15

[Command]
name = "m_s4"
command = ~D, DF, w
time = 15

[Command]
name = "ex1"
command = ~D, DF, F, x+y
time = 18

[Command]
name = "ex1"
command = ~D, DF, F, y+z
time = 18

[Command]
name = "ex2"
command = ~D, DB, B, a+b
time = 18

[Command]
name = "ex3"
command = ~D, DB, B, x+y
time = 18

[Command]
name = "ex4"
command = ~D, DF, F, a+b
time = 18

[Command]
name = "m_ex"
command = w+a
time = 1

[Command]
name = "throw"
command = /$F, x+y
time = 1

[Command]
name = "throw"
command = /$B, x+y
time = 1

[Command]
name = "throw"
command = d
time = 1

[Command]
name = "recovery"
command = x+y
time = 1

[Command]
name = "x"
command = x
time = 1

[Command]
name = "y"
command = y
time = 1

[Command]
name = "z"
command = z
time = 1

[Command]
name = "a"
command = a
time = 1

[Command]
name = "b"
command = b
time = 1

[Command]
name = "c"
command = c
time = 1

[Command]
name = "FF"
command = F, F
time = 14

[Command]
name = "BB"
command = B, B
time = 14

[Command]
name = "holdfwd"
command = /$F
time = 1

[Command]
name = "holdback"
command = /$B
time = 1

[Command]
name = "holdup"
command = /$U
time = 1

[Command]
name = "holddown"
command = /$D
time = 1

[Command]
name = "start"
command = s
time = 1

[Command]
name = "m_fin"
command = ~D, D, w
time = 20

[Command]
name = "m_sup"
command = /$D, w
time = 1

[Command]
name = "m_s2"
command = /$F, w
time = 1

[Command]
name = "m_s3"
command = /$B, w
time = 1

[Command]
name = "m_s1"
command = w
time = 1

[Command]
name = "parry"
command = y+b
time = 1

[Command]
name = "rageart"
command = z+c
time = 1

[Command]
name = "assist"
command = x+a
time = 1

[Command]
name = "itembtn"
command = d
time = 1

[Command]
name = "charge"
command = a+b
time = 1

[Command]
name = "holda"
command = /a
time = 1

[Command]
name = "holdb"
command = /b
time = 1

[Command]
name = "qstep"
command = b+c
time = 1

[Statedef -1]

[State -1, item: pick up]
type = MapSet
triggerall = command = "itembtn"
triggerall = roundstate = 2
trigger1 = map(arena_near) > 0 && map(arena_hold) = 0
map = "arena_pick"
value = 6

[State -1, item: throw]
type = ChangeState
value = ifelse(statetype = A, 7410, 7400)
triggerall = command = "itembtn"
triggerall = roundstate = 2
trigger1 = map(arena_hold) > 0 && ctrl

[State -1, AI item: throw]
type = ChangeState
value = ifelse(statetype = A, 7410, 7400)
triggerall = AILevel > 0 && roundstate = 2 && map(arena_hold) > 0 && ctrl
trigger1 = p2bodydist x > 10 && p2bodydist x < 170 && random < 25 * AILevel

[State -1, 3100]
type = ChangeState
value = 3100
triggerall = command = "The Last Dance"
triggerall = roundstate = 2
triggerall = power >= 3000
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact
trigger3 = (stateno = 1000 || stateno = 1100 || stateno = 1200) && movehit

[State -1, 3000]
type = ChangeState
value = 3000
triggerall = command = "Blue Sapphire"
triggerall = roundstate = 2
triggerall = power >= 1000
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact
trigger3 = (stateno = 1000 || stateno = 1100 || stateno = 1200) && movehit

[State -1, 3050]
type = ChangeState
value = 3050
triggerall = command = "rageart"
triggerall = roundstate = 2
triggerall = var(20) = 1 && var(21) = 0
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact
trigger3 = (stateno = 1000 || stateno = 1100 || stateno = 1200) && movehit

[State -1, 3100]
type = ChangeState
value = 3100
triggerall = command = "m_fin"
triggerall = roundstate = 2
triggerall = power >= 3000
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact
trigger3 = (stateno = 1000 || stateno = 1100 || stateno = 1200) && movehit

[State -1, 3000]
type = ChangeState
value = 3000
triggerall = command = "m_sup"
triggerall = roundstate = 2
triggerall = power >= 1000
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact
trigger3 = (stateno = 1000 || stateno = 1100 || stateno = 1200) && movehit

[State -1, 1300]
type = ChangeState
value = 1300
triggerall = command = "m_s4"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact

[State -1, 1100]
type = ChangeState
value = 1100
triggerall = command = "m_s2"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact

[State -1, 1200]
type = ChangeState
value = 1200
triggerall = command = "m_s3"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact

[State -1, 1000]
type = ChangeState
value = 1000
triggerall = command = "m_s1"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact

[State -1, 700]
type = ChangeState
value = 700
triggerall = command = "parry"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl

[State -1, 198]
type = ChangeState
value = 198
triggerall = command = "qstep"
triggerall = roundstate = 2
triggerall = command = "holdback"
trigger1 = statetype = S && ctrl

[State -1, 197]
type = ChangeState
value = 197
triggerall = command = "qstep"
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl

[State -1, 195]
type = ChangeState
value = 195
triggerall = command = "charge"
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl

[State -1, AI 195]
type = ChangeState
value = 195
triggerall = AILevel > 0
triggerall = random < 1 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && P2BodyDist X > 160 && Power < PowerMax && P2MoveType != A

[State -1, AI 197]
type = ChangeState
value = 197
triggerall = AILevel > 0
triggerall = random < 1 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && P2BodyDist X > 110 && P2StateType = S && P2MoveType = A

[State -1, assist call]
type = MapSet
map = "arena_assist"
value = 1
redirectid = partner, ID
triggerall = command = "assist" || (AILevel > 0 && random < 3 * AILevel && p2bodydist x < 140)
triggerall = roundstate = 2 && TeamMode = Tag && NumPartner >= 1 && movetype != H
triggerall = map(arena_assist_cd) <= 0
trigger1 = partner, alive && partner, stateno = 6565611

[State -1, assist cooldown]
type = MapSet
map = "arena_assist_cd"
value = 360
triggerall = roundstate = 2 && TeamMode = Tag && NumPartner >= 1
trigger1 = map(arena_assist_cd) <= 0 && partner, map(arena_assist) = 1

[State -1, 1300]
type = ChangeState
value = 1300
triggerall = command = "One for Each of You"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact

[State -1, 1370]
type = ChangeState
value = 1370
triggerall = command = "One for Each of You"
triggerall = roundstate = 2
triggerall = command = "a"
triggerall = NumProjID(1370) = 0 && var(33) = 0
trigger1 = statetype = A && ctrl
trigger2 = (stateno = 600 || stateno = 610 || stateno = 630 || stateno = 640) && movecontact

[State -1, 1375]
type = ChangeState
value = 1375
triggerall = command = "One for Each of You"
triggerall = roundstate = 2
triggerall = command = "b"
triggerall = NumProjID(1370) = 0 && var(33) = 0
trigger1 = statetype = A && ctrl
trigger2 = (stateno = 600 || stateno = 610 || stateno = 630 || stateno = 640) && movecontact

[State -1, 1375]
type = ChangeState
value = 1375
triggerall = command = "One for Each of You"
triggerall = roundstate = 2
triggerall = command = "c"
triggerall = NumProjID(1370) = 0 && var(33) = 0
trigger1 = statetype = A && ctrl
trigger2 = (stateno = 600 || stateno = 610 || stateno = 630 || stateno = 640) && movecontact

[State -1, 1375]
type = ChangeState
value = 1375
triggerall = command = "m_s4"
triggerall = roundstate = 2
triggerall = NumProjID(1370) = 0 && var(33) = 0
trigger1 = statetype = A && ctrl
trigger2 = (stateno = 600 || stateno = 610 || stateno = 630 || stateno = 640) && movecontact

[State -1, AI 1370]
type = ChangeState
value = 1370
triggerall = AILevel > 0
triggerall = random < 2 * AILevel
triggerall = roundstate = 2
triggerall = NumProjID(1370) = 0 && var(33) = 0
trigger1 = statetype = A && ctrl && p2bodydist x > 50 && p2statetype = A

[State -1, AI 1375]
type = ChangeState
value = 1375
triggerall = AILevel > 0
triggerall = random < 2 * AILevel
triggerall = roundstate = 2
triggerall = NumProjID(1370) = 0 && var(33) = 0
trigger1 = statetype = A && ctrl && p2bodydist x > 40 && p2bodydist x < 150 && p2statetype != A && Pos Y < -45

[State -1, 1200]
type = ChangeState
value = 1200
triggerall = command = "Under the Table"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact

[State -1, 1100]
type = ChangeState
value = 1100
triggerall = command = "Three Steps Closer"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact

[State -1, 1000]
type = ChangeState
value = 1000
triggerall = command = "Curtain Up"
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,270] || stateno = [400,450]) && movecontact

[State -1, 800]
type = ChangeState
value = 800
triggerall = command = "throw"
triggerall = roundstate = 2
triggerall = statetype = S && ctrl
triggerall = map(arena_hold) = 0 && map(arena_near) = 0
trigger1 = p2bodydist x < 12 && p2statetype != A && p2movetype != H

[State -1, 270]
type = ChangeState
value = 270
triggerall = command = "c"
triggerall = roundstate = 2
trigger1 = stateno = 210 && movecontact

[State -1, launcher jump cancel]
type = ChangeState
value = 40
ctrl = 1
triggerall = command = "holdup"
triggerall = roundstate = 2
trigger1 = stateno = 420 && movehit

[State -1, 260]
type = ChangeState
value = 260
triggerall = command = "y"
triggerall = roundstate = 2
triggerall = command = "holdfwd"
triggerall = command != "holddown"
trigger1 = statetype = S && ctrl

[State -1, 220]
type = ChangeState
value = 220
triggerall = command = "z"
triggerall = roundstate = 2
triggerall = command != "holddown"
trigger1 = statetype = S && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430 || stateno = 210 || stateno = 240 || stateno = 410 || stateno = 440) && movecontact

[State -1, 250]
type = ChangeState
value = 250
triggerall = command = "c"
triggerall = roundstate = 2
triggerall = command != "holddown"
trigger1 = statetype = S && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430 || stateno = 210 || stateno = 240 || stateno = 410 || stateno = 440) && movecontact

[State -1, 210]
type = ChangeState
value = 210
triggerall = command = "y"
triggerall = roundstate = 2
triggerall = command != "holddown"
trigger1 = statetype = S && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430) && movecontact

[State -1, 240]
type = ChangeState
value = 240
triggerall = command = "b"
triggerall = roundstate = 2
triggerall = command != "holddown"
trigger1 = statetype = S && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430) && movecontact

[State -1, 200]
type = ChangeState
value = 200
triggerall = command = "x"
triggerall = roundstate = 2
triggerall = command != "holddown"
trigger1 = statetype = S && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430) && movecontact
trigger3 = stateno = 200 && time > 5

[State -1, 230]
type = ChangeState
value = 230
triggerall = command = "a"
triggerall = roundstate = 2
triggerall = command != "holddown"
trigger1 = statetype = S && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430) && movecontact

[State -1, 420]
type = ChangeState
value = 420
triggerall = command = "z"
triggerall = roundstate = 2
triggerall = command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430 || stateno = 210 || stateno = 240 || stateno = 410 || stateno = 440) && movecontact

[State -1, 450]
type = ChangeState
value = 450
triggerall = command = "c"
triggerall = roundstate = 2
triggerall = command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430 || stateno = 210 || stateno = 240 || stateno = 410 || stateno = 440) && movecontact

[State -1, 410]
type = ChangeState
value = 410
triggerall = command = "y"
triggerall = roundstate = 2
triggerall = command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430) && movecontact

[State -1, 440]
type = ChangeState
value = 440
triggerall = command = "b"
triggerall = roundstate = 2
triggerall = command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430) && movecontact

[State -1, 400]
type = ChangeState
value = 400
triggerall = command = "x"
triggerall = roundstate = 2
triggerall = command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430) && movecontact
trigger3 = stateno = 400 && time > 5

[State -1, 430]
type = ChangeState
value = 430
triggerall = command = "a"
triggerall = roundstate = 2
triggerall = command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = (stateno = 200 || stateno = 230 || stateno = 400 || stateno = 430) && movecontact

[State -1, 610]
type = ChangeState
value = 610
triggerall = command = "z"
triggerall = roundstate = 2
trigger1 = statetype = A && ctrl
trigger2 = (stateno = 600 || stateno = 630) && movecontact

[State -1, 640]
type = ChangeState
value = 640
triggerall = command = "c"
triggerall = roundstate = 2
trigger1 = statetype = A && ctrl
trigger2 = (stateno = 600 || stateno = 630 || stateno = 610) && movecontact

[State -1, 630]
type = ChangeState
value = 630
triggerall = command = "a"
triggerall = roundstate = 2
trigger1 = statetype = A && ctrl
trigger2 = stateno = 600 && movecontact

[State -1, 630]
type = ChangeState
value = 630
triggerall = command = "b"
triggerall = roundstate = 2
trigger1 = statetype = A && ctrl
trigger2 = stateno = 600 && movecontact

[State -1, 600]
type = ChangeState
value = 600
triggerall = command = "x"
triggerall = roundstate = 2
trigger1 = statetype = A && ctrl

[State -1, 600]
type = ChangeState
value = 600
triggerall = command = "y"
triggerall = roundstate = 2
trigger1 = statetype = A && ctrl

[State -1, 100]
type = ChangeState
value = 100
triggerall = command = "FF"
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl

[State -1, 105]
type = ChangeState
value = 105
triggerall = command = "BB"
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl

[State -1, AI 3100]
type = ChangeState
value = 3100
triggerall = AILevel > 0
triggerall = random < 4 * AILevel
triggerall = roundstate = 2
triggerall = power >= 3000
trigger1 = statetype != A && ctrl && p2bodydist x < 70 && p2statetype != A

[State -1, AI 3000]
type = ChangeState
value = 3000
triggerall = AILevel > 0
triggerall = random < 2 * AILevel
triggerall = roundstate = 2
triggerall = power >= 1000
trigger1 = statetype != A && ctrl && p2bodydist x < 60

[State -1, AI 3050]
type = ChangeState
value = 3050
triggerall = AILevel > 0
triggerall = random < 6 * AILevel
triggerall = roundstate = 2
triggerall = var(20) = 1 && var(21) = 0
trigger1 = statetype != A && ctrl && p2bodydist x < 60

[State -1, AI 700]
type = ChangeState
value = 700
triggerall = AILevel > 0
triggerall = random < 3 * AILevel
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl && p2movetype = A && p2bodydist x < 50

[State -1, AI 1000]
type = ChangeState
value = 1000
triggerall = AILevel > 0
triggerall = random < 3 * AILevel
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl && p2bodydist x < 40

[State -1, AI 1100]
type = ChangeState
value = 1100
triggerall = AILevel > 0
triggerall = random < 3 * AILevel
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl && p2bodydist x < 90

[State -1, AI 1300]
type = ChangeState
value = 1300
triggerall = AILevel > 0
triggerall = random < 2 * AILevel
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl && p2bodydist x > 90 && NumProjID(1300) = 0

[State -1, AI 1200]
type = ChangeState
value = 1200
triggerall = AILevel > 0
triggerall = random < 1 * AILevel
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl && p2bodydist x > 100 && NumProjID(1200) = 0

[State -1, AI 800]
type = ChangeState
value = 800
triggerall = AILevel > 0
triggerall = random < 4 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x < 12 && p2statetype != A

[State -1, AI 3000]
type = ChangeState
value = 3000
triggerall = AILevel > 0
triggerall = random < 40 * AILevel
triggerall = roundstate = 2
triggerall = power >= 1000
trigger1 = (stateno = 1000 || stateno = 1100 || stateno = 1200) && movehit

[State -1, AI 1000]
type = ChangeState
value = 1000
triggerall = AILevel > 0
triggerall = random < 70 * AILevel
triggerall = roundstate = 2
trigger1 = (stateno = 220 || stateno = 250 || stateno = 420 || stateno = 450) && movehit

[State -1, AI 270]
type = ChangeState
value = 270
triggerall = AILevel > 0
triggerall = random < 70 * AILevel
triggerall = roundstate = 2
trigger1 = stateno = 210 && movehit

[State -1, AI 220]
type = ChangeState
value = 220
triggerall = AILevel > 0
triggerall = random < 70 * AILevel
triggerall = roundstate = 2
trigger1 = (stateno = 210 || stateno = 240) && movehit

[State -1, AI 210]
type = ChangeState
value = 210
triggerall = AILevel > 0
triggerall = random < 70 * AILevel
triggerall = roundstate = 2
trigger1 = (stateno = 200 || stateno = 230) && movehit

[State -1, AI 410]
type = ChangeState
value = 410
triggerall = AILevel > 0
triggerall = random < 60 * AILevel
triggerall = roundstate = 2
trigger1 = (stateno = 400 || stateno = 430) && movehit

[State -1, AI 450]
type = ChangeState
value = 450
triggerall = AILevel > 0
triggerall = random < 60 * AILevel
triggerall = roundstate = 2
trigger1 = (stateno = 410 || stateno = 440) && movehit

[State -1, AI 640]
type = ChangeState
value = 640
triggerall = AILevel > 0
triggerall = random < 70 * AILevel
triggerall = roundstate = 2
trigger1 = (stateno = 600 || stateno = 630) && movehit

[State -1, AI 200]
type = ChangeState
value = 200
triggerall = AILevel > 0
triggerall = random < 6 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x < 40

[State -1, AI 210]
type = ChangeState
value = 210
triggerall = AILevel > 0
triggerall = random < 6 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x < 40

[State -1, AI 230]
type = ChangeState
value = 230
triggerall = AILevel > 0
triggerall = random < 6 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x < 40

[State -1, AI 240]
type = ChangeState
value = 240
triggerall = AILevel > 0
triggerall = random < 6 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x < 40

[State -1, AI 220]
type = ChangeState
value = 220
triggerall = AILevel > 0
triggerall = random < 6 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x < 40

[State -1, AI 250]
type = ChangeState
value = 250
triggerall = AILevel > 0
triggerall = random < 6 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x < 40

[State -1, AI 260]
type = ChangeState
value = 260
triggerall = AILevel > 0
triggerall = random < 2 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x < 35 && p2statetype = C

[State -1, AI 400]
type = ChangeState
value = 400
triggerall = AILevel > 0
triggerall = random < 4 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = C && ctrl && p2bodydist x < 40

[State -1, AI 430]
type = ChangeState
value = 430
triggerall = AILevel > 0
triggerall = random < 4 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = C && ctrl && p2bodydist x < 50

[State -1, AI 450]
type = ChangeState
value = 450
triggerall = AILevel > 0
triggerall = random < 3 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = C && ctrl && p2bodydist x < 55

[State -1, AI 420]
type = ChangeState
value = 420
triggerall = AILevel > 0
triggerall = random < 5 * AILevel
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl && p2statetype = A && p2bodydist x < 50

[State -1, AI 600]
type = ChangeState
value = 600
triggerall = AILevel > 0
triggerall = random < 5 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = A && ctrl && p2bodydist x < 40

[State -1, AI 630]
type = ChangeState
value = 630
triggerall = AILevel > 0
triggerall = random < 5 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = A && ctrl && p2bodydist x < 50

[State -1, AI 100]
type = ChangeState
value = 100
triggerall = AILevel > 0
triggerall = random < 3 * AILevel
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x > 120

[State -1, AI walk]
type = ChangeState
value = 20
triggerall = AILevel > 0
triggerall = roundstate = 2
trigger1 = statetype = S && ctrl && p2bodydist x > 60 && random < 40 * AILevel

[State -1, AI guard]
type = ChangeState
value = 120
triggerall = AILevel > 0
triggerall = roundstate = 2
trigger1 = statetype != A && ctrl && p2movetype = A && p2bodydist x < 70 && random < 50 * AILevel
