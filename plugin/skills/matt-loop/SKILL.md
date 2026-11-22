---
name: matt-loop
description: "Turn an idea into a spec and tickets and build them, or triage bugs and errors and build each ready ticket, with a code review after every build that sends its findings back to triage, using Matt Pocock's skills. Use when the user asks for the Matt loop."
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

1. Run `matt:triage`. Request: triage every issue that needs attention.
2. Look at the issues that are ready for an agent. Is there at least one? If yes, go on to step 3. If no, stop and report to the user.
3. Take the oldest of them. Is it small enough to build as one piece? If yes, go on to step 1 of "One triaged ticket, small enough for one piece" in stage 3. If no, go on to step 1 of "One triaged ticket, too big for one piece" in stage 3.

## Stage 2: Spec

### The work came from an idea

1. Run `matt:to-spec`.
2. Run `matt:to-tickets`.

## Stage 3: Build

### The spec has 1 to 5 tickets

1. Run `matt:implement-spec`.
2. Run `matt:code-review`. If it raises issues, file each one on the issue tracker. Did this review raise no issues? If yes, this route is done. If no, go back to step 1 of "Bugs and errors" in stage 1.

### The spec has 6 or more tickets

1. Run `matt:implement`. Take the next ticket that nothing blocks. Is every ticket built? If yes, go on to step 2. If no, repeat this step.
2. Run `matt:tdd`. Write a failing test for each acceptance criterion that no test covers yet, then make it pass.
3. Run `matt:code-review`. If it raises issues, file each one on the issue tracker. Did this review raise no issues? If yes, go on to step 4. If no, go back to step 1 of "Bugs and errors" in stage 1.
4. Run `matt:pr`.

### One triaged ticket, small enough for one piece

1. Run `matt:implement`.
2. Run `matt:tdd`. Write a failing test for each acceptance criterion that no test covers yet, then make it pass.
3. Run `matt:code-review`. If it raises issues, file each one on the issue tracker. Did this review raise no issues? If yes, go back to step 2 of "Bugs and errors" in stage 1. If no, go back to step 1 of "Bugs and errors" in stage 1.

### One triaged ticket, too big for one piece

1. Run `matt:implement-spec`.
2. Run `matt:tdd`. Write a failing test for each acceptance criterion that no test covers yet, then make it pass.
3. Run `matt:code-review`. If it raises issues, file each one on the issue tracker. Did this review raise no issues? If yes, go back to step 2 of "Bugs and errors" in stage 1. If no, go back to step 1 of "Bugs and errors" in stage 1.
