---
name: matt-flow
description: "Take work from an idea to a pull request in five stages (plan, design, build, test, deploy) with Matt Pocock's skills. Use when the user asks for the Matt flow."
---

Work through the stages in order. Put the stages on your todo list first, then each route's steps as you start it.

In each stage, run every route that fits the task, top to bottom, and skip the others. A route under a heading fits when the heading describes the task; a route without one always runs. If no route of a stage fits, say so and go on to the next stage.

The word in backticks after a step's number is the step's id: its name, which stays the same when the steps are reordered. A step that names a skill means: invoke that skill and follow it to its end before moving on. If a step's note and the skill's own text disagree, the note wins. If the skill is not available, stop and tell the user which plugin to enable.

Running this playbook is the user's explicit request for each of its steps, including the ones that write tests. The repository's own rules still decide how a step is done: where they name a way to do it, such as how to open a pull request or which tests not to write, use that way and say so.

At a question, answer yes or no from what you observed in this run, then follow that branch. Step numbers count within the route unless a stage is named. After a jump into another route, carry on from there in order: the rest of that route, the routes below it that fit, then the stages after it. If a question keeps sending you back to the same step and the last two rounds changed nothing, stop and tell the user what keeps failing.

## Stage 1: Plan

### Get answers you lack

1. `research`: Run `matt:research`.
2. `questionnaire`: Run `matt:to-questionnaire`.

### Sharpen the idea into tickets

1. `grill`: Run `matt:grill-with-docs`.
2. `spec`: Run `matt:to-spec`.
3. `tickets`: Run `matt:to-tickets`.

### Chart a huge foggy job

1. `wayfinder`: Run `matt:wayfinder`.
2. `foggy-spec`: Run `matt:to-spec`.

## Stage 2: Design

### Try it with throwaway code

1. `handoff`: Run `matt:handoff`.
2. `prototype`: Run `matt:prototype`.

### Pick the words and the shape

1. `domain`: Run `matt:domain-modeling`.
2. `codebase`: Run `matt:codebase-design`.

## Stage 3: Build

### Build one piece

1. `implement`: Run `matt:implement`.

### Build the whole spec

1. `implement-spec`: Run `matt:implement-spec`.

### Fix a hard bug

1. `diagnose`: Run `matt:diagnosing-bugs`.
2. `bug-test`: Run `matt:tdd`.

## Stage 4: Test

### Check the change

1. `review`: Run `matt:code-review`. Fix every issue it raises. Did this review raise no issues? If yes, this route is done. If no, repeat this step.

## Stage 5: Deploy

### Open the pull request

1. `pr`: Run `matt:pr`.

### Do the human-only steps

1. `wizard`: Run `matt:wizard`.
