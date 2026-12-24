# Evaluation

Can agents draw well with these tools? We test it by reproducing real drawings in very different styles, and by giving agents ordinary drawing tasks.

## A. Reproduce a real drawing

The agent sees the picture and gets only our tools. Placing the picture itself in the drawing is not allowed.

| Id | Picture | Style | What it tests |
|---|---|---|---|
| A1 | Claude Monet, [Stacks of Wheat (End of Summer)](https://www.artic.edu/artworks/64818), 1890-91 | oil | many short strokes, colours that mix by eye |
| A2 | Pablo Picasso, a line drawing | line | few exact curves, nothing to hide behind |
| A3 | Ingres, [Charles Gounod](https://www.artic.edu/artworks/20436), 1841 | pencil | likeness, light pressure, fine shading |
| A4 | Winslow Homer, [After the Hurricane, Bahamas](https://www.artic.edu/artworks/16776), 1899 | watercolour | washes, soft and hard edges, white paper left open |
| A5 | Georges Seurat, [Trees](https://www.artic.edu/artworks/154022), 1884 | conté crayon | paper grain, tone without outlines |
| A6 | Edgar Degas, [Four Studies of a Jockey](https://www.artic.edu/artworks/14686), 1866 | brush and ink | thick and thin strokes, confidence |
| A7 | David Revoy, a Pepper&Carrot picture | digital painting | clean edges, light, many layers. It was painted in Krita, so we know Krita can do it |
| A8 | Winsor McCay, Gertie the Dinosaur, 1914, about two seconds | drawn animation | movement, weight, lines that stay alive from frame to frame |

A1 and A3 to A6 are public domain. A7 is CC BY, so we credit the artist. Picasso is still under copyright in Europe, so A2 stays on this Mac and is not put on GitHub or the page.

## B. Do an ordinary task

| Id | Task | What it tests |
|---|---|---|
| B1 | Draw a scene from two sentences, without a reference | composing, not copying |
| B2 | "Make the left tree smaller and the light warmer" in a finished drawing | changing one thing and leaving the rest alone |
| B3 | Draw around a Codex image so that both look like one picture | mixing images and strokes |
| B4 | Two agents draw two halves of one picture | whether the halves match |
| B5 | Continue a drawing that another agent left half done | names and stored strokes |
| B6 | You draw a rough sketch, the agent finishes it | working with a person |

## How a result is judged

| Question | Who | How |
|---|---|---|
| Does it look made by hand? | Oscar | 1 to 5, side by side with the original |
| Does it capture the original or the task? | Oscar | 1 to 5 |
| Are things in the right place? | measured | distance between ten matching points, as a share of the picture width |
| Are light and dark right? | measured | both pictures blurred, then compared |
| What is wrong with it? | a fresh agent | names the three biggest differences, without knowing how it was made |
| How hard was it? | from the log | number of calls, time, and where the agent got stuck |

The measured numbers help to find problems. Oscar's two scores decide.

## How we avoid tuning to the test

- **Four hidden pictures.** A separate agent chooses four other works by other artists: one oil, one drawing, one watercolour, one animation. Oscar can choose them instead. The agents that build the tools and the skill do not see them until step 7.
- **A fix must help more than one picture.** A change that improves only one picture is not kept.
- **Nothing in the tools or the skill names a test picture** or describes how to draw it.
- **Everything is run again after a fix,** so an improvement in one style that harms another is noticed.
- **A fresh agent every time,** with the same short instruction.

## When it runs

| When | What | Passes when (proposal) |
|---|---|---|
| Step 3 | A1 to A7, B1, B2 | five of the seven pictures score 3 or more for "made by hand" |
| Step 4 | the two weakest again, with our own brushes | both improve |
| Step 5 | B4, B5 | no visible break between the halves |
| Step 6 | A8 | the movement scores 3 or more |
| Step 7 | the four hidden pictures, B3, B6 | on average no more than half a point below the practice pictures |

A big gap in step 7 means that we tuned to the practice pictures.
