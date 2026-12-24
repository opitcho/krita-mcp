# SPDX-License-Identifier: GPL-3.0-or-later
"""Two whole pictures, painted the way a watercolour painter works: light first, wet into wet, then dry and dark."""
import math, random

def landscape():
    from scenes import Scene
    s = Scene(1400, 1000, 5); R = random.Random(4); j = lambda a: R.uniform(-a, a); W = "#ffffff"
    # Sky: wet paper, blue dropped in around clouds that stay white.
    for k in range(6): s.stroke([[60, 80 + k * 72], [700, 74 + k * 72], [1340, 80 + k * 72]], 100, W, 0, 1, 1, krita="skip")
    for x0, y0, x1, y1, z, c, q in ((80, 85, 520, 70, 95, "#3f72b0", .8), (560, 85, 900, 100, 80, "#3f72b0", .75), (960, 75, 1330, 100, 95, "#376aa8", .85), (90, 165, 330, 185, 70, "#5a8abf", .6),
                                    (700, 170, 860, 160, 50, "#5a8abf", .5), (1130, 190, 1330, 175, 70, "#4f80b8", .6), (520, 245, 760, 262, 40, "#7ba3cb", .45), (90, 290, 300, 300, 50, "#86abcf", .4), (1000, 300, 1300, 290, 48, "#86abcf", .4)):
        s.stroke([[x0, y0, .8], [(x0 + x1) / 2, (y0 + y1) / 2 + j(18), 1], [x1, y1, .7]], z, c, q, 1.15, 6)
    for x, y in ((330, 235), (930, 245), (610, 180)): s.stroke([[x - 90, y + 8, .5], [x, y, 1], [x + 110, y + 10, .4]], 34, "#7d7f98", .35, 1, 4)      # undersides of clouds
    s.stroke([[80, 420], [700, 412], [1330, 420]], 60, "#e9b98a", .35, 1, 30)
    s.wait(120)
    # Far hills, while the sky is still damp at the bottom.
    s.stroke([[70, 452, .5], [260, 425, .9], [430, 446, .7], [640, 415, 1], [860, 440, .8], [1080, 412, 1], [1330, 440, .7]], 62, "#6f87a8", .75, .9, 10)
    s.dry()
    s.fill([[55, 512], [60, 476], [300, 452], [540, 470], [800, 462], [980, 446], [1345, 462], [1348, 512], [900, 506], [500, 514]], "#5f8272", .75, 1, 2)
    for x, y in ((200, 480), (430, 478), (1000, 470), (1240, 476)): s.stroke([[x - 60, y + 6, .5], [x, y, 1], [x + 70, y + 8, .4]], 30, "#3f6450", .8, 1.2, 2)
    s.dry()
    # Meadow: warm wash, greener towards us; the path stays white paper.
    s.fill([[52, 508], [300, 505], [548, 512], [540, 560], [470, 650], [380, 760], [250, 925], [60, 930], [46, 720]], "#dcc254", .85, 1.15, 1)
    s.fill([[596, 510], [900, 505], [1350, 508], [1352, 700], [1346, 932], [880, 925], [780, 790], [690, 640], [622, 560]], "#dcc254", .85, 1.15, 1)
    for a, b, y, c in ((90, 430, 640, "#a9b04a"), (90, 370, 720, "#8aa345"), (90, 300, 800, "#6f9040"), (90, 240, 880, "#547a38"), (740, 1310, 640, "#b3b34c"), (800, 1310, 720, "#93a848"), (850, 1310, 800, "#74933f"), (920, 1310, 880, "#587c38")):
        s.stroke([[a, y + j(8), .8], [(a + b) / 2, y + j(14), 1], [b, y + j(8), .7]], 84, c, .95, 1.3, 2)
    for _ in range(14):
        x, y = R.choice([(R.uniform(90, 230), R.uniform(760, 890)), (R.uniform(930, 1300), R.uniform(760, 890))]); s.stroke([[x, y], [x + 40 + j(20), y - 6 + j(6)]], 40, R.choice(["#3f6a34", "#547a2f", "#8a7a30"]), .8, 1.35, 1)
    s.dry()
    s.fill([[566, 545], [590, 600], [640, 700], [700, 800], [770, 925], [600, 930], [560, 800], [560, 660]], "#c9a98a", .20, 1, 2)
    s.dry()
    # Trees: light leaves, dark dropped in while wet, trunks after.
    def tree(x, y, h, w):
        for k in range(15):
            a, r = k * 2.4, math.sqrt((k + .5) / 15) * .95; px, py = x + r * w * math.cos(a), y - h * .62 + r * h * .34 * math.sin(a)
            s.stroke([[px, py], [px + j(16), py + j(12)]], R.uniform(.42, .60) * w, R.choice(["#a9b23c", "#8ea33a", "#7c9a3e"]), .95, 1.1, 1)
        for k in range(11):
            a, r = R.uniform(-.5, 2.4), math.sqrt(R.random()); px, py = x + r * w * .9 * math.cos(a), y - h * .56 + r * h * .30 * math.sin(a)
            s.stroke([[px, py], [px + j(14), py + j(9)]], R.uniform(.2, .32) * w, R.choice(["#2f5a34", "#27503c", "#3d5a2a"]), 1.1, 1.25, 2)
        for _ in range(14): a = R.uniform(0, 6.28); r = R.uniform(1.0, 1.22); s.stroke([[x + r * w * math.cos(a), y - h * .62 + r * h * .37 * math.sin(a)]], R.uniform(6, 15), R.choice(["#7c9a3e", "#4d7038"]), 1, 1, 0)
    tree(1080, 640, 330, 128); tree(1250, 625, 220, 82); tree(200, 610, 190, 74)
    s.dry()
    for x, y, h, t in ((1080, 648, 330, 24), (1250, 630, 220, 15), (200, 614, 190, 13)):
        s.stroke([[x + 4, y, 1], [x, y - h * .25, .75], [x + 3, y - h * .55, .4]], t, "#4a3a30", 1.1, .8, 1); s.stroke([[x, y - h * .3, .6], [x + h * .1, y - h * .5, .3], [x + h * .15, y - h * .62, .15]], t * .7, "#4a3a30", 1, .8, 1); s.stroke([[x, y - h * .26, .5], [x - h * .1, y - h * .45, .25]], t * .7, "#4a3a30", 1, .8, 1)
        s.stroke([[x - 10, y + 8, .7], [x - h * .3, y + 18, 1], [x - h * .7, y + 26, .4]], h * .12, "#4a5a78", .6, 1, 1)
    s.dry()
    # A walker with a red coat.
    x, y = 588, 716
    s.stroke([[x, y - 92, .75], [x + 1, y - 70, .95], [x + 2, y - 44, 1]], 36, "#c0392b", 1.1, 1, 2); s.stroke([[x + 9, y - 78, .5], [x + 11, y - 50, .8]], 18, "#7a2430", .9, 1.1, 1)
    s.stroke([[x - 16, y - 84, .7], [x - 22, y - 62, .6], [x - 14, y - 48, .5]], 13, "#b03426", 1.1, .9, 1)
    s.dry(); s.stroke([[x + 1, y - 112]], 21, "#d9a27c", .9, .9, 0); s.stroke([[x - 9, y - 119, .8], [x + 1, y - 124, 1], [x + 11, y - 118, .8]], 13, "#3a2f33", 1.1, .8, 1)
    s.stroke([[x - 5, y - 30, 1], [x - 9, y - 12, .8], [x - 12, y + 4, .8]], 12, "#2f3a52", 1.2, .9, 0); s.stroke([[x + 8, y - 30, 1], [x + 10, y - 12, .8], [x + 15, y + 2, .8]], 12, "#2f3a52", 1.2, .9, 0)
    s.stroke([[x - 4, y + 7, .7], [x - 60, y + 16, 1], [x - 130, y + 22, .3]], 18, "#5a6488", .6, 1, 0)
    # Fence, grass and dry brush in front.
    for k in range(6): X = 850 + k * 88; Y = 742 + k * 17; s.stroke([[X, Y - 62 - k * 4, .8], [X + 2, Y, 1]], 11 + k, "#54463c", 1, .7, 0)
    s.stroke([[845, 700, .7], [1080, 737, .8], [1330, 778, .9]], 8, "#54463c", .9, .7, 0); s.stroke([[845, 722, .7], [1080, 762, .8], [1330, 808, .9]], 8, "#54463c", .9, .7, 0)
    for k in range(7): x = 80 + k * 26; s.stroke([[x, 860 + j(25), .8], [x + 90, 850 + j(25), 1], [x + 150, 866 + j(20), .6]], 34, R.choice(["#3f5a2c", "#5b4c2a"]), .55, .2, 0, krita="dry")
    for k in range(6): x = 890 + k * 62; s.stroke([[x, 890 + j(12), .8], [x + 90, 878 + j(14), 1], [x + 160, 892, .6]], 34, R.choice(["#3f5a2c", "#5b4c2a"]), .55, .2, 0, krita="dry")
    for _ in range(46):
        x = R.choice([R.uniform(75, 270), R.uniform(880, 1310)]); y = R.uniform(850, 935); s.stroke([[x, y, 1], [x + j(8), y - 26, .6], [x + j(22), y - R.uniform(42, 74), .1]], 7, R.choice(["#2f4a26", "#48602b", "#6b5a2c"]), 1.1, .8, 0)
    return s

def pear():
    from scenes import Scene
    s = Scene(1000, 1000, 9); R = random.Random(8); j = lambda a: R.uniform(-a, a)
    cx = 490
    half = lambda y: 175 * math.sqrt(max(0, 1 - ((y - 640) / 185) ** 2)) if y > 560 else (62 + 97 * max(0, (y - 330) / 230) ** 1.5 if y > 330 else 62 * math.sqrt(max(0, 1 - ((y - 330) / 48) ** 2)))
    side = lambda ys, sign, grow=0: [[cx + sign * (half(y) + grow), y] for y in ys]
    # Loose background around the pear, left open where the light comes from.
    s.fill([[520, 130], [700, 90], [900, 120], [930, 420], [905, 700], [860, 790], [700, 790]] + side(range(740, 300, -40), 1, 14) + [[512, 262]], "#86a5b8", .8, 1.2, 2)
    s.fill([[150, 470], [260, 400], [370, 380]] + side(range(400, 780, 40), -1, 16)[1:] + [[330, 790], [170, 770], [120, 640]], "#9db4c0", .5, 1.2, 2)
    for x, y, c in ((800, 190, "#4f6f96"), (850, 470, "#5b7fa0"), (760, 700, "#6a6f98"), (640, 230, "#7fa7a5"), (240, 640, "#7f86aa")): s.stroke([[x, y], [x + 26, y + 60]], 90, c, .8, 1.4, 3)
    s.dry()
    s.fill([[150, 812], [420, 790], [860, 798], [905, 870], [820, 950], [400, 958], [170, 930], [120, 870]], "#d2ab82", .5, 1.1, 3)
    s.stroke([[230, 900, .5], [480, 912, 1], [760, 900, .5]], 60, "#b98a66", .5, 1.25, 3)
    s.dry()
    # The pear: yellow first; then green and red into the wet yellow. The highlight is lifted at the end.
    s.fill(side(range(290, 825, 24), 1) + side(range(822, 285, -24), -1), "#efcb45", .95, 1.2, 2)
    s.stroke([[410, 560, .6], [398, 620, .9]], 70, "#ffffff", 0, 1.7, 8, krita="skip")
    for x, y, z, c, q in ((590, 560, 80, "#c9a02c", .9), (610, 660, 90, "#b8862a", .95), (550, 715, 76, "#a8762c", .9), (520, 420, 50, "#c2a634", .8), (440, 725, 64, "#a7a23a", .7), (380, 680, 60, "#b9b84a", .5)):
        s.stroke([[x, y], [x + 6, y + 40]], z, c, q, 1.3, 3)
    for x, y, z in ((610, 610, 60), (588, 700, 66), (636, 655, 40)): s.stroke([[x, y], [x - 4, y + 30]], z, "#c2502e", .75, 1.3, 4)
    s.stroke([[470, 325, .7], [500, 340, .8]], 44, "#7f9a3a", .8, 1.25, 4)
    s.dry()
    s.stroke([[404, 556, .5], [396, 590, .9], [404, 622, .5]], 46, "#ffffff", .85, 0, 0, kind="lift", krita="erase")
    s.fill([[655, 600], [662, 660], [640, 735], [585, 795], [520, 822], [440, 815], [520, 790], [590, 740], [630, 670]], "#7a5a4a", .5, 1, 2); s.dry()
    s.stroke([[470, 842, .5], [640, 846, 1], [830, 866, .4]], 56, "#4f5684", .8, 1.1, 2); s.stroke([[430, 838, .5], [540, 836, 1], [660, 842, .5]], 26, "#3a3358", 1, 1.2, 2)
    s.dry()
    s.stroke([[488, 298, .8], [494, 262, .6], [516, 226, .75], [530, 214, .9]], 20, "#5a4028", 1.2, .9, 1); s.stroke([[470, 300, .6], [490, 308, 1], [512, 300, .5]], 14, "#4a3a22", .8, 1, 1)
    for _ in range(46): a = R.uniform(0, 6.28); r = math.sqrt(R.random()) * .85; s.stroke([[cx + r * 170 * math.cos(a), 640 + r * 170 * math.sin(a)]], R.uniform(3, 6), "#8a6a2c", .7, .7, 0)
    for k in range(4): s.stroke([[210 + k * 30, 930 + j(10), .8], [430, 938 + j(12), 1], [720 + j(60), 934 + j(10), .5]], 26, "#8a6a4a", .4, .22, 0, krita="dry")
    return s
