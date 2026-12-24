# Evaluation

Can agents draw well with these tools? We test it by reproducing pictures in very different styles, and by giving agents ordinary drawing tasks.

## A. Reproduce a picture nobody knows

Codex makes eight pictures from the detailed prompts in `evaluation-prompts.md`. We do not use well-known works: a model has seen those many times and could draw them from memory instead of looking. The drawing agent sees the picture and gets only our tools. It never sees the prompt, and may not place the picture in the drawing.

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

- **Four hidden pictures.** A separate agent writes four other prompts, with other subjects, and Codex makes the pictures: one oil, one drawing, one watercolour, one animation. The agents that build the tools and the skill do not see them until step 7.
- **A fix must help more than one picture.** A change that improves only one picture is not kept.
- **Nothing in the tools or the skill names a test picture** or describes how to draw it.
- **Everything is run again after a fix,** so an improvement in one style that harms another is noticed.
- **A fresh agent every time,** with the same short instruction.

## When it runs

| When | What | Passes when (proposal) |
|---|---|---|
| Step 3 | A1 to A7, B1, B2 | five of the seven pictures score 3 or more for "made by hand" |
| Step 3 | A1, A4 and A5 twice: installed brushes only, and brushes the agent makes | shows whether making brushes gives better pictures; no pass mark |
| Step 4 | the two weakest again, with the brush cards | both improve |
| Step 5 | B4, B5 | no visible break between the halves |
| Step 6 | A8 | the movement scores 3 or more |
| Step 7 | the four hidden pictures, B3, B6 | on average no more than half a point below the practice pictures |

A big gap in step 7 means that we tuned to the practice pictures.
