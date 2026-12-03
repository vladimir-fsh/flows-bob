---
name: pstack-flow
description: "Take a change from learning the code to a tested, attacked diff in four stages (plan, design, build, test) with pstack's skills. Use when the user asks for the pstack flow."
---

Work through the stages in order. Put the stages on your todo list first, then each route's steps as you start it.

In each stage, run every route that fits the task, top to bottom, and skip the others. A route under a heading fits when the heading describes the task; a route without one always runs. If no route of a stage fits, say so and go on to the next stage.

The word in backticks after a step's number is the step's id: its name, which stays the same when the steps are reordered. A step that names a skill means: invoke that skill and follow it to its end before moving on. If a step's note and the skill's own text disagree, the note wins. If the skill is not available, stop and tell the user which plugin to enable.

Running this playbook is the user's explicit request for each of its steps, including the ones that write tests. The repository's own rules still decide how a step is done: where they name a way to do it, such as how to open a pull request or which tests not to write, use that way and say so.

## Stage 1: Plan

### Learn the code first

1. `how`: Run `pstack:how`.
2. `why`: Run `pstack:why`.
3. `teach`: Run `pstack:teach`.

### Plan a big or unattended job

1. `figure-it-out`: Run `pstack:figure-it-out`.
2. `show-me-your-work`: Run `pstack:show-me-your-work`.

## Stage 2: Design

### Settle the code shape

1. `architect`: Run `pstack:architect`.
2. `arena`: Run `pstack:arena`.
3. `design-interrogate`: Run `pstack:interrogate`.

## Stage 3: Build

### Write it test-first

1. `tdd`: Run `pstack:tdd`.
2. `typescript`: Run `pstack:typescript-best-practices`.

### Clean up the diff

1. `deslop`: Run `pstack:deslop`.
2. `comments`: Run `pstack:no-comments`.

## Stage 4: Test

### Prove it on the real app

1. `verification`: Run `pstack:create-verification-skill`.
2. `swarm`: Run `pstack:swarm`.

### Vet the change and the number

1. `blast`: Run `pstack:blast-radius`.
2. `numbers`: Run `pstack:benchmark-checklist`.

### Attack the diff

1. `attack`: Run `pstack:interrogate`.
2. `quality`: Run `pstack:thermo-nuclear-code-quality-review`.
