# Experiment: an oil paint engine of our own

Not a feature. `oil.h` is the whole engine, about 300 lines of plain C++ with no libraries.

**How it works.** The brush is a comb of bristle strips. Each has its own length, amount of paint and colour. The comb is swept along the stroke, and every pixel it passes gives and takes paint. The canvas keeps the thickness of the wet paint and two colours, on top and below. Colours mix by absorption in three overlapping bands, so yellow and blue give green. Light, shine and shadow are worked out from the thickness.

**What comes out of that by itself:** dry broken ends when the paint runs out or the pressure falls, streaks of the colour below, covering when loaded, scratches that follow the bristles, light that is right in every direction.
**What is placed by a rule:** the wall of paint where the brush lands or stops, the raised lip along the edges, and the slanted folds. They follow load and pressure, but they are not the result of real flow.

**Files.** `render.cpp` and `paint.py` paint scenes without Krita (`go.sh`). `five.py` and `field.py` write scenes. `plugin/lib/oil_op.cpp` makes it a Krita brush engine; `in_krita.py` and `scenes_in_krita.py` test it in a test Krita. `pictures.py` and `compare.py` make the comparison.

**Sources.** Ideas only, no code: Baxter et al. 2004 (IMPaSTo), Chen et al. 2015 (Wetbrush; the authors' company holds a patent on its brush and liquid simulation, US 9600907, not studied here). Mixbox was not used: its licence is non-commercial.

**Not solved**
- Wet paint is kept in memory only. After undo, or when a file is opened again, thickness is guessed from the pixels. It should live in a companion layer (thickness and unlit colours) that is saved in the .kra and changed in the same undo step.
- Memory: 28 bytes for each canvas cell. 2400 x 1600 takes 107 MB, or 430 MB with four cells per pixel. It needs tiles, or smaller numbers.
- Inside Krita every stroke lights its own area. Agents need light only once, at the end of a call.
- By hand, the whole stroke is painted again at every update. Long, wide strokes need a brush that continues where it was.
- Tilt, layer opacity, erasing and mirroring are ignored, and the settings page is empty.
- Krita must know the engine before it reads brushes that use it, so the library must load early.
