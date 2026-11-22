---
name: matt-flow
description: "Take an idea through a grilled plan, a spec, tickets, the build and a review to a pull request, using Matt Pocock's skills. Use when the user asks for the Matt flow."
---

Follow these steps in order. Put them on your todo list first, one item per step.

A step that names a skill means: invoke that skill and follow it to its end before moving on. If the skill is not available, stop and tell the user which plugin to enable.

At a question, answer yes or no from what you observed in this run, then follow that branch. If a branch sends you to the same step a third time, stop and tell the user what keeps failing.

1. Run `matt:grill-with-docs`.
2. Run `matt:to-spec`.
3. Run `matt:to-tickets`.
4. Run `matt:implement-spec`.
5. Run `matt:code-review`. Fix every issue it raises. Did this review raise no issues? If yes, go on to step 6. If no, repeat this step.
6. Run `matt:pr`.
