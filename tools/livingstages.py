#!/usr/bin/env python3
"""
QuantumAI Arena — livingstages: what moves in every painting, and how.

The Red Sea came first (spec_redsea in hdstageforge.py); this file gives every other stage the same six effects,
each made for its own picture:
  ocean waves / flowing things   water, lava, fire, falling dust, accretion discs: carried along by a flow map
  volumetric clouds              skies, smoke and nebulae drifting inside their own outline
  god rays                       beams from the painting's own light, through its moving clouds
  vapor                          ray-marched mist, smoke, haze or blown sand
  particle simulation            embers, sparks, rain, sand, petals, feathers, splashes
  anamorphic lens                light streaks on the brightest lights
Positions are painting pixels. hdstageforge.py (arcade) and hdbrawl.py (Brawl Room) hang the result on their layers.
"""
import numpy as np, cv2
import stagefx as F
from stagefx import DS

class Scene:
    def __init__(s, img, a):
        s.rgb = np.asarray(img.convert("RGB")); s.a = a; s.H, s.W = a.shape[:2]; s.k = s.W / 2576; s.areas = []; s.water = s.zero(); s.sky = s.zero(); s.skyg = None; s.sway = s.zero(); s.glow = s.zero(); s.base = None
        import hdstageforge as H; s.M = H; s.lum = s.q(a @ np.float32([.299, .587, .114]) / 255); s.veils = []; s.flares = []; s.spots = []; s.rest = (); s.front = None; s.flash = []
    def zero(s): return np.zeros((s.H // DS, s.W // DS), np.float32)
    def q(s, m): return cv2.resize(m.astype(np.float32), (s.W // DS, s.H // DS), interpolation=cv2.INTER_AREA)
    def P(s, *pts): return F.poly((s.H, s.W), pts)
    def box(s, *b, soft=0):
        m = s.zero()
        for x0, y0, x1, y1 in b: m[max(0, int(y0 / DS)):int(y1 / DS), max(0, int(x0 / DS)):int(x1 / DS)] = 1
        return cv2.GaussianBlur(m, (0, 0), soft / DS) if soft else m
    def fire(s, lo, *boxes, grow=5):
        """the painting's own flames or lava inside these boxes, a little wider than drawn so tips can lick out"""
        m = s.q(s.M.mask_fire(s.a, lo)) * s.box(*boxes); return s.grown(m, grow)
    def bright(s, lo, *boxes, sat=.3, grow=5):
        h, S, v = s.M.hsv(s.a); return s.grown(s.q(s.M.smooth(v, lo, lo + .25) * s.M.smooth(S, sat, sat + .2)) * s.box(*boxes), grow)
    def grown(s, m, grow): return cv2.GaussianBlur(cv2.dilate((m > .22).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow))), (0, 0), 1.3)
    def leaves(s, m):
        h, S, v = s.M.hsv(s.a); g = s.q(s.M.smooth(h, 50, 70) * (1 - s.M.smooth(h, 165, 185)) * s.M.smooth(S, .12, .3)); return cv2.GaussianBlur((g > .3).astype(np.float32), (0, 0), 4) * m
    def flow(s, m, guides, follow=.75): s.areas.append((m, guides, follow)); s.water = np.maximum(s.water, m)
    def clouds(s, m, guides, follow=.5, soft=6, away=None):
        """sky or smoke that drifts inside its outline; `away` = things in front of it that must stay still"""
        if away is not None: m = m * (1 - np.clip(cv2.dilate(away, np.ones((5, 5), np.uint8)), 0, 1))
        m = cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5), np.uint8), borderType=cv2.BORDER_REPLICATE), (0, 0), soft) * (m > .02); s.sky = np.maximum(s.sky, m); s.areas.append((m, guides, follow))
    def spin(s, cx, cy, ratio, tilt, speed, r0, power=.6, way=1):
        """circling flow in a tilted disc (ratio = short/long side, tilt in degrees)"""
        yy, xx = np.mgrid[0:s.H // DS, 0:s.W // DS].astype(np.float32) * DS; t = np.radians(tilt); c, n = np.cos(t), np.sin(t); x, y = (xx - cx) * c + (yy - cy) * n, (-(xx - cx) * n + (yy - cy) * c) / ratio
        r = np.hypot(x, y) + 1; sp = way * speed * np.clip((r0 / r) ** power, .3, 1.5); u, v = y / r * sp, -x / r * sp * ratio; return u * c - v * n, u * n + v * c
    # layers in front of the painting
    def vapor(s, mid, half, dens, col, drift=.02, size=1.0, shade=.45, delta=None, light=None, airy=0):
        x, y = light or s.light; s.veils.append(("vapor%d" % len(s.veils), ("vapor", [s.W / s.H, dens, x / s.W, y / s.H, drift, mid, half, size, *col, shade, 0, airy], (900, 2), None), delta))
    def motes(s, wind, cell, size, many, kind, col, wander=.6, twinkle=.4, depths=3, solid=0, fade=0, delta=None):
        k = s.k; s.veils.append(("motes%d" % len(s.veils), ("motes", [s.W, s.H, wind[0] * k, wind[1] * k, cell * k, max(size * k, .9), many, kind, *col, wander, twinkle, depths, solid, fade], None, None), delta))
    def spray(s, spots, col, wind=0, gravity=560):
        s.spots = [(x, y, p) for x, y, p in spots]; s.veils.append(("spray%d" % len(s.veils), ("spray", [s.W, s.H, len(spots), wind, *col, gravity], (900, 3), None), None))
    def shine(s, x, y, beams, col, glow, round=0, pulse=0, run=300):
        s.light = (x, y); s.beam = (beams, col, round, pulse, run); s.glow = np.clip(glow, 0, 1)
    def bolts(s, poly, lo=.7, grow=9):
        """painted lightning taken out of the sky, so it strikes on the flashes instead of hanging there"""
        m = (s.M.mask_white(s.a, lo, .3) > .12).astype(np.uint8) * (cv2.resize(poly, (s.W, s.H)) > .5).astype(np.uint8); m = cv2.dilate(m, np.ones((grow, grow), np.uint8))
        from PIL import Image; w = (1 - m).astype(np.float32); src = s.rgb.astype(np.float32); out, left = src.copy(), m.astype(np.float32)[..., None]
        fill = np.zeros_like(src); got = np.zeros_like(left)                 # filled with the soft average of the clouds around it
        for sg in (9, 22, 50):
            d = cv2.GaussianBlur(w, (0, 0), sg)[..., None]; f = cv2.GaussianBlur(src * w[..., None], (0, 0), sg) / np.maximum(d, 1e-3); k = np.clip(d * 6 - .3, 0, 1) * (1 - got); fill += f * k; got += k
        edge = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2)[..., None]; edge = np.maximum(edge, left); out = src * (1 - edge) + (fill / np.maximum(got, 1e-3)) * edge
        s.base = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); return m
    def done(s, swell=0, sway=(0, 1), sky=1.0, flow=1.0):
        W, H = s.W, s.H; U, V = F.flow(s.rgb if s.base is None else np.asarray(s.base), s.areas) if s.areas else (s.zero(), s.zero()); enc = lambda x: .50196 + x / F.VMAX / 2; beams, col, rnd, pulse, run = s.beam
        still = 1 - np.clip(s.water, 0, 1)
        data = [(900, 0, F.pack(enc(U), enc(V), np.clip(s.water, 0, 1))), (900, 1, F.pack(s.sky * still, s.glow, s.front if s.front is not None else np.clip(s.sway, 0, 1) * still)), (900, 2, F.tiling_noise())]
        if s.spots:
            em = np.zeros((1, 16, 4), np.uint8); em[..., 3] = 255
            for i, (x, y, p) in enumerate(s.spots): em[0, i, :3] = round(x / W * 255), round(y / H * 255), round(p * 255)
            data.append((900, 3, np.repeat(np.repeat(em, 8, 0), 8, 1)))
        o = dict(data=data, living=("living", [s.light[0] / W, s.light[1] / H, beams, swell, W, H, flow, sky, *col, *sway, rnd, pulse, run], (900, 0), (900, 1)), veils=s.veils, rest=s.rest, flares=s.flares, flash=s.flash)
        if s.base is not None: o["base"] = s.base
        return o

EMBER = (1.0, .52, .14)
def embers(s, wind=(35, -115), many=.55, size=3.6, cell=170, col=EMBER, fade=.12): s.motes(wind, cell, size, many, 0, col, wander=.9, twinkle=.55, depths=4, fade=fade)
def up(*spots, v=110): return [(x, y, 0, -v) for x, y in spots]

# ── arcade and story stages ──
def ledger(s):
    core = s.q(s.M.mask_white(s.a, .86, .45)); s.shine(598, 948, .9, (.35, .85, 1), cv2.GaussianBlur(core, (0, 0), 7) * 1.4, round=1, pulse=1.1, run=420)
    s.vapor(.60, .20, .45, (.08, .30, .44), drift=.012, size=.8, shade=.35, airy=.9); s.vapor(.78, .07, .7, (.12, .40, .52), drift=.04, size=1.4, airy=.6)
    s.motes((18, -62), 190, 3.0, .55, 0, (.35, .9, 1), wander=.6, twinkle=.7, depths=4, fade=.1); s.rest = ("sparks",)
    s.flares = [([(2100, 318, 1.0), (598, 948, 1.0), (318, 372, .45), (1010, 610, .4)], (90, 190, 255), 150)]; return s.done()

def genesis(s):
    b = s.bolts(s.P((1340,200),(1760,200),(2140,620),(2140,1110),(1420,1080)))
    fount = s.fire(.5, (600, 540, 1130, 915)); lava = s.fire(.42, (150, 870, 1580, 1380), (1720, 1130, 1800, 1230)) * (1 - fount)
    s.flow(fount, [(870,860,0,-190),(870,700,0,-150),(870,600,0,-90),(760,700,-60,-90),(980,700,60,-90),(690,850,-50,50),(1060,850,50,50)], .4)
    s.flow(lava, [(820,900,-22,30),(650,950,-46,34),(500,1080,-40,40),(300,1250,-44,38),(1000,940,40,28),(1150,1030,42,38),(1350,1130,48,34),(1480,1210,40,14),(1760,1190,20,10)], .8)
    ridge = s.P((0,0),(2576,0),(2576,1000),(2440,1035),(2250,1055),(2130,1090),(1900,1060),(1640,1030),(1500,1035),(1240,985),(1180,945),(1080,915),(860,845),(780,850),(700,870),(560,920),(480,990),(330,1080),(0,1110))
    s.clouds(ridge, [(1000,100,10,-24),(700,300,-14,-20),(1300,300,24,-18),(1700,200,20,-8),(2100,300,14,2),(300,400,-10,-4),(100,800,-6,0),(2400,700,10,0),(1000,600,14,-36),(1250,600,26,-24),(1500,800,18,-10),(1200,800,28,-20),(820,450,-6,-34)], away=np.maximum(fount, lava))
    s.shine(870, 800, .9, (1, .45, .15), fount, round=1)
    s.vapor(.745, .05, .7, (.36, .24, .22), drift=.018, shade=.35); s.vapor(.80, .08, .8, (.36, .20, .15), drift=.045, size=1.4)
    embers(s, (45, -120), .42, 4.0); s.spray([(860,840,1.0),(835,835,.9),(890,842,.95),(870,840,.8),(1235,1015,.4),(1765,1200,.35)], (1, .60, .20), wind=24, gravity=430)
    s.rest = ("embers",); s.flares = [([(872, 850, .9)], (255, 150, 60), 70)]; s.flash = [(1620, 800, .8), (1905, 960, 1.0)]; return s.done()

def temple(s):
    fire = s.fire(.5, (1440, 30, 2340, 1115)); face = cv2.GaussianBlur(s.P((1480,400),(1640,360),(1780,440),(1800,600),(1700,760),(1540,740),(1470,600)), (0, 0), 8); fire = fire * (1 - face)
    s.flow(fire, [(1580,1020,0,-160),(1500,900,10,-125),(1620,880,20,-125),(1750,980,10,-110),(1640,480,20,-30),(1560,640,6,-30),(1780,400,70,-70),(1900,330,90,-60),(2100,250,90,-40),(2200,480,-20,-80),(2080,520,20,-90),(1950,640,60,-70),(1760,850,-10,-80),(2250,110,40,-60)], .6)
    sky = np.clip(s.P((0,0),(550,0),(545,60),(470,190),(240,530),(230,650),(0,610)) + s.P((600,0),(2576,0),(2576,690),(2480,690),(2420,650),(2300,680),(2150,700),(2000,750),(1820,800),(1400,770),(1300,780),(1300,270),(620,70)), 0, 1)
    smoke = s.P((1245,700),(1330,690),(1390,860),(1400,990),(1300,980),(1235,850)); lion = cv2.dilate(s.fire(.4, (1430, 20, 2360, 1115)), np.ones((9, 9), np.uint8))
    s.clouds(sky, [(100,200,11,-2),(400,60,13,0),(900,20,15,2),(1400,150,13,4),(1900,60,18,0),(2400,200,14,-2),(2400,600,11,0),(1400,500,9,-4)], away=lion); s.clouds(smoke, [(1310,850,-12,-46),(1280,720,-14,-34)], away=lion)
    s.shine(1600, 760, 1.0, (1, .62, .25), np.maximum(fire, face), round=1)
    s.vapor(.70, .07, .5, (.86, .62, .44), drift=.02); s.vapor(.82, .06, .45, (.90, .66, .42), drift=.05, size=1.5)
    embers(s, (30, -120), .6, 3.8, col=(1, .62, .2)); s.rest = ("embers",); s.flares = [([(1590, 1000, .9), (1585, 560, .35)], (255, 170, 80), 60)]; return s.done()

def vault(s):
    gap = s.P((1238,300),(1366,300),(1372,1150),(1234,1150)); gap = cv2.GaussianBlur(gap, (0, 0), 2); falls = s.fire(.45, (190, 880, 660, 1245), (1850, 960, 2550, 1300))
    s.flow(gap, [(1300,1100,0,-180),(1300,700,0,-130),(1300,350,0,-80)], .3)
    s.flow(falls, [(260,1000,0,135),(505,1070,0,135),(2290,1090,0,135),(430,920,10,70),(260,1210,18,4),(600,1200,24,3),(420,1215,20,2),(2100,1235,-24,6),(2300,1250,-20,4),(2480,1200,14,0),(1930,1250,-26,4)], .6)
    smoke = np.clip(s.P((430,60),(720,120),(700,900),(620,980),(560,930),(420,850),(300,820),(190,790),(330,420)) + s.P((1960,120),(2180,180),(2330,480),(2470,740),(2390,880),(2230,980),(1990,980),(1950,500)) + s.P((960,0),(1700,0),(1640,140),(1400,130),(1200,120),(970,140)), 0, 1)
    s.clouds(smoke, [(400,600,6,-30),(600,300,8,-26),(2150,600,-6,-30),(2250,850,-8,-34),(1300,60,0,-24),(550,850,4,-34)], away=falls)
    s.sway = cv2.GaussianBlur(s.box((1130, 160, 1480, 1180)), (0, 0), 14) * (1 - gap)
    s.shine(1302, 900, 1.15, (1, .34, .11), np.maximum(gap, falls * .8), round=1)
    s.vapor(.58, .20, .38, (.42, .12, .07), drift=.012, size=.9, shade=.3); s.vapor(.82, .08, .85, (.62, .17, .07), drift=.04, size=1.4, shade=.35)
    embers(s, (20, -130), .7, 4.0, col=(1, .42, .1)); s.spray([(268,1175,.5),(520,1180,.5),(2300,1185,.55),(1300,1150,.5)], (1, .52, .16), gravity=420)
    s.rest = ("embers", "smoke"); s.flares = [([(1302, 1040, .8), (262, 1175, .35), (2298, 1190, .4)], (255, 110, 50), 80)]; return s.done(sway=(1.6, 5.5))

def mempool(s):
    lamps = s.q(s.M.mask_white(s.a, .85, .35)) * s.box((0, 440, 2576, 780)); s.shine(1372, 600, 1.4, (.62, .92, 1), cv2.GaussianBlur(lamps, (0, 0), 5) * 1.6, pulse=.55, run=560)
    s.vapor(.62, .14, .4, (.40, .62, .72), drift=.012, size=.9); s.vapor(.86, .08, .8, (.46, .66, .76), drift=.045, size=1.4)
    s.motes((16, 9), 200, 2.4, .6, 0, (.62, .92, 1), wander=1, twinkle=.6, depths=4); s.rest = ("dust",)
    s.flares = [([(1372, 708, .75), (260, 708, .6), (2400, 708, .6)], (120, 215, 255), 130)]; return s.done()

SAND = (.84, .68, .47)
def desert(s):
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2576,140),(2500,230),(2300,240),(2220,330),(2180,430),(2140,400),(2140,180),(1990,160),(1860,200),(1840,330),(1850,440),(1800,480),(1700,520),(1600,480),(1500,450),(1350,470),(1200,440),(1040,430),(980,380),(930,330),(760,340),(700,390),(610,320),(540,270),(470,180),(320,160),(180,190),(0,190)))
    s.clouds(sky, [(300,60,16,0),(900,150,18,0),(1500,100,20,0),(2300,100,18,0),(1640,470,12,-18),(1760,380,18,-12)], away=s.box((1840, 140, 2150, 520)))
    s.sway = s.box((980, 540, 1760, 800), soft=40) * .9; s.shine(1800, -30, 1.1, (1, .90, .70), cv2.GaussianBlur(s.lum * s.box((1200, 0, 2400, 260)), (0, 0), 6))
    s.vapor(.52, .06, .55, (.90, .78, .60), drift=.05); s.vapor(.68, .045, .8, SAND, drift=.17, size=1.2); s.vapor(.90, .06, .75, SAND, drift=.34, size=1.5, delta=(.34, .4))
    s.motes((520, 26), 95, 1.3, .55, 1, (.98, .84, .60), wander=.5, twinkle=.2, depths=3, solid=.6, fade=.55); s.rest = ("sand", "dust"); return s.done(sway=(1.7, 5))

def eden(s):
    sky = F.cut(s.rgb, np.clip(s.P((330,0),(560,0),(530,60),(500,130),(530,180),(640,205),(640,250),(560,235),(520,225),(480,240),(430,240),(400,215),(350,180),(335,120)) + s.P((830,0),(1110,0),(1050,60),(1010,110),(1000,165),(955,185),(915,135),(880,180),(850,195),(870,130),(860,60)), 0, 1), band=5)
    moon = s.box((432, 20, 530, 115)); s.clouds(sky, [(400,100,-6,0),(560,220,5,-1),(900,40,7,0),(1000,90,7,1),(450,190,-5,0)], away=moon)
    fall = s.P((777,320),(829,320),(838,396),(770,396)); pond = np.clip(s.P((610,500),(660,470),(760,458),(860,460),(950,488),(1000,520),(1000,552),(560,552),(590,520)) + s.P((500,470),(520,452),(600,425),(700,398),(770,393),(850,396),(820,412),(700,420),(610,440),(570,458)), 0, 1)
    s.flow(cv2.GaussianBlur(fall, (0, 0), 1), [(803,360,0,85)], .2); s.flow(cv2.GaussianBlur(pond, (0, 0), 1.5) * (1 - fall), [(700,405,-26,7),(560,445,-24,7),(800,510,7,1),(650,520,6,1),(950,520,7,0)], .4)
    crown = np.clip(s.P((515,110),(560,40),(650,8),(780,12),(850,60),(868,140),(790,190),(640,185),(545,180)) + s.P((0,0),(330,0),(375,120),(330,160),(385,260),(360,350),(230,360),(180,300),(0,220)) + s.P((1060,0),(1376,0),(1376,240),(1230,300),(1240,340),(1050,340),(1040,250),(1010,170),(1020,110)), 0, 1); s.sway = s.leaves(crown)
    s.shine(482, 66, 1.5, (1, .86, .70), cv2.GaussianBlur(s.lum * s.box((340, 0, 640, 200)), (0, 0), 6))
    s.vapor(.52, .06, .55, (.66, .74, .84), drift=.012); s.vapor(.66, .05, .45, (.86, .82, .78), drift=.03, size=1.3)
    s.motes((8, -16), 230, 4.4, .5, 0, (1, .92, .5), wander=1, twinkle=.9, depths=3); s.motes((44, 46), 330, 5.0, .36, 2, (1, .78, .86), wander=1, twinkle=0, depths=3, solid=1)
    s.spray([(792,392,.30),(816,392,.30)], (.86, .95, 1), gravity=420); s.rest = ("fireflies", "petals"); s.flares = [([(482, 66, .45), (866, 534, .35)], (190, 225, 255), 170)]; return s.done(swell=2.4, sway=(1.5, 1.1))

def heaven(s):
    sky = np.clip(s.P((0,0),(960,0),(940,180),(880,260),(850,420),(780,560),(740,700),(680,840),(660,980),(560,1050),(300,1080),(0,1070)) + s.P((1620,0),(2576,0),(2576,1070),(2250,1080),(2000,1040),(1920,970),(1900,800),(1800,580),(1740,420),(1700,260),(1640,180)), 0, 1)
    s.clouds(sky, [(200,300,-14,-3),(600,200,-16,-4),(500,700,-13,-2),(2000,300,14,-3),(2400,600,15,-2),(2100,900,12,0),(300,1000,-10,0),(1750,120,14,-6),(850,100,-14,-6)], soft=12)
    sea = cv2.GaussianBlur(s.P((250,1115),(2340,1115),(2576,1240),(2576,1438),(0,1438),(0,1240)), (0, 0), 10); s.flow(sea, [(1288,1200,0,18),(500,1250,-16,9),(2050,1250,16,9),(1288,1400,0,22),(100,1400,-14,8),(2450,1400,14,8)], .3)
    s.shine(1288, 375, 1.7, (1, .92, .70), cv2.GaussianBlur(s.lum ** 2 * s.box((1040, 0, 1540, 760)), (0, 0), 8), round=1)
    s.vapor(.70, .045, .6, (1, .97, .95), drift=.018, shade=.85); s.vapor(.86, .08, .7, (1, .97, .95), drift=.035, size=1.4, shade=.88)
    s.motes((4, -26), 200, 3.2, .55, 0, (1, .95, .74), wander=.8, twinkle=.9, depths=4); s.motes((18, 52), 360, 7.5, .36, 2, (1, .99, .97), wander=1, twinkle=0, depths=3, solid=1)
    s.rest = ("sparkles", "mist"); s.flares = [([(1288, 380, 1.0)], (255, 225, 160), 190)]; return s.done(swell=5)

def horizon(s):
    yy, xx = np.mgrid[0:s.H // DS, 0:s.W // DS].astype(np.float32) * DS; t = np.radians(-17); x, y = (xx - 1355) * np.cos(t) + (yy - 690) * np.sin(t), -(xx - 1355) * np.sin(t) + (yy - 690) * np.cos(t); r = np.hypot(x, y / .47)
    comet = s.box((800, 940, 1010, 1200), soft=20); disc = cv2.GaussianBlur(((s.lum > .13) | (r < 640)).astype(np.float32), (0, 0), 2) * np.clip((1010 - r) / 160, 0, 1) * (cv2.GaussianBlur(s.lum, (0, 0), 1.2) > .05) * (1 - np.clip(comet * 1.5, 0, 1)); disc = cv2.GaussianBlur(disc, (0, 0), 1.5)
    s.flow(disc, s.spin(1355, 690, .47, -17, 175, 330, .6), .7); s.shine(1355, 700, .9, (1, .58, .28), disc * (s.lum > .3), round=1)
    s.vapor(.45, .42, .32, (.32, .18, .42), drift=.008, size=.7, shade=.3, airy=1); s.motes((-7, 2), 150, 2.0, .55, 0, (.86, .92, 1), wander=.1, twinkle=1, depths=2); s.motes((70, -22), 230, 2.8, .4, 0, (1, .66, .34), wander=.7, twinkle=.5, depths=3)
    s.rest = ("dust",); s.flares = [([(340, 740, .8), (1045, 312, .6), (1945, 345, .7), (2325, 566, .7), (1500, 1195, .4)], (190, 200, 255), 140)]; return s.done()

def sinai(s):
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2576,390),(2450,430),(2330,480),(2250,480),(2130,550),(2060,490),(1900,430),(1790,470),(1740,380),(1650,340),(1590,290),(1520,210),(1410,230),(1330,220),(1290,195),(1110,195),(1010,240),(960,360),(890,330),(700,380),(560,440),(380,530),(240,510),(200,420),(0,395)))
    s.clouds(sky, [(200,100,14,2),(600,150,14,0),(900,80,16,-6),(1060,120,6,-30),(1430,150,18,-26),(1600,80,26,-12),(2000,150,20,0),(2400,300,16,2),(1450,30,24,-16)], away=s.box((1120, 95, 1310, 215)))
    f = s.fire(.5, (870, 1050, 990, 1150), (1600, 1050, 1730, 1150), (970, 950, 1090, 1030), (1500, 950, 1610, 1030), (1040, 170, 1130, 260), (1320, 290, 1410, 390)); s.flow(f, up((925,1110),(1662,1110),(1030,990),(1550,990)) + up((1090,220),(1370,340), v=60), .3)
    s.sway = cv2.GaussianBlur(np.clip(s.P((0,640),(360,610),(560,640),(760,690),(1170,790),(1170,865),(780,830),(400,790),(0,745)) + s.P((1430,800),(1900,770),(2050,620),(2576,650),(2576,740),(2060,800),(1800,850),(1430,865)), 0, 1), (0, 0), 3)
    s.shine(430, -30, 1.8, (1, .92, .78), cv2.GaussianBlur(np.clip(s.lum * 1.5 - .3, 0, 1) * s.box((60, 0, 1000, 400)), (0, 0), 6))
    s.vapor(.42, .06, .5, (.74, .64, .56), drift=.015); s.vapor(.82, .07, .55, (.68, .52, .39), drift=.06, size=1.4)
    embers(s, (45, -75), .42, 3.4, col=(1, .62, .24), fade=.6); s.rest = ("smoke", "embers"); s.flares = [([(1188, 160, .9)], (110, 160, 255), 120)]; s.flash = "sky"; return s.done(sway=(1.2, 3.2))

def babylon(s):
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2576,300),(2480,350),(2430,360),(2400,405),(2000,400),(1560,400),(1530,330),(1440,260),(1400,120),(1230,105),(1200,230),(1120,250),(1080,380),(1000,405),(700,385),(560,395),(150,405),(140,330),(0,310)))
    s.clouds(sky, [(200,100,16,0),(700,150,18,-1),(1100,60,16,-2),(1700,80,18,0),(2100,200,18,0),(2450,80,16,0),(500,300,12,0),(1900,340,12,0)])
    f = s.fire(.5, (10, 900, 240, 1060), (2370, 890, 2570, 1060), (520, 990, 620, 1050), (1030, 990, 1120, 1050), (1460, 990, 1550, 1050), (1960, 990, 2050, 1050)); s.flow(f, up((120,1000),(2470,1000), v=150) + up((570,1025),(1075,1025),(1505,1025),(2005,1025), v=90), .3)
    s.sway = cv2.GaussianBlur(np.clip(s.P((0,760),(200,770),(560,880),(590,950),(250,910),(0,860)) + s.P((995,850),(1580,850),(1580,935),(995,935)) + s.P((1960,920),(2150,850),(2576,700),(2576,840),(2160,930),(1980,955)), 0, 1), (0, 0), 3)
    s.shine(2060, -40, 1.1, (1, .86, .60), cv2.GaussianBlur(s.lum * s.box((1500, 0, 2576, 380)), (0, 0), 6))
    s.vapor(.34, .05, .5, (.95, .84, .66), drift=.012); s.vapor(.80, .06, .6, SAND, drift=.10, size=1.3)
    embers(s, (50, -90), .36, 3.2, col=(1, .64, .26), fade=.85); s.motes((120, 6), 150, 1.8, .5, 0, (1, .88, .64), wander=.8, twinkle=.4, depths=3, fade=.7); s.rest = ("dust", "embers"); s.flares = [([(118, 1000, .5), (2470, 1000, .5)], (255, 180, 90), 50)]; return s.done(sway=(1.2, 3.4))

def egypt(s):
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2480,110),(2370,170),(2350,300),(2310,330),(2310,280),(2140,275),(2100,310),(2030,420),(2010,600),(1960,610),(1950,380),(1930,335),(1910,380),(1900,560),(1820,500),(1600,315),(1560,380),(1400,500),(1330,580),(1250,570),(1180,510),(1120,470),(1060,510),(1050,630),(980,630),(920,545),(860,505),(760,590),(660,595),(650,380),(630,340),(610,390),(600,560),(580,390),(430,270),(290,280),(280,330),(230,200),(0,40)))
    s.clouds(sky, [(400,150,16,0),(900,250,18,0),(1300,150,20,0),(1700,200,20,0),(2200,120,18,0),(1950,420,16,-10),(800,480,14,0)])
    f = s.fire(.5, (800, 800, 960, 985), (1000, 925, 1070, 985), (1505, 925, 1585, 985)); s.flow(f, up((875,930), v=165) + up((1035,960),(1545,960), v=90), .3)
    s.sway = cv2.GaussianBlur(np.clip(s.P((0,600),(140,610),(180,660),(430,700),(430,740),(0,740)) + s.P((610,720),(1050,740),(1060,840),(620,820)) + s.P((1060,770),(1230,800),(1210,850),(1060,850)) + s.P((1370,800),(1900,730),(2000,740),(2000,830),(1370,850)) + s.P((2200,740),(2576,600),(2576,740),(2300,780)), 0, 1), (0, 0), 3)
    s.shine(470, -30, 1.2, (1, .90, .70), cv2.GaussianBlur(s.lum * s.box((0, 0, 1200, 420)), (0, 0), 6))
    s.vapor(.40, .06, .5, (.93, .82, .64), drift=.03); s.vapor(.72, .045, .7, SAND, drift=.15, size=1.2); s.vapor(.90, .06, .75, SAND, drift=.30, size=1.5, delta=(.34, .4))
    s.motes((480, 20), 100, 1.3, .5, 1, (1, .86, .62), wander=.5, twinkle=.2, depths=3, solid=.6, fade=.55); embers(s, (90, -90), .32, 3.0, col=(1, .64, .26), fade=.85); s.rest = ("sand", "dust"); s.flares = [([(875, 940, .55)], (255, 180, 90), 50)]; return s.done(sway=(1.2, 3.4))

def coliseum(s):
    f = s.fire(.45, (700, 920, 800, 985), (1000, 910, 1070, 965), (1480, 885, 1555, 940), (1940, 885, 2010, 940)); s.flow(f, up((748,960),(1036,940),(1518,915),(1973,915), v=90), .3)
    crowd = np.clip(s.P((0,440),(330,520),(380,620),(520,780),(0,780)) + s.P((0,120),(500,270),(1000,430),(1550,480),(2100,440),(2576,240),(2576,330),(2100,520),(1550,530),(1000,490),(500,360),(0,250)) + s.P((900,560),(1200,620),(1540,680),(1540,820),(1260,820),(1180,780),(920,760)) + s.P((1960,640),(2576,470),(2576,800),(2020,820)), 0, 1)
    cloth = s.P((380,0),(700,0),(900,110),(1300,180),(1700,180),(2100,110),(2400,0),(2576,0),(2576,20),(2300,160),(1900,280),(1500,320),(1100,280),(800,190),(520,80)); s.sway = cv2.GaussianBlur(np.maximum(crowd * .55, cloth), (0, 0), 4)
    s.shine(1520, -80, 2.0, (1, .93, .78), cv2.GaussianBlur(np.clip(s.lum * 1.6 - .5, 0, 1) * s.box((640, 0, 2400, 210)), (0, 0), 5))
    s.vapor(.50, .18, .35, (.86, .76, .60), drift=.010, size=.9); s.vapor(.84, .06, .6, SAND, drift=.07, size=1.4)
    s.motes((12, -8), 180, 2.4, .65, 0, (1, .90, .68), wander=1, twinkle=.5, depths=4); s.rest = ("dust",); return s.done(sway=(2.0, 2.2))

def sodom(s):
    angels = cv2.dilate((s.lum > .50).astype(np.float32), np.ones((7, 7), np.uint8)) * s.box((1240, 0, 2440, 600)); city = s.fire(.5, (1290, 580, 2340, 900)); br = s.fire(.5, (150, 790, 290, 945), (2300, 770, 2440, 945))
    s.flow(city, [(1400,760,6,-80),(1680,700,8,-110),(1900,700,4,-100),(2130,680,10,-130),(2250,760,8,-100),(1930,860,0,-70)], .4); s.flow(br, up((215,880),(2365,870), v=140), .3)
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2576,610),(2400,630),(2300,560),(1500,590),(1250,560),(1160,550),(1010,550),(970,360),(890,330),(820,390),(790,500),(740,480),(650,430),(500,450),(400,330),(310,270),(230,320),(170,330),(0,260)))
    s.clouds(sky, [(300,100,14,0),(900,150,16,-2),(1300,100,14,-4),(2200,400,14,-28),(2450,450,10,-28),(1700,520,6,-22),(2480,150,10,-16),(1300,480,10,-2),(1600,60,12,-6)], away=np.maximum(angels, city))
    s.shine(1925, 240, 1.7, (1, .84, .50), cv2.GaussianBlur(angels * s.lum, (0, 0), 4))
    s.vapor(.43, .07, .4, (.40, .23, .17), drift=.02, shade=.3); s.vapor(.84, .07, .6, (.42, .31, .27), drift=.045, size=1.4)
    s.motes((-150, 620), 250, 1.9, .34, 1, (1, .52, .17), wander=.4, twinkle=.2, depths=3); embers(s, (45, -85), .5, 3.6); s.rest = ("smoke", "embers"); s.flares = [([(1925, 235, .9), (1440, 330, .5), (2330, 330, .5)], (255, 215, 130), 130)]; return s.done()

def jericho(s):
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2576,220),(2460,240),(2280,300),(2260,190),(2200,80),(2160,60),(2000,130),(1950,210),(1900,250),(1880,420),(1820,415),(1690,410),(1600,470),(1480,470),(1400,445),(1300,420),(1260,340),(1160,295),(1010,340),(1000,510),(880,550),(700,590),(640,590),(630,515),(470,520),(450,680),(250,680),(160,650),(0,710)))
    s.clouds(sky, [(300,80,14,0),(700,150,16,0),(1200,100,18,-2),(1800,80,18,0),(120,500,10,-30),(340,350,12,-22),(880,450,14,-24),(1480,250,18,-26),(2400,120,16,-10),(1650,330,14,-12)])
    dust = cv2.GaussianBlur(s.P((640,840),(900,790),(1250,860),(1500,800),(1700,780),(1850,650),(1900,500),(1980,640),(2050,810),(2250,870),(2260,1000),(1900,1040),(1500,990),(1000,980),(700,950)), (0, 0), 9) * .95
    s.flow(dust, [(800,900,-28,-12),(1100,930,-18,-14),(1500,880,12,-26),(1750,800,-12,-36),(1900,700,0,-26),(2100,950,30,-10),(1700,1000,-22,-4)], .4); s.flow(s.fire(.5, (0, 690, 60, 780)), up((20,750), v=90), .3)
    s.shine(230, -30, 1.7, (1, .93, .78), cv2.GaussianBlur(np.clip(s.lum * 1.5 - .4, 0, 1) * s.box((0, 0, 900, 560)), (0, 0), 6))
    s.vapor(.62, .08, .95, (.86, .73, .56), drift=.025); s.vapor(.82, .07, .65, (.82, .68, .50), drift=.07, size=1.4)
    s.motes((14, 230), 260, 3.6, .20, 2, (.52, .40, .29), wander=.5, twinkle=0, depths=3, solid=1, fade=-.35); s.spray([(1900,930,.6),(1090,930,.5),(1520,930,.45),(1720,900,.5)], (.80, .67, .50), gravity=640)
    s.rest = ("dust", "debris"); s.flares = [([(345, 815, .6)], (255, 205, 110), 130)]; return s.done()

def ayinsoph(s):
    core = cv2.GaussianBlur(s.lum ** 2 * s.box((1100, 540, 1480, 910)), (0, 0), 7); s.shine(1288, 725, 1.7, (1, .86, .52), core * 1.4, round=1, pulse=1.0, run=330)
    s.vapor(.42, .45, .38, (.13, .18, .40), drift=.007, size=.7, shade=.3, airy=1); s.vapor(.84, .05, .5, (.60, .50, .30), drift=.025, size=1.3, airy=.6)
    s.motes((-3, 1), 130, 2.0, .55, 0, (.84, .90, 1), wander=.05, twinkle=1, depths=2); s.motes((4, -34), 210, 3.2, .5, 0, (1, .86, .50), wander=.8, twinkle=.7, depths=4, fade=.1)
    s.rest = ("motes", "stars"); s.flares = [([(1288, 725, 1.3), (2356, 562, .4), (1288, 95, .35)], (255, 215, 130), 170)]; return s.done()

ARCADE = {"ledger": ledger, "genesis": genesis, "third-heights": temple, "vault": vault, "mempool": mempool, "desert": desert, "eden": eden, "heaven": heaven, "rooftop": horizon, "sinai": sinai, "babylon": babylon, "egypt": egypt, "coliseum": coliseum, "sodom": sodom, "jericho": jericho, "ayinsoph": ayinsoph}

# ── Brawl Room ──
def skyledger(s):
    neb = s.P((0,340),(170,430),(480,500),(560,610),(700,670),(900,600),(1160,540),(1400,640),(1600,610),(1700,660),(2000,540),(2300,450),(2576,340),(2576,1438),(0,1438)); s.clouds(neb, [(300,600,7,-3),(700,900,8,2),(1200,700,-5,5),(1600,900,8,-4),(2200,800,9,-6),(1200,1200,6,3),(2300,1300,7,0)], .7, soft=14)
    s.shine(1165, 525, 1.0, (.72, .52, 1), cv2.GaussianBlur(np.clip(s.lum * 1.6 - .3, 0, 1) * s.box((820, 440, 1500, 760), soft=60), (0, 0), 6), round=1)
    s.vapor(.62, .26, .5, (.40, .16, .34), drift=.008, size=.7, shade=.3, airy=1); s.vapor(.78, .20, .4, (.10, .30, .36), drift=.012, size=.8, shade=.3, airy=1)
    s.motes((-4, 1), 130, 2.2, .6, 0, (.86, .92, 1), wander=.05, twinkle=1, depths=2); s.flares = [([(950, 145, .7), (1057, 270, .7), (2250, 330, .7), (1958, 435, .6), (1165, 525, 1.0), (540, 1190, .7), (2370, 1355, .6)], (170, 190, 255), 150)]; s.rest = ("dust",); return s.done()

def bastion(s):
    slime = cv2.GaussianBlur(s.P((410,1310),(560,1282),(1000,1290),(1300,1275),(1700,1298),(2050,1298),(2170,1400),(2180,1438),(370,1438)), (0, 0), 3); s.flow(slime, [(600,1360,16,3),(1200,1360,18,0),(1800,1360,14,2)], .4)
    s.flow(s.bright(.5, (165, 110, 245, 225), (335, 180, 395, 275), (1015, 545, 1075, 645), (1535, 555, 1595, 655), (2075, 680, 2145, 785), (2335, 140, 2415, 255), (2415, 690, 2485, 795), (0, 690, 85, 795)), up((205,180),(365,240),(1045,610),(1563,620),(2110,740),(2375,210),(2450,750),(40,750), v=95), .3)
    s.clouds(s.P((560,1262),(700,1100),(1000,1040),(1250,1090),(1330,1070),(1500,1090),(1560,1262)), [(900,1150,6,-30),(1300,1150,-4,-28)], soft=8)
    s.shine(1790, 260, 1.5, (.45, 1, .88), cv2.GaussianBlur(s.lum * s.box((1690, 80, 1890, 660)), (0, 0), 5) * 1.6)
    s.vapor(.50, .14, .4, (.14, .30, .36), drift=.010, size=.9, shade=.35); s.vapor(.88, .08, .9, (.22, .70, .20), drift=.03, size=1.4, shade=.4)
    s.motes((8, -46), 190, 3.4, .5, 0, (.55, 1, .48), wander=1, twinkle=.7, depths=4); s.spray([(700,1300,.45),(1350,1285,.5),(1660,1305,.45),(960,1300,.35)], (.62, 1, .40), gravity=620)
    s.flares = [([(1790, 330, .55), (205, 175, .35), (1045, 605, .4), (1563, 615, .4), (2450, 745, .35)], (150, 255, 220), 90)]; s.rest = ("wisps",); return s.done(swell=6)

def canopy(s):
    s.flow(cv2.GaussianBlur(np.clip(s.P((2300,520),(2395,520),(2415,770),(2270,790)) + s.P((830,390),(940,390),(945,600),(850,630)), 0, 1), (0, 0), 3) * .9, [(2345,650,0,100),(890,500,0,70)], .2)
    s.sway = s.leaves(np.ones_like(s.lum)); s.shine(1400, 60, 1.9, (1, .86, .50), cv2.GaussianBlur(np.clip(s.lum * 1.5 - .35, 0, 1) * s.box((950, 0, 1850, 620)), (0, 0), 6))
    s.vapor(.52, .10, .5, (.74, .74, .56), drift=.012); s.vapor(.90, .11, .9, (.50, .60, .54), drift=.03, size=1.3)
    s.motes((12, -10), 190, 2.8, .55, 0, (1, .92, .56), wander=1, twinkle=.6, depths=4); s.motes((64, 74), 380, 7.0, .36, 2, (.50, .66, .24), wander=1, twinkle=0, depths=3, solid=1)
    s.flares = [([(1395, 130, .5), (2178, 262, .3), (1712, 735, .3)], (255, 220, 140), 160)]; s.rest = ("pollen", "leaves"); return s.done(sway=(2.2, 1.2))

def citadel(s):
    s.bolts(np.clip(s.P((860,480),(900,320),(1000,170),(1080,150),(1130,190),(1110,560),(1050,560)) + s.P((1550,340),(1700,320),(1800,450),(1870,680),(1560,660)), 0, 1), lo=.62)
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2576,170),(2420,190),(2200,400),(2000,470),(1840,470),(1820,630),(1740,680),(1480,680),(1460,730),(1370,690),(1370,530),(960,530),(930,470),(700,470),(690,590),(480,590),(480,170),(380,70),(60,70),(0,130)))
    tornado = cv2.GaussianBlur(s.P((1130,0),(1560,0),(1545,150),(1500,330),(1470,520),(1450,740),(1400,760),(1365,690),(1330,480),(1230,320),(1170,150)), (0, 0), 7) * sky
    s.clouds(sky * (1 - np.clip(tornado * 1.6, 0, 1)), [(600,100,24,3),(800,350,20,0),(1000,60,26,4),(1700,200,26,-6),(2100,100,26,0),(2450,60,24,3),(600,450,18,2),(1680,520,18,0)])
    s.flow(tornado, [(1250,60,95,10),(1400,60,95,-20),(1330,250,100,16),(1480,250,60,-60),(1400,450,95,8),(1420,680,80,6)], .55)
    s.flow(s.fire(.5, (2300, 190, 2400, 285), (600, 970, 680, 1065), (2140, 950, 2220, 1015), (2410, 1010, 2490, 1095), (2030, 815, 2075, 865)), up((2350,250),(640,1030),(2180,990),(2448,1060),(2050,845), v=120), .3)
    s.shine(1070, 120, 1.0, (.70, .82, 1), cv2.GaussianBlur(np.clip(s.lum * 1.7 - .35, 0, 1) * s.box((760, 0, 1800, 520)), (0, 0), 6))
    s.vapor(.60, .12, .7, (.40, .48, .58), drift=.05); s.vapor(.90, .09, .9, (.34, .41, .50), drift=.09, size=1.3)
    s.motes((-230, 1250), 120, 1.0, .75, 1, (.72, .82, .96), wander=.2, twinkle=.1, depths=3); s.spray([(520,735,.6),(470,790,.5),(2040,425,.6),(2150,620,.5)], (.62, .86, 1), gravity=160)
    s.flares = [([(330, 740, .7), (2150, 450, .7)], (110, 170, 255), 24)]; s.flash = [(1072, 190, 1.0), (1700, 470, .9)]; s.rest = ("rain",); return s.done()

def magmacore(s):
    lava = s.fire(.42, (1850, 230, 1970, 610), (1680, 610, 2020, 1100), (1470, 1030, 2000, 1190), (1680, 1160, 1920, 1340), (1380, 1280, 2320, 1438), (590, 630, 920, 890), (640, 860, 1090, 945))
    s.flow(lava, [(1910,400,0,120),(1880,580,-10,60),(1930,690,-60,20),(1790,760,-40,70),(1740,900,0,165),(1750,1040,0,120),(1600,1110,-26,6),(1900,1120,24,6),(1800,1240,6,140),(1830,1320,4,70),(1550,1390,-24,4),(2100,1390,26,4),(720,680,50,14),(872,790,0,115),(780,905,-20,2),(980,905,20,2)], .6)
    s.sway = s.box((1380, 820, 2100, 1300), soft=60) * (1 - lava) * .8 + s.box((650, 700, 1080, 900), soft=40) * (1 - lava) * .6
    s.shine(1760, 1060, 1.3, (1, .48, .16), lava, round=1)
    s.vapor(.50, .20, .45, (.60, .25, .12), drift=.012, size=.9, shade=.35); s.vapor(.90, .09, .7, (.60, .19, .07), drift=.035, size=1.4)
    embers(s, (30, -125), .65, 4.2); s.spray([(1700,1075,.85),(1770,1080,.8),(1740,1078,.7),(1850,1325,.7),(1800,1325,.55),(872,888,.45)], (1, .62, .20), gravity=520); s.rest = ("embers",); s.flares = [([(1735, 1075, .8), (1912, 270, .35), (872, 890, .35)], (255, 150, 60), 70)]; return s.done(sway=(1.6, 5.5))

def paperisle(s):
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2576,450),(2420,470),(2270,580),(2160,550),(2020,460),(1880,610),(1700,670),(1600,610),(1500,680),(1300,680),(1180,650),(1000,680),(980,610),(880,550),(780,530),(700,590),(620,640),(400,610),(370,450),(350,250),(200,150),(100,145),(0,190)))
    s.clouds(sky, [(500,100,14,0),(900,250,12,-2),(1200,450,12,0),(1600,150,15,-1),(1900,250,14,-2),(2300,150,16,0),(500,450,10,0),(1500,560,12,0)], away=s.box((1290, 580, 1600, 740), (2140, 550, 2260, 670), (340, 500, 640, 640)), soft=8)
    low = np.clip(s.P((0,640),(330,700),(560,740),(600,800),(420,900),(200,830),(0,790)) + s.P((1100,850),(1400,790),(1740,880),(1700,940),(1180,930)) + s.P((2100,810),(2300,730),(2576,690),(2576,900),(2160,890)), 0, 1); s.clouds(low, [(300,760,13,0),(1400,870,14,0),(2350,800,12,0)], soft=10)
    s.sway = s.leaves(np.ones_like(s.lum)) * (1 - s.sky); s.shine(2090, 500, 1.2, (1, .86, .52), cv2.GaussianBlur(np.clip(s.lum * 1.8 - .7, 0, 1) * s.box((1700, 300, 2450, 660)), (0, 0), 7), round=1)
    s.vapor(.56, .05, .7, (.98, .91, .92), drift=.02); s.vapor(.72, .05, .6, (.98, .95, .92), drift=.035, size=1.3)
    s.motes((50, -16), 240, 3.4, .5, 0, (1, .98, .90), wander=1, twinkle=.3, depths=3, solid=.7); s.motes((70, 60), 400, 6.0, .32, 2, (1, .80, .66), wander=1, twinkle=0, depths=3, solid=1)
    s.flares = [([(2090, 500, .45)], (255, 220, 150), 180)]; s.rest = ("fluff",); return s.done(sway=(2.4, 1.3))

def starhull(s):
    jet = s.bright(.42, (150, 390, 545, 640), (240, 650, 515, 930), (290, 1035, 545, 1145), sat=.25); s.flow(jet, [(400,510,-215,0),(400,790,-215,0),(420,1090,-200,0)], .1)
    s.shine(520, 640, .9, (.35, .66, 1), jet, round=1); s.vapor(.66, .10, .35, (.30, .38, .46), drift=-.03); s.vapor(.92, .08, .4, (.24, .31, .40), drift=-.06, size=1.3)
    s.motes((-820, 0), 150, 1.2, .22, 1, (.55, .68, .85), wander=.2, twinkle=.2, depths=3); s.motes((-20, 0), 140, 1.8, .4, 0, (.86, .92, 1), wander=.05, twinkle=1, depths=2)
    s.spray([(1965,465,.75),(1990,440,.6),(2320,860,.45)], (1, .72, .34), gravity=560); s.flares = [([(530, 515, .8), (505, 775, .8), (545, 1085, .5), (1728, 130, .5), (1205, 490, .35), (1965, 462, .5)], (110, 180, 255), 36)]; s.rest = ("stars",); return s.done()

def neonexchange(s):
    sky = F.cut(s.rgb, s.P((0,0),(2576,0),(2576,220),(2400,230),(2330,235),(1860,330),(1800,180),(1680,120),(1590,180),(1590,340),(1070,210),(890,350),(840,180),(750,120),(640,180),(640,350),(560,260),(0,220)), band=7)
    s.clouds(sky, [(300,100,14,0),(900,80,16,-1),(1400,150,15,0),(2000,120,16,0),(2400,80,14,0)]); s.clouds(np.clip(s.P((250,390),(370,390),(350,640),(290,640)) + s.P((1480,730),(1570,730),(1545,860),(1485,860)), 0, 1), [(310,520,8,-46),(1520,800,8,-46)], .3, soft=5)
    fans = np.clip(np.hypot(*(np.mgrid[0:s.H // DS, 0:s.W // DS].astype(np.float32)[::-1] * DS - np.float32([1445, 985])[:, None, None])) < 72, 0, 1).astype(np.float32); fan2 = (np.hypot(*(np.mgrid[0:s.H // DS, 0:s.W // DS].astype(np.float32)[::-1] * DS - np.float32([1812, 988])[:, None, None])) < 72).astype(np.float32)
    s.flow(cv2.GaussianBlur(fans, (0, 0), 1), s.spin(1445, 985, 1, 0, 130, 60, -1), 0); s.flow(cv2.GaussianBlur(fan2, (0, 0), 1), s.spin(1812, 988, 1, 0, 130, 60, -1), 0)
    s.shine(1180, 620, .9, (.80, .50, 1), cv2.GaussianBlur(np.clip(s.lum * 1.8 - .4, 0, 1) * s.box((820, 280, 1560, 940)), (0, 0), 5), round=1, pulse=.35, run=260)
    s.vapor(.55, .09, .6, (.46, .32, .66), drift=.018); s.vapor(.92, .09, .8, (.38, .27, .56), drift=.045, size=1.4)
    s.motes((-90, 980), 125, 1.0, .6, 1, (.72, .70, .95), wander=.2, twinkle=.1, depths=3); s.rest = ("drizzle", "steam"); s.flares = [([(1060, 300, .5), (1205, 645, .5), (205, 400, .5)], (90, 180, 255), 90), ([(1870, 470, .5), (1535, 650, .4), (975, 960, .4)], (255, 90, 220), 110)]; return s.done()

def crystalrift(s):
    s.shine(1850, -40, 2.4, (.76, .80, 1), cv2.GaussianBlur(np.clip(s.lum * 1.6 - .1, 0, 1) * s.box((1700, 0, 1960, 200)), (0, 0), 5) * 1.5, pulse=.7, run=240)
    s.vapor(.52, .15, .5, (.34, .24, .56), drift=.010, size=.9, shade=.35); s.vapor(.90, .11, 1.0, (.36, .19, .56), drift=.025, size=1.3)
    s.motes((4, -20), 170, 3.0, .6, 0, (.88, .62, 1), wander=.9, twinkle=.9, depths=4); s.flares = [([(1545, 560, .55), (300, 520, .5), (1965, 620, .5), (1110, 790, .45), (2030, 1300, .4)], (190, 130, 255), 140)]; s.rest = ("sparkles", "mist"); return s.done()

def voidterminal(s):
    yy, xx = np.mgrid[0:s.H // DS, 0:s.W // DS].astype(np.float32) * DS; r = np.hypot(xx - 1330, yy - 690); ring = cv2.GaussianBlur((cv2.GaussianBlur(s.lum, (0, 0), 2) > .06).astype(np.float32), (0, 0), 3) * np.clip((r - 400) / 90, 0, 1) * np.clip((1010 - r) / 140, 0, 1)
    s.flow(ring, s.spin(1330, 690, 1, 0, 190, 600, .5, way=-1), .8); s.shine(1330, 690, .7, (.55, .60, 1), ring * np.clip(s.lum * 1.5, 0, 1), round=1)
    s.vapor(.45, .40, .35, (.20, .18, .44), drift=.01, size=.7, shade=.3, airy=1); s.motes((-5, 2), 130, 2.0, .55, 0, (.86, .90, 1), wander=.1, twinkle=1, depths=2)
    s.rest = ("motes",); s.flares = [([(1395, 1190, .6), (1500, 70, .5), (1980, 560, .4)], (150, 150, 255), 120)]; return s.done()

BRAWL = dict(skyledger=skyledger, bastion=bastion, canopy=canopy, citadel=citadel, magmacore=magmacore, paperisle=paperisle, starhull=starhull, neonexchange=neonexchange, crystalrift=crystalrift, voidterminal=voidterminal)

def blockrun(s):
    """the retro world is drawn in flat blocks, not painted: only light, haze and particles are laid over it"""
    s.shine(1900, 120, .9, (1, .95, .70), cv2.GaussianBlur(s.box((1500, 0, 2300, 420), soft=120), (0, 0), 8), round=1)
    s.vapor(.52, .07, .5, (.86, .97, .98), drift=.02, shade=.85); s.vapor(.78, .08, .5, (.56, .84, .78), drift=.035, size=1.3, shade=.8)
    s.motes((40, -30), 190, 3.2, .5, 0, (1, .97, .72), wander=.9, twinkle=.6, depths=4); return s.done()

DRAWN = dict(blockrun=blockrun)

def make(table, sid, img, a):
    return table[sid](Scene(img, a)) if sid in table else {}
