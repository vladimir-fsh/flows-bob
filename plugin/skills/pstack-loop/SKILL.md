---
name: pstack-loop
description: "Learn the code, settle the shape with rival designs, build test-first and clean up, then prove, vet and attack the change, going back to the build until nothing breaks, with pstack's skills. Use when the user asks for the pstack loop."
---

Work through the stages in order. Put the stages on your todo list first, then each route's steps as you start it.

In each stage, run every route that fits the task, top to bottom, and skip the others. A route under a heading fits when the heading describes the task; a route without one always runs. If no route of a stage fits, say so and go on to the next stage.

The word in backticks after a step's number is the step's id: its name, which stays the same when the steps are reordered. A step that names a skill means: invoke that skill and follow it to its end before moving on. If a step's note and the skill's own text disagree, the note wins. If the skill is not available, stop and tell the user which plugin to enable.

Running this playbook is the user's explicit request for each of its steps, including the ones that write tests. The repository's own rules still decide how a step is done: where they name a way to do it, such as how to open a pull request or which tests not to write, use that way and say so.

At a question, answer yes or no from what you observed in this run, then follow that branch. Step numbers count within the route unless a stage is named. After a jump into another route, carry on from there in order: the rest of that route, the routes below it that fit, then the stages after it. If a question keeps sending you back to the same step and the last two rounds changed nothing, stop and tell the user what keeps failing.

## Stage 1: Plan

### Learn the code first

1. `how`: Run `pstack:how`.
2. `why`: Run `pstack:why`.
3. `teach`: Run `pstack:teach`.

### Plan a big or unattended job

1. `figure`: Run `pstack:figure-it-out`.
2. `trail`: Run `pstack:show-me-your-work`.

## Stage 2: Design

### Settle the code shape

1. `architect`: Run `pstack:architect`.
2. `arena`: Run `pstack:arena`.
3. `design-attack`: Run `pstack:interrogate`. Scope: the design the arena picked. It only reports, so change the design for every finding it proves.

## Stage 3: Build

### Write it test-first

1. `build`: Run `pstack:tdd`. Write a failing test for the behaviour to build, or for the finding that sent you back here, then make it pass.
2. `typescript`: Run `pstack:typescript-best-practices`. Bring every .ts and .tsx file this change touched in line with it. Skip this step when the change touched none.

### Clean up the diff

1. `deslop`: Run `pstack:deslop`.
2. `comments`: Run `pstack:no-comments`.

## Stage 4: Test

### Prove it on the real app

1. `verification`: Run `pstack:create-verification-skill`. Skip this step when the repository already has a verification skill.
2. `swarm`: Run `pstack:swarm`. Have the workers drive the app through this change with the verification skill. Did the app behave as intended in every run? If yes, this route is done. If no, go back to step 1 of "Write it test-first" in stage 3.

### Vet the change and the number

1. `blast`: Run `pstack:blast-radius`. Fix anything it shows the change breaks.
2. `numbers`: Run `pstack:benchmark-checklist`. Skip this step when the change reports no speed or size number.

### Attack the diff

1. `attack`: Run `pstack:interrogate`. It only reports. Did it find no bugs or problems? If yes, go on to step 2. If no, go back to step 1 of "Write it test-first" in stage 3.
2. `quality`: Run `pstack:thermo-nuclear-code-quality-review`. This is the final round, reached only when nothing breaks. Apply the restructurings worth making without changing behaviour.
