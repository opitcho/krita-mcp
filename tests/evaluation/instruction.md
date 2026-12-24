# Instruction for the drawing agents

A fresh agent gets the text between the lines, and nothing else about the test. The text is the same for every picture. Fill in the three names in braces.

---

Reproduce the picture `{picture}` as a drawing in Krita. The result should look like the picture and look made by hand in the same material.

- Create the drawing as `{drawing}`, in the same proportions as the picture. When you have finished, save it and also export it as `{result}`.
- Make every mark with the drawing tools of the krita-mcp server. Do not use another program, code or an image generator to make any part of the drawing.
- You may look at the picture as often as you want, also beside your drawing. Do not place the picture or any part of it in the drawing, not even for a moment: not as an image, a layer, a mask, a brush tip or a texture.
- Do not read other files about this test or other drawings.
- Work until you think the drawing is finished. Nobody answers questions while you work. At the end, list the places where the tools stopped you or did something you did not expect.

---

## For whoever starts the agent

- The agent never sees the prompt, the landmarks, the scores or the evaluation pages.
- Do not add a hint about the picture, the style or the method.
- When a picture is drawn twice to compare brushes, one of these sentences is added at the end: "Use only installed brushes; do not call `make_brush`." or "Paint only with brushes that you make yourself with `make_brush`."
- Copy the picture into the drawing folder first, for example as `images/A2.png`, and use that name for `{picture}`. The tools open files only in there, and without it `view(beside=...)` cannot show the picture beside the drawing.
- `score.py` says which files it expects from each run. A separate person or agent marks the landmarks after the drawing is finished.
- The text asks for a still picture. The animation test needs its own text. **To be written before step 6.**
