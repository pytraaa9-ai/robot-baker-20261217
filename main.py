#!/usr/bin/env python3
"""Tiny earnest robot baker proudly holding a hilariously lopsided sourdough.
Deterministic, stdlib-only rasterizer: writes a 1024x1024 PNG.
One clear comic idea, readable at thumbnail size: the loaf is HUGE and
lopsided (towering left peak, droopy right tip), the robot is tiny,
flour-dusted, chef hat askew, eyes shining up at its masterpiece.
"""
import math, os, struct, zlib

W = H = 1024
px = bytearray(W * H * 3)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)
def lerp(a, b, t): return a + (b - a) * t
def mix(c1, c2, t): return tuple(lerp(c1[i], c2[i], t) for i in range(3))

def blend(x, y, c, a):
    if a <= 0 or x < 0 or y < 0 or x >= W or y >= H: return
    i = (y * W + x) * 3
    if a >= 1:
        px[i], px[i+1], px[i+2] = clamp(c[0]), clamp(c[1]), clamp(c[2])
    else:
        px[i]   = clamp(px[i]   * (1-a) + c[0]*a)
        px[i+1] = clamp(px[i+1] * (1-a) + c[1]*a)
        px[i+2] = clamp(px[i+2] * (1-a) + c[2]*a)

def shape(bbox, sdf, color_fn):
    """Fill where sdf(x,y)<=0 with 1.5px anti-aliased edge."""
    x0, y0, x1, y1 = [int(v) for v in bbox]
    for y in range(max(0, y0), min(H, y1+1)):
        for x in range(max(0, x0), min(W, x1+1)):
            d = sdf(x, y)
            if d < 1.5:
                blend(x, y, color_fn(x, y), min(1.0, max(0.0, (1.5-d)/3.0 + 0.5)))

def solid(c): return lambda x, y: c
def vgrad(top, bot, y0, y1):
    return lambda x, y: mix(top, bot, min(1, max(0, (y-y0)/(y1-y0))))

def ellipse(cx, cy, rx, ry, color, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry) + 3
    def sdf(x, y):
        dx, dy = x-cx, y-cy
        u, v = dx*cr + dy*sr, -dx*sr + dy*cr
        return (math.hypot(u/rx, v/ry) - 1) * min(rx, ry)
    shape((cx-R, cy-R, cx+R, cy+R), sdf, color if callable(color) else solid(color))

def rrect(x0, y0, x1, y1, r, color):
    cx, cy = (x0+x1)/2, (y0+y1)/2
    hx, hy = (x1-x0)/2 - r, (y1-y0)/2 - r
    def sdf(x, y):
        qx, qy = abs(x-cx)-hx, abs(y-cy)-hy
        return math.hypot(max(qx,0), max(qy,0)) + min(max(qx,qy), 0) - r
    shape((x0-3, y0-3, x1+3, y1+3), sdf, color if callable(color) else solid(color))

def capsule(x0, y0, x1, y1, r, color):
    dx, dy = x1-x0, y1-y0
    L2 = dx*dx + dy*dy or 1
    def sdf(x, y):
        t = min(1, max(0, ((x-x0)*dx + (y-y0)*dy)/L2))
        return math.hypot(x-(x0+t*dx), y-(y0+t*dy)) - r
    shape((min(x0,x1)-r-3, min(y0,y1)-r-3, max(x0,x1)+r+3, max(y0,y1)+r+3),
          sdf, color if callable(color) else solid(color))

def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n+1):
        t = i/n; s = 1-t
        pts.append((s**3*p0[0] + 3*s*s*t*p1[0] + 3*s*t*t*p2[0] + t**3*p3[0],
                    s**3*p0[1] + 3*s*s*t*p1[1] + 3*s*t*t*p2[1] + t**3*p3[1]))
    return pts

def polygon(pts, color):
    """Fast scanline fill (edges softened by an outline stroke where wanted)."""
    fn = color if callable(color) else solid(color)
    ys = [p[1] for p in pts]; n = len(pts)
    for y in range(max(0, int(min(ys))), min(H, int(max(ys))+1)):
        nodes = []
        for i in range(n):
            ax, ay = pts[i]; bx, by = pts[(i+1) % n]
            if (ay > y) != (by > y):
                nodes.append((bx-ax)*(y-ay)/(by-ay) + ax)
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            c = fn(int((a+b)/2), y)
            for x in range(max(0, int(a)), min(W, int(b)+1)):
                blend(x, y, c, 1.0)

def curve(pts, r, color):
    for a, b in zip(pts, pts[1:]):
        capsule(a[0], a[1], b[0], b[1], r, color)

def soft(cx, cy, rx, ry, c, alpha):
    """Soft radial blob (shadows, flour dust, glow)."""
    for y in range(int(cy-ry), int(cy+ry)+1):
        for x in range(int(cx-rx), int(cx+rx)+1):
            d = ((x-cx)/rx)**2 + ((y-cy)/ry)**2
            if d < 1: blend(x, y, c, alpha * (1-d)**1.5)

# ---------- palette ----------
CREAM=(255,243,220); WALL_T=(252,224,183); WALL_B=(244,183,138)
WOOD=(150,94,58); WOOD_D=(116,68,40); TEAL=(94,196,190); TEAL_D=(58,150,152)
MINT=(196,238,230); NAVY=(30,42,66); ORANGE=(245,140,66); PINK=(255,150,150)
CRUST=(196,116,44); CRUST_D=(146,76,28); BREAD=(238,178,92); BREAD_L=(252,214,140)
WHITE=(255,252,246); FLOUR=(255,255,255)

# ---------- background: warm kitchen ----------
for y in range(H):
    c = mix(WALL_T, WALL_B, y/H)
    for x in range(W):
        i=(y*W+x)*3; px[i],px[i+1],px[i+2]=clamp(c[0]),clamp(c[1]),clamp(c[2])
# subtle wall tiles
for gy in range(0, 820, 92):
    for y in range(gy-2, gy+3):
        for x in range(W): blend(x, y, (240,196,150), 0.7)
for gx in range(0, W, 128):
    for y in range(820):
        for x in range(gx-2, gx+3): blend(x, y, (240,196,150), 0.7)
# halo behind hero
soft(512, 440, 470, 440, (255,246,214), 0.55)
# arched window left with morning light
rrect(48, 120, 238, 470, 90, (255,236,196))
rrect(66, 138, 220, 452, 78, (186,226,238))
ellipse(150, 220, 42, 42, (255,214,110))
capsule(143, 150, 143, 450, 6, CREAM); capsule(70, 300, 216, 300, 6, CREAM)
# shelf right with jars
rrect(742, 128, 982, 148, 8, WOOD)
for jx, jc in [(782,(232,120,110)), (852,(120,190,170)), (922,(245,190,90))]:
    rrect(jx-26, 66, jx+26, 130, 12, jc); rrect(jx-28, 54, jx+28, 72, 8, WOOD_D)
# bunting across the top
for i in range(9):
    bx = 90 + i*106; by = 34 + int(26*math.sin(i/8*math.pi))
    polygon([(bx,by),(bx+52,by+6),(bx+24,by+58)],
            [(245,140,110),(120,200,190),(250,200,100),(240,150,170)][i%4])
# counter
rrect(-20, 798, 1044, 1044, 10, vgrad((198,140,92), (158,102,62), 798, 1024))
rrect(-20, 786, 1044, 822, 12, (222,166,112))
for gx in range(60, W, 170):
    capsule(gx, 880, gx+90, 880, 3, (168,112,70))

# tray first: the loaf's droopy tip will flop OVER its right edge
soft(580, 472, 360, 46, (120,60,30), 0.25)
ellipse(540, 452, 372, 36, (110,118,132))
ellipse(540, 443, 372, 36, (196,204,214))
ellipse(540, 441, 336, 27, (228,234,242))

# ---------- the LOPSIDED loaf (hero, held high) ----------
# Comic silhouette: a towering peak on the left, then the whole right
# side sags and flops down past the tray like a tired tongue.
loaf = (bez((252,408),(238,240),(330,96),(486,64)) +          # up the peak
        bez((486,64),(620,44),(742,128),(826,252))[1:] +      # long sagging slope
        bez((826,252),(900,340),(918,452),(856,508))[1:] +    # droopy flop tip
        bez((856,508),(800,540),(742,486),(736,424))[1:] +    # underside of flop
        bez((736,424),(560,404),(380,414),(252,408))[1:])     # bottom on tray
polygon([(x, y+9) for x, y in loaf], CRUST_D)      # crust edge
polygon(loaf, vgrad(BREAD_L, CRUST, 50, 520))
curve(loaf + [loaf[0]], 5, CRUST_D)                 # crisp outline
soft(420, 160, 200, 105, (255,232,170), 0.5)        # golden sheen on peak
soft(838, 430, 70, 80, (255,220,150), 0.35)
# sourdough scoring: short curved cream slashes, one tiny on the flop
for pts in [bez((368,208),(414,164),(468,140),(516,138)),
            bez((452,300),(502,254),(556,232),(604,234)),
            bez((596,352),(640,318),(684,302),(722,306))]:
    curve(pts, 16, (255,240,205)); curve([(x, y+6) for x, y in pts], 6, (226,164,88))
curve(bez((800,392),(830,420),(848,452),(852,482)), 9, (255,240,205))
# flour dusting on loaf
for fx, fy, fr in [(330,140,26),(560,96,20),(700,180,16),(290,320,18)]:
    soft(fx, fy, fr, fr*0.6, FLOUR, 0.5)

# ---------- tiny robot ----------
# legs + feet (tiptoe, straining proudly)
capsule(392, 760, 380, 826, 26, TEAL_D); capsule(478, 760, 492, 826, 26, TEAL_D)
ellipse(372, 842, 58, 24, ORANGE); ellipse(504, 842, 58, 24, ORANGE)
soft(438, 872, 190, 26, (90,45,25), 0.35)
# arms raised to tray (drawn before body so shoulders tuck in)
capsule(348, 616, 246, 462, 30, TEAL_D)              # left arm up, outside head
capsule(524, 620, 668, 452, 30, TEAL_D)              # right arm reaching far
ellipse(242, 448, 34, 30, MINT); ellipse(676, 440, 34, 30, MINT)  # hands
for hx, hy in [(224,424),(250,420),(660,416),(688,418)]:
    capsule(hx, hy+16, hx, hy, 9, MINT)              # fingers gripping tray
# body
rrect(322, 556, 556, 792, 70, vgrad(TEAL, TEAL_D, 556, 792))
# apron
polygon([(368,600),(510,600),(536,786),(342,786)], WHITE)
capsule(368, 600, 352, 560, 10, WHITE); capsule(510, 600, 526, 560, 10, WHITE)
rrect(404, 700, 478, 762, 14, (240,232,214))         # pocket
ellipse(441, 728, 16, 13, (255,170,90))              # pocket heart-ish blob
# flour handprint on apron (warm shadow tone so it reads on white)
soft(392, 660, 30, 34, (233,218,192), 0.95)
for fx, fy in [(366,622),(388,612),(412,616),(428,632)]:
    soft(fx, fy, 9, 13, (233,218,192), 0.95)
soft(528, 740, 26, 30, FLOUR, 0.8)                   # flour smear on teal body
soft(348, 770, 22, 18, FLOUR, 0.7)
# chest buttons peeking above apron
ellipse(439, 582, 13, 13, ORANGE)
# neck + head
rrect(408, 524, 470, 570, 12, TEAL_D)
ellipse(252, 452, 34, 52, ORANGE); ellipse(626, 452, 34, 52, ORANGE)  # ear knobs
ellipse(252, 452, 16, 28, (255,190,120)); ellipse(626, 452, 16, 28, (255,190,120))
rrect(258, 318, 620, 566, 110, vgrad((220,246,240), MINT, 318, 566))
# face screen
rrect(300, 356, 578, 536, 84, vgrad((52,72,104), NAVY, 356, 536))
soft(439, 400, 200, 70, (120,170,220), 0.25)         # screen glow
# big eyes looking UP at the loaf (pupils high + to the right)
for ex in (382, 496):
    ellipse(ex, 448, 44, 54, WHITE)
    ellipse(ex+12, 422, 24, 30, (24,30,48))
    ellipse(ex+20, 408, 10, 12, WHITE)
    ellipse(ex+2, 436, 5, 6, WHITE)
# raised happy brows
curve(bez((336,392),(366,368),(404,366),(428,386)), 8, (140,220,225))
curve(bez((452,386),(478,364),(516,364),(542,388)), 8, (140,220,225))
# open proud smile with tongue
curve(bez((402,494),(424,522),(454,522),(476,494)), 9, (255,190,170))
ellipse(439, 512, 20, 11, (255,140,150))
# rosy cheeks
soft(336, 500, 30, 18, PINK, 0.75); soft(544, 500, 30, 18, PINK, 0.75)
# flour dust on head + nose smudge
soft(330, 350, 60, 30, FLOUR, 0.8); soft(560, 340, 46, 24, FLOUR, 0.7)
soft(439, 482, 14, 9, FLOUR, 0.9)
# chef hat ASKEW (small, slipping off to the left, band tilted)
for hx, hy, hr in [(262,296,54),(330,258,64),(402,276,50),(300,232,46)]:
    ellipse(hx, hy, hr, hr*0.82, WHITE)
soft(330, 262, 90, 40, FLOUR, 0.35)
polygon([(228,336),(448,292),(460,344),(240,388)], (244,238,226))  # tilted band
capsule(242, 382, 458, 338, 6, (216,206,188))

# ---------- counter props: flour sack, rolling pin, paw prints ----------
polygon([(96,822),(116,700),(206,700),(228,822)], (238,222,196))
rrect(110, 684, 214, 716, 12, (222,202,168))
ellipse(162, 762, 34, 26, (214,170,110))
soft(162, 700, 44, 16, FLOUR, 0.9)
capsule(726, 838, 896, 812, 26, (222,178,128))       # rolling pin
capsule(700, 842, 734, 836, 13, WOOD); capsule(890, 814, 926, 808, 13, WOOD)
soft(810, 852, 120, 18, FLOUR, 0.55)
def paw(cx, cy, s, a=0.8):
    soft(cx, cy, 20*s, 15*s, FLOUR, a)
    for dx, dy in [(-24,-16),(-8,-24),(10,-24),(25,-15)]:
        soft(cx+dx*s, cy+dy*s, 8*s, 10*s, FLOUR, a)
paw(640, 880, 1.0); paw(716, 922, 0.85); paw(250, 904, 0.9); paw(580, 946, 0.75)
# foreground mixing bowl with eggs (fills the counter, stays simple)
ellipse(150, 946, 104, 30, (196,84,84))
polygon([(52,940),(248,940),(214,1006),(86,1006)], (222,104,100))
ellipse(150, 940, 98, 26, (248,226,190))
for ex, ey in [(112,932),(152,924),(190,934)]:
    ellipse(ex, ey, 24, 19, WHITE); ellipse(ex, ey+2, 10, 8, (250,180,70))
# checkered cloth under rolling pin
for i in range(5):
    for j in range(2):
        if (i+j) % 2 == 0:
            rrect(700+i*52, 884+j*34, 752+i*52, 918+j*34, 4, (250,240,224))
        else:
            rrect(700+i*52, 884+j*34, 752+i*52, 918+j*34, 4, (232,150,140))
# scattered flour speckles (deterministic)
seed = 1234567
def rnd():
    global seed; seed = (seed*1103515245 + 12345) & 0x7fffffff; return seed/0x7fffffff
for _ in range(110):
    x, y = int(rnd()*W), int(800 + rnd()*210)
    soft(x, y, 3+rnd()*7, 2+rnd()*4, FLOUR, 0.3)
for _ in range(90):  # flour motes in the air
    x, y = int(180+rnd()*680), int(120+rnd()*560)
    soft(x, y, 3+rnd()*6, 3+rnd()*6, FLOUR, 0.4)
# sparkles + tiny hearts around the masterpiece
def spark(cx, cy, s, c):
    polygon([(cx,cy-s),(cx+s*0.22,cy-s*0.22),(cx+s,cy),(cx+s*0.22,cy+s*0.22),
             (cx,cy+s),(cx-s*0.22,cy+s*0.22),(cx-s,cy),(cx-s*0.22,cy-s*0.22)], c)
for sx, sy, ss in [(196,180,30),(902,150,34),(948,470,26),(150,560,24),(700,60,24)]:
    spark(sx, sy, ss, (255,196,80))
for hx, hy in [(884,560),(120,640)]:
    ellipse(hx-13, hy, 16, 16, (255,120,140)); ellipse(hx+13, hy, 16, 16, (255,120,140))
    polygon([(hx-27,hy+6),(hx+27,hy+6),(hx,hy+40)], (255,120,140))

# ---------- write PNG ----------
def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
raw = b"".join(b"\x00" + bytes(px[y*W*3:(y+1)*W*3]) for y in range(H))
png = (b"\x89PNG\r\n\x1a\n" +
       chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
       chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "entry.png"), "wb") as f:
    f.write(png)
print("wrote entry.png", len(png), "bytes")
