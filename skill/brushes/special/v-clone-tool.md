# v) Clone Tool

Copies paint from another place. `draw` cannot choose the place, so there is no example.

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Measured: it always copies from 75 pixels to the left and 113 pixels below the stroke, at any size. On an empty layer it paints nothing.

![Pressure, size, opacity, tilt, and strokes side by side](v-clone-tool-settings.webp)

**Mixing** at size 107. It places half-transparent copies over the paint, so yellow and blue show as olive. The `copy` entry of `draw` repeats strokes at a chosen place.

![Over another colour, in layers, dragged, and over thick paint](v-clone-tool-mixing.webp)
