---
name: matt-loop
description: "Turn an idea or a pile of bugs and errors into a spec and tickets, build them, review with one model and then with several, polish once the reviews are clean, open a pull request, then collect problems again, with Matt Pocock's skills and pstack's reviews. Use when the user asks for the Matt loop."
---

Work through the stages in order. Put the stages on your todo list first, then each route's steps as you start it.

In each stage, run every route that fits the task, top to bottom, and skip the others. A route under a heading fits when the heading describes the task; a route without one always runs. If no route of a stage fits, say so and go on to the next stage.

A step that names a skill means: invoke that skill and follow it to its end before moving on. If the skill is not available, stop and tell the user which plugin to enable.

At a question, answer yes or no from what you observed in this run, then follow that branch. Step numbers count within the route unless a stage is named. After a jump into another route, carry on from there: finish that route, then the stages after it. If a question keeps sending you back to the same step and the last two rounds changed nothing, stop and tell the user what keeps failing.

## Stage 1: Find the work

### A clear idea, one session

1. Run `matt:grill-me`.

### A foggy idea, many sessions

1. Run `matt:wayfinder`.

### Bugs and errors

1. Run `matt:research`. Question: which real problems do the error tracker, the logs and the open issues show? Capture them as a findings doc. Did you find a real problem worth fixing? If yes, this route is done. If no, stop and report to the user.

## Stage 2: Spec

1. Run `matt:to-spec`.
2. Run `matt:to-tickets`.

## Stage 3: Build

### The spec has 1 to 5 tickets

1. Run `matt:implement-spec`.
2. Run `pstack:deslop`.
3. Run `pstack:no-comments`.
4. Run `matt:code-review`. Fix every issue it raises. Did this review raise no issues? If yes, go on to step 5. If no, repeat this step.
5. Run `pstack:interrogate`. It only reports, so fix every finding it proves. Did it find no bugs or problems? If yes, go on to step 6. If no, go back to step 4.
6. Run `pstack:thermo-nuclear-code-quality-review`. This is the final round, reached only when the reviews are clean. Apply the restructurings worth making without changing behaviour.

### The spec has 6 or more tickets

1. Run `matt:implement`. Take the next ticket that nothing blocks. Is every ticket built? If yes, go on to step 2. If no, repeat this step.
2. Run `matt:tdd`. Write a failing test for each acceptance criterion that no test covers yet, then make it pass.
3. Run `pstack:typescript-best-practices`. Bring every .ts and .tsx file this change touched in line with it. Skip this step when the change touched none.
4. Run `pstack:deslop`.
5. Run `pstack:no-comments`.
6. Run `matt:code-review`. Fix every issue it raises. Did this review raise no issues? If yes, go on to step 7. If no, repeat this step.
7. Run `pstack:interrogate`. It only reports, so fix every finding it proves. Did it find no bugs or problems? If yes, go on to step 8. If no, go back to step 6.
8. Run `pstack:thermo-nuclear-code-quality-review`. This is the final round, reached only when the reviews are clean. Apply the restructurings worth making without changing behaviour.
9. Run `matt:pr`. Then go back to step 1 of "Bugs and errors" in stage 1.
