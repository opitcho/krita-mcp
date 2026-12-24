# SPDX-License-Identifier: MIT
import math, random
from . import even, fill, line, oval, rows

TITLE, MOTIF = "Textures", "A ball, shaded with strokes that stay inside it, and one open stroke below"
INTRO = "Sixteen brushes that repeat a texture: screentones, surfaces and scattered marks. The same ball, shaded with each of them, and one stroke on plain paper:"
W, H, COLUMNS = 600, 700, 4
CX, CY, Q = 300, 260, 205


def draw(name, s=110, p=.7, dark="#2c2f45", light="#f7ecd2", o=.8, lit=True, low=None, base="#c08457", step=.55, tilt=None, below=None):
    r = random.Random(12)
    ball = lambda x, y: math.hypot(x - CX, y - CY) < Q - 6
    shade = lambda x, y: ball(x, y) and (x - CX) * .62 + (y - CY) * .78 > -10
    core = lambda x, y: ball(x, y) and (x - CX) * .62 + (y - CY) * .78 > 95
    glow = lambda x, y: math.hypot(x - CX + 78, y - CY + 88) < 78
    box = (CX - Q, CY - Q, CX + Q, CY + Q)
    inside = [[round(x, 1), round(y, 1)] for x, y in oval(CX, CY, Q, Q, n=60)]
    strokes = [even(q, p * .75, tilt) for q in rows(shade, box, s * step, -38, r, 3)] + [even(q, p, tilt) for q in rows(core, box, s * step, -38, r, 3)]
    out = [("shadow", None, [fill(oval(330, 478, 190, 26), "#8d8494", 16, .55)]), ("ball", None, [fill(oval(CX, CY, Q, Q), base)]),
           ("texture", {"size": s, "color": dark, "opacity": o}, strokes, {"inside": inside})]
    if lit:
        out.append(("light", {"size": s, "color": light, "opacity": o}, [even(q, p * .8, tilt) for q in rows(glow, box, s * step, -38, r, 3)], {"inside": inside}))
    k = low or s
    out.append(("stroke", {"size": k, "color": below or dark}, [line([(70, 610), (190, 588), (310, 612), (430, 632), (530, 604)], p * .5, min(1, p * 1.2), r)]))
    return out


BRUSHES = {
    "y) Screentone Moire": dict(
        how=dict(p=0.8, o=1), sheet=60,
        what="Short bundles of parallel lines that change direction along the stroke.",
        sets="Pressure changes how dark the lines are: pale at 0.2, clear at 0.9. The distance between the lines stays the same at every size, so a third of the size shows only dashes. Tilt does nothing.",
        mix="Covers little: thin lines, open gaps. More layers cross into a denser net. It picks up no paint from below.",
        good="comic shading, woven or scratched surfaces", weak="the direction cannot be set"),
    "y) Screentone Pressure": dict(
        how=dict(s=60, p=0.6, o=1), sheet=55,
        what="A grid of dots. The dots get larger and darker with pressure.",
        sets="Pressure is the main control: tiny pale dots at 0.2, large dark ones at 0.9. The grid keeps its place on the canvas, so strokes fit together. The sheet is reduced, so the dots look like flat grey. Tilt does nothing.",
        mix="Two colours mix only for the eye. More layers change little. It picks up no paint from below.",
        good="comic shading from light to dark", weak="soft edges cut dots in half"),
    "y) Screentones Regular": dict(
        how=dict(s=60, p=0.8, o=1), sheet=40,
        what="A grid of equal dots.",
        sets="Pressure changes only the width of the stroke: nothing visible at 0.2, broad at 0.9. The dots stay the same, and the grid keeps its place on the canvas. Tilt does nothing.",
        mix="Two colours mix only for the eye. More layers change nothing. It picks up no paint from below.",
        good="even comic tone, areas filled with dots", weak="one tone only; strokes are much narrower than `size`"),
    "y) Texture Big": dict(
        how=dict(s=260, low=140, p=0.7), sheet=60,
        what="A cloudy, blotchy band without a clear edge.",
        sets="Pressure changes how dark it is: pale at 0.2, nearly solid at 0.9. Large sizes show more clouds. Tilt does nothing.",
        mix="Covers well, with open spots at the edges. Five layers are solid. It picks up no paint from below.",
        good="clouds, old walls, dark backgrounds", weak="no clear edge"),
    "y) Texture Crackles": dict(
        how=dict(s=200, low=130, p=0.8), sheet=60,
        what="A net of fine cracks.",
        sets="Pressure changes how dark the cracks are and, a little, their size. The cracks are thin, so they look pale even at 0.9. Below size 60 the net cannot be recognised. Tilt does nothing.",
        mix="Covers little: the colour below stays visible between the cracks. Layers make the net denser. It picks up no paint from below.",
        good="cracked paint, dry earth, veins", weak="needs a large size"),
    "y) Texture Hair": dict(
        how=dict(s=70, p=0.7), sheet=60,
        what="Five or six parallel strands, each solid with a tapered end.",
        sets="Pressure changes strength and, a little, the width: pale at 0.2, black from 0.5. Tilt does nothing.",
        mix="Each strand covers completely; the gaps stay open, also after five layers. It picks up no paint from below.",
        good="strands of hair, long grass", weak="the strands are always the same"),
    "y) Texture Large Splat": dict(
        how=dict(s=170, low=110, p=0.6), sheet=60,
        what="Specks and crumbs, dense in the middle and scattered at the edge.",
        sets="Pressure changes how dark the specks are. Large sizes scatter coarser specks. Tilt does nothing.",
        mix="Covers well in the middle, with a loose edge. Five layers are nearly solid. It picks up no paint from below.",
        good="gravel, soil, foliage", weak="no control over single specks"),
    "y) Texture Noise": dict(
        how=dict(s=120, low=100, p=0.85, o=1), sheet=60,
        what="A pale, smoky band of small strokes in all directions.",
        sets="Pressure changes how dark it is: pale at 0.2, medium grey at 0.9. Tilt does nothing.",
        mix="Covers partly. Layers get darker, five are nearly solid. It picks up no paint from below.",
        good="smoke, rough fur, uneven surfaces", weak="stays soft and pale in one layer"),
    "y) Texture Random Particles": dict(
        how=dict(s=150, low=110, p=0.7), sheet=60,
        what="Small, hard crumbs with gaps between them.",
        sets="Pressure changes size and density only a little. The crumbs stay dark. Tilt does nothing.",
        mix="Covers where a crumb lies. Five layers still show gaps. It picks up no paint from below.",
        good="gravel, crumbs, broken edges", weak="strokes are much narrower than `size`"),
    "y) Texture Reptile": dict(
        how=dict(s=100, p=0.7), sheet=60,
        what="Rounded scales with thin gaps.",
        sets="Pressure changes size and strength of the scales: small pale spots at 0.2, dark touching scales at 0.9. The pattern keeps its place on the canvas, so strokes fit together. Tilt does nothing.",
        mix="Scales cover well, the gaps stay open, also after five layers. It picks up no paint from below.",
        good="scales, leather, cobblestones", weak="the scales do not follow the form"),
    "y) Texture Snow Pile": dict(
        how=dict(s=110, low=90, p=0.7), sheet=60,
        what="Soft, overlapping lumps with a clear edge.",
        sets="Pressure does nothing: every stroke is dark. Tilt does nothing.",
        mix="Covers well, with small open spots. Five layers are solid. It picks up no paint from below.",
        good="snow, foam, clouds, rows of bushes", weak="no lighter or thinner strokes with pressure"),
    "y) Texture Spines": dict(
        how=dict(s=130, low=110, p=0.7), sheet=60,
        what="A net of thin, pointed branches.",
        sets="Pressure changes how dark the branches are: nearly nothing at 0.2, clear at 0.9. Strength also varies at random along the stroke. Tilt does nothing.",
        mix="Covers little. Layers make the net denser. It picks up no paint from below.",
        good="thorns, twigs, frost, cracks", weak="uneven, with empty places"),
    "y) Texture Splat": dict(
        how=dict(s=120, low=110, p=1, o=1, step=0.16), sheet=60,
        what="Single round drops, scattered widely.",
        sets="Pressure changes how dark the drops are: nothing visible at 0.2, clear at 0.9. The size of each drop is random. Tilt does nothing.",
        mix="Covers only where a drop falls. Five layers are still loose. It picks up no paint from below.",
        good="splashes, freckles, dust", weak="many strokes are needed: the example paints them very close together"),
    "y) Texture Spray": dict(
        how=dict(s=100, p=0.6, low=40), sheet=60,
        what="A cloud of drops, much wider than `size`.",
        sets="Pressure changes how dark and dense the cloud is. At size 60 the drops spread over about 150 pixels. Tilt does nothing.",
        mix="Covers partly, with a loose edge. Five layers are nearly solid. It picks up no paint from below.",
        good="spray paint, soft shading with grain", weak="reaches far beyond the stroke"),
    "y) Texture Starfield": dict(
        how=dict(s=160, low=120, p=1, o=1, step=0.12, base='#1b2140', dark='#9fb4ff', light='#fff0c8'), sheet=60,
        what="Tiny dots, scattered far from the stroke.",
        sets="Pressure changes little: a few more dots at 0.9. Tilt does nothing.",
        mix="The dots add light to what lies below, so bright dots show on dark paint, and nearly nothing shows on light paint. Five layers are still loose.",
        good="stars, sparks, dust in the light", weak="nearly invisible on light colours"),
    "y) Texture Wood Fiber": dict(
        how=dict(s=80, p=0.7), sheet=60,
        what="A band of fine, wavy lines along the stroke.",
        sets="Pressure changes how dark the lines are: pale at 0.2, dark at 0.9. The band turns with the stroke. Tilt does nothing.",
        mix="Covers partly: gaps between the lines stay open. Five layers are dark, with thin gaps. It picks up no paint from below.",
        good="wood grain, combed surfaces, wet sand", weak="the lines are always parallel to the stroke"),
}
