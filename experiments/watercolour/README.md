# Experiment: a watercolour engine of our own

A prototype to decide go or stop. It is not connected to Krita.

- `engine.cpp`: the simulation. Every pixel has surface water, dampness, floating pigment, settled pigment and dry pigment. Build: `clang++ -O3 -ffast-math -std=c++17 -mcpu=native engine.cpp -o engine`
- `scenes.py`, `scenes_pictures.py`: a test sheet, a landscape and a pear. `python3 scenes.py pear out/`, then `./engine out/pear.txt out/pear.ppm`
- `krita_side.py`: the same strokes with Krita's brushes, in a test Krita

The same input gives the same pixels, also with another number of threads.

**Appears by itself:** dark edges, blooms, soft borders on wet paper, hard ones on dry paper, green between yellow and blue, grain, see-through layers.
**Set by hand:** the look of a dry brush, the rough outline, how strongly pigment sticks at an edge.

**Background:** the idea of simulating water, pigment and paper goes back to Curtis and others, "Computer-Generated Watercolor", 1997. The scheme here is a simpler one of our own, and no code was copied. The University of Washington held a patent on parts of that method (US 6,198,489). Its status, and that of later patents by others, must be checked before this becomes a feature.
