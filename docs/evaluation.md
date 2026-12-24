# Evaluation

Can agents draw well with these tools? We test it by reproducing pictures in very different styles, and by giving agents ordinary drawing tasks.

## A. Synthetic: reproduce a picture nobody knows

An image generator makes eight pictures from the detailed prompts in `evaluation-prompts.md`. No model has seen them before, so an agent has to look. The drawing agent sees the picture and gets only our tools. It never sees the prompt, and may not place the picture in the drawing.

| Id | Picture | Style | What it tests |
|---|---|---|---|
| A1 | a closed fruit stall in the rain | oil | short thick strokes, colours side by side, lost and sharp edges |
| A2 | a woman asleep on a bus with a cello case | pure line | few exact curves, nothing to hide behind |
| A3 | a man with a hearing aid | pencil | likeness, light pressure, fine shading |
| A4 | a flooded football pitch | watercolour | washes, soft and hard edges, white paper left open |
| A5 | a bicycle in a dark stairwell | charcoal | paper grain, tone without outlines, erasing |
| A6 | three goats on a scaffolding | brush and ink | strokes that swell and split, empty space |
| A7 | a greenhouse in an old tram | digital painting | perspective, light, many layers |
| A8 | a pelican jumps over a puddle, about two seconds | drawn animation | weight, timing, the same character in every pose |

## R. Real: reproduce a work by a real artist

The same eight styles, made by people. Real works have accidents, corrections and habits that generated pictures lack. A model has seen many of them before, so they are scored apart from set A.

| Id | Picture | Style | Compare with |
|---|---|---|---|
| R1 | Claude Monet, [Stacks of Wheat (End of Summer)](https://www.artic.edu/artworks/64818), 1890-91 | oil | A1 |
| R2 | Pablo Picasso, a line drawing | line | A2 |
| R3 | Ingres, [Charles Gounod](https://www.artic.edu/artworks/20436), 1841 | pencil | A3 |
| R4 | Winslow Homer, [After the Hurricane, Bahamas](https://www.artic.edu/artworks/16776), 1899 | watercolour | A4 |
| R5 | Georges Seurat, [Trees](https://www.artic.edu/artworks/154022), 1884 | conté crayon | A5 |
| R6 | Edgar Degas, [Four Studies of a Jockey](https://www.artic.edu/artworks/14686), 1866 | brush and ink | A6 |
| R7 | David Revoy, a Pepper&Carrot picture | digital painting | A7 |
| R8 | Winsor McCay, Gertie the Dinosaur, 1914, about two seconds | drawn animation | A8 |

R1, R3 to R6 and R8 are public domain. R7 is CC BY, so we credit the artist. Picasso is still under copyright in Europe, so R2 stays on this Mac. The pictures are saved by hand in `/Users/oscar/programming/drawing/references/real/`.

**What the two sets show together:**

| Result | Meaning |
|---|---|
| A and R score about the same | the agent looks and draws |
| R is much better than A | the agent draws famous works from memory |
| A is much better than R | generated pictures are easier, and our tools miss something that real materials do |

## B. Do an ordinary task

| Id | Task | What it tests |
|---|---|---|
| B1 | Draw a scene from two sentences, without a reference | composing, not copying |
| B2 | "Make the left tree smaller and the light warmer" in a finished drawing | changing one thing and leaving the rest alone |
| B3 | Draw around a generated image so that both look like one picture | mixing images and strokes |
| B4 | Two agents draw two halves of one picture | whether the halves match |
| B5 | Continue a drawing that another agent left half done | names and stored strokes |
| B6 | You and the agent take turns on one drawing, with the button | working with a person |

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

- **Four hidden pictures.** A separate agent writes four other prompts, with other subjects, and an image generator makes the pictures: one oil, one drawing, one watercolour, one animation. The agents that build the tools and the skill do not see them until step 7.
- **A fix must help more than one picture.** A change that improves only one picture is not kept.
- **Nothing in the tools or the skill names a test picture** or describes how to draw it.
- **Everything is run again after a fix,** so an improvement in one style that harms another is noticed.
- **A fresh agent every time,** with the same short instruction.

## When it runs

| When | What | Passes when (proposal) |
|---|---|---|
| Step 3 | A1 to A7, R1 to R7, B1, B2 | five of seven in each set score 3 or more for "made by hand" |
| Step 3 | A1, A4 and A5 twice: installed brushes only, and brushes the agent makes | shows whether making brushes gives better pictures; no pass mark |
| Step 4 | the two weakest again, with the brush cards | both improve |
| Step 5 | B4, B5, B6 | no visible break between the halves; you say whether taking turns feels natural |
| Step 6 | A8, R8 | the movement scores 3 or more |
| Step 7 | the four hidden pictures, B3 | on average no more than half a point below the practice pictures |

A big gap in step 7 means that we tuned to the practice pictures.
