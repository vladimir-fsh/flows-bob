---
name: matt-loop
description: "Turn an idea or a pile of bugs and errors into a spec and tickets, build and clean them up, vet what the change could break, review with one model and then with several, open a pull request, then collect problems again, with Matt Pocock's skills and pstack's checks. Use when the user asks for the Matt loop."
---

Work through the stages in order. Put the stages on your todo list first, then each route's steps as you start it.

In each stage, run every route that fits the task, top to bottom, and skip the others. A route under a heading fits when the heading describes the task; a route without one always runs. If no route of a stage fits, say so and go on to the next stage.

The word in backticks after a step's number is the step's id: its name, which stays the same when the steps are reordered. A step that names a skill means: invoke that skill and follow it to its end before moving on. If a step's note and the skill's own text disagree, the note wins. If the skill is not available, stop and tell the user which plugin to enable.

Running this playbook is the user's explicit request for each of its steps, including the ones that write tests. The repository's own rules still decide how a step is done: where they name a way to do it, such as how to open a pull request or which tests not to write, use that way and say so.

At a question, answer yes or no from what you observed in this run, then follow that branch. Step numbers count within the route unless a stage is named. After a jump into another route, carry on from there in order: the rest of that route, the routes below it that fit, then the stages after it. If a question keeps sending you back to the same step and the last two rounds changed nothing, stop and tell the user what keeps failing.

## Stage 1: Find the work

### A clear idea, one session

1. `grill`: Run `matt:grill-me`.

### A foggy idea, many sessions

1. `wayfinder`: Run `matt:wayfinder`.

### Bugs and errors

1. `collect`: Run `matt:research`. Question: which real problems do the error tracker, the logs and the open issues show? Capture them as a findings doc. Did you find a real problem worth fixing? If yes, this route is done. If no, stop and report to the user.

## Stage 2: Spec

1. `spec`: Run `matt:to-spec`.
2. `spec-attack`: Run `pstack:interrogate`. Scope: the spec from step 1, as a design. It only reports, so update the spec for every finding it proves.
3. `tickets`: Run `matt:to-tickets`.

## Stage 3: Build

### The spec has 1 to 5 tickets

1. `fast`: Run `matt:implement-spec`.
2. `fast-deslop`: Run `pstack:deslop`.
3. `fast-comments`: Run `pstack:no-comments`.

### The spec has 6 or more tickets

1. `build`: Run `matt:implement`. Take the next ticket that nothing blocks. Is every ticket built? If yes, go on to step 2. If no, repeat this step.
2. `qa`: Run `matt:tdd`. Write a failing test for each acceptance criterion that no test covers yet, then make it pass.
3. `ts`: Run `pstack:typescript-best-practices`. Bring every .ts and .tsx file this change touched in line with it. Skip this step when the change touched none.
4. `deslop`: Run `pstack:deslop`.
5. `comments`: Run `pstack:no-comments`.

## Stage 4: Test

1. `blast`: Run `pstack:blast-radius`. Fix anything it shows the change breaks.
2. `numbers`: Run `pstack:benchmark-checklist`. Skip this step when the change reports no speed or size number.

## Stage 5: Review

1. `review`: Run `matt:code-review`. Fix every issue it raises. Did this review raise no issues? If yes, go on to step 2. If no, repeat this step.
2. `panel`: Run `pstack:interrogate`. It only reports, so fix every finding it proves. Did it find no bugs or problems? If yes, go on to step 3. If no, go back to step 1.
3. `polish`: Run `pstack:thermo-nuclear-code-quality-review`. This is the final round, reached only when the reviews are clean. Apply the restructurings worth making without changing behaviour.

## Stage 6: Deploy

1. `deploy`: Run `matt:pr`. Then go back to step 1 of "Bugs and errors" in stage 1.
