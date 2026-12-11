---
name: strict-loop
description: "Take an idea to a tested, reviewed and attacked branch with matt's and pstack's skills: a spec and tickets, then design and build one ticket at a time, then prove, review and attack the whole branch, with a fix loop and a hard limit on every check. Use when the user asks for the strict loop."
---

Work through the stages in order. Put the stages on your todo list first, then each route's steps as you start it.

In each stage, run every route that fits the task, top to bottom, and skip the others. A route under a heading fits when the heading describes the task; a route without one always runs. If no route of a stage fits, say so and go on to the next stage.

The word in backticks after a step's number is the step's id: its name, which stays the same when the steps are reordered. A step that names a skill means: invoke that skill and follow it to its end before moving on. If a step's note and the skill's own text disagree, the note wins. If the skill is not available, stop and tell the user which plugin to enable.

Running this playbook is the user's explicit request for each of its steps, including the ones that write tests. The repository's own rules still decide how a step is done: where they name a way to do it, such as how to open a pull request or which tests not to write, use that way and say so.

At a question, answer yes or no from what you observed in this run, then follow that branch. Step numbers count within the route unless a stage is named. After a jump into another route, carry on from there in order: the rest of that route, the routes below it that fit, then the stages after it. If a question keeps sending you back to the same step and the last two rounds changed nothing, stop and tell the user what keeps failing.

## Stage 1: Plan

### Every task, first: open the log and take in the rules of this run

1. `log`: Run `pstack:show-me-your-work`. This is the LOG rule. Keep `decisions.tsv` for the whole run, starting now. Write one row for every step you finish and one for every yes or no question you answer. The phase cell is the step's id, printed after its number. A question's row gives the answer, the reason and the round, such as `no, round N of M`. The row of a step that ran subagents or outside models lists the models. Each requirement's score is its own row, with the round. A stop on a limit gets a row that names the limit. After any summary of this conversation, read this playbook and the last rows of the log again before the next step.
2. `levels`: This is the LEVELS rule, for every review and attack in this playbook (`pstack:interrogate`, `matt:code-review`, `pstack:thermo-nuclear-code-quality-review`). Give each finding one level. Blocking: a run on the current commit shows the failure, and it is a bug a user would meet, a failing test, or a mismatch with the spec. A problem that was there before this change never blocks. A rare case never blocks either: an input or a setup that no product reaches in normal use, such as a script that dispatches the same event twice or two copies of a library on one page. No fix writes code for a rare case; the report lists it as a known limit. Important: a real problem that no run proves, or one outside this change. Minor: style, taste, or something that could be better. Only a blocking finding sends you back to fix. Important and minor findings go to the report. Hand this rule to every reviewer and adversary you spawn.
3. `fixing`: This is the FIXING rule, for every fix a failed check asks for. Find the root cause first. Then write a failing test for the finding. Then fix it. Change only what the finding requires, with no refactoring on the side. Then run every test. An old test that fails now is part of the same fix, so mend it before you go back to the review.
4. `rounds`: This is the ROUNDS rule. A review or attack that you enter again after a fix is a repeat round. A repeat round checks two things only: whether the blocking findings of the round before are fixed, and whether the fix itself broke anything. It does not read the whole diff again. The rule says stop when the round before had blocking findings and this round has as many or more, because the fixes do not converge. On that stop, show the user the findings of both rounds and offer to go back to the architect step.
5. `scoring`: This is the SCORING rule, for the Spec axis of `matt:code-review`. Score every requirement from 0 to 10 and link the test or run that proves the score. Without proof a score is 5 at most. The scale: 0 is not done; 3 is the main scenario failing; 5 is the main scenario working but not proven by a run, or with important cases missed; 7 is working and proven, with gaps at the edges; 9 is done in full and proven by tests and on the app; 10 is the same with every edge case of the spec closed. The report carries a table of requirement, score, proof and what is missing for a 10, then the lowest and the mean score. The threshold is 8: a requirement below it sends you back to fix, and that return counts under LIMITS. The rule says stop when a score did not rise after its fix. Put this rule in the Spec sub-agent's brief and lift its word limit for the table.
6. `limits`: This is the LIMITS rule. Every number that bounds a loop lives here and nowhere else. Spec edits: 2. Design fix rounds for one ticket: 2. Returns that the attack of the Test stage may cause: 2. Returns from failed checks: the rule says stop when a return would be the 4th from any check, or the 3rd from the same check. The Build stage keeps that count for each ticket and starts it again at the next ticket. The Test stage keeps one count for the whole stage. Count from the rows of the log. On any stop, report every open problem with its proof. The only clean end of this playbook is the final run of the Test stage passing.
7. `local`: This is the LOCAL rule. Commit to the current branch only. Never push and never open a pull request: this playbook has no ship stage.

### A clear idea to sharpen into tickets

1. `grill`: Run `matt:grill-with-docs`.

### A huge, foggy job

1. `wayfinder`: Run `matt:wayfinder`. The destination is a set of decisions firm enough to write one spec from.

### Every task, last: write the spec, attack it, cut the tickets

1. `spec`: Run `matt:to-spec`.
2. `spec-attack`: Run `pstack:interrogate`. Scope: the spec, as a design. A proven problem is a finding that interrogate verified by a run and that is about what the spec asks for: a behaviour that is wrong, missing, or at odds with another part of the spec. A finding about wording alone, where the behaviour the spec asks for is right, is minor: it is not a proven problem, it does not count under ROUNDS, and it never makes a spec edit on its own. After a spec edit this is a repeat round under ROUNDS. Did it prove a problem in what the spec asks for? If yes, go on to step 3. If no, skip to step 4.
3. `spec-edit`: Edit nothing when the spec edits of LIMITS are used up, or when ROUNDS says stop. In that case show the user every open finding with its proof, and cut no tickets. Otherwise edit the spec for each proven problem, and fix the minor wording findings in the same edit. Change nothing else. Did you edit the spec? If yes, go back to step 2. If no, stop and report to the user.
4. `tickets`: Run `matt:to-tickets`. Mark every ticket as shape settled or shape contested, and say why. When in doubt, mark it contested. Write acceptance criteria that SCORING can score one by one.

## Stage 2: Design, for the current ticket

1. `ticket`: Take the next unbuilt ticket in dependency order, one that no unbuilt ticket blocks. Write down the commit it starts from. Its count of returns starts at zero.
2. `architect`: Run `pstack:architect`. Sketch the types and signatures for this ticket only, starting from the ticket's mark and its reason. Do not run arena from inside it. Did more than one admissible shape come out, with nothing in the spec to choose between them? If yes, go on to step 3. If no, go on to step 1 of "The arena did not run for this ticket" in stage 3.
3. `arena`: Run `pstack:arena`. Each candidate writes this ticket's code in one of the rival shapes. Take the best version and commit it to this branch by LOCAL.
4. `design-attack`: Run `pstack:interrogate`. Scope: the version the arena picked, as the diff from the ticket's start commit. Level each finding by LEVELS. After a fix this is a repeat round under ROUNDS. Did it leave a blocking finding? If yes, go on to step 5. If no, go on to step 1 of "The arena ran for this ticket" in stage 3.
5. `design-budget`: Count the fix rounds already made on this ticket's arena version. When the design fix rounds of LIMITS are used up, put the findings still open into the report with their proof. Is a fix round left? If yes, go on to step 6. If no, go on to step 1 of "The arena ran for this ticket" in stage 3.
6. `design-cause`: Run `pstack:principle-fix-root-causes`. Go no further when ROUNDS says stop. Otherwise trace each blocking finding to its root cause. Do the rules let this fix go ahead? If yes, go on to step 7. If no, stop and report to the user.
7. `design-premise`: Run `pstack:principle-attack-the-premise`. Skip this step unless an earlier fix that rests on the same premise already failed this same check. Otherwise write that premise down and test it directly before you write the next fix.
8. `design-fix`: Run `pstack:tdd`. Fix the picked version by FIXING. Then go back to step 4.

## Stage 3: Build, for the current ticket

### The arena did not run for this ticket

1. `implement`: Run `matt:implement`. Build the current ticket. Take the seams for its tests from the architect's sketch and do not ask the user to confirm them. Its call to code-review is this ticket's one full review: the fixed point is the ticket's start commit, so do not ask the user for it, and LEVELS and SCORING apply, scored against the ticket's acceptance criteria. LOCAL applies to its commit.

### The arena ran for this ticket

1. `arena-tests`: Run `matt:tdd`. The code is already there. Write a test for each acceptance criterion that no test covers yet, and make it pass where it fails. Take the seams from the architect's sketch and do not ask the user to confirm them.
2. `arena-review`: Run `matt:code-review`. This is the ticket's one full review. The fixed point is the ticket's start commit, so do not ask the user for it. LEVELS and SCORING apply, scored against the ticket's acceptance criteria.

### Every ticket: gate the review, clean up, verify

1. `review-gate`: Read the verdict of this ticket's latest code-review round. Did it leave a blocking finding, or a requirement below the SCORING threshold? If yes, go on to step 1 of "Only when a check of this ticket sent you here: fix, then go back to the review gate" in stage 3. If no, go on to step 2.
2. `behavior`: Run `pstack:principle-test-behavior-not-implementation`. Scope: the tests in the diff from the ticket's start commit. Rewrite each test that asserts internals so it asserts what the code's users can observe.
3. `typescript`: Run `pstack:typescript-best-practices`. Bring every .ts and .tsx file this ticket touched in line with it. Skip this step when the ticket touched none.
4. `deslop`: Run `pstack:deslop`. Scope: the diff from the ticket's start commit.
5. `comments`: Run `pstack:no-comments`. Scope: the diff from the ticket's start commit. Do not run arena from inside it.
6. `verify`: Run every test, then check the ticket on the running app, with the repository's verification skill when it has one. Did every test pass and the app do what the ticket asks? If yes, go on to step 7. If no, go on to step 1 of "Only when a check of this ticket sent you here: fix, then go back to the review gate" in stage 3.
7. `ticket-done`: Commit the ticket by LOCAL and mark it built. Is every ticket built? If yes, go on to step 1 of "Every branch: prove, review, attack, finish" in stage 4. If no, go back to step 1 in stage 2.

### Only when a check of this ticket sent you here: fix, then go back to the review gate

1. `build-cause`: Run `pstack:principle-fix-root-causes`. Count this return for the ticket. Go no further when LIMITS, ROUNDS or SCORING says stop. Otherwise trace what failed to its root cause. Do the rules let this return go ahead? If yes, go on to step 2. If no, stop and report to the user.
2. `build-premise`: Run `pstack:principle-attack-the-premise`. Skip this step unless an earlier fix that rests on the same premise already failed this same check. Otherwise write that premise down and test it directly before you write the next fix.
3. `build-fix`: Run `pstack:tdd`. Fix by FIXING.
4. `re-review`: Run `matt:code-review`. A repeat round under ROUNDS, from the same fixed point. Score again only the requirements that were below the SCORING threshold. Then go back to step 1 of "Every ticket: gate the review, clean up, verify" in stage 3.

## Stage 4: Test, for the whole branch

### Every branch: prove, review, attack, finish

1. `blast`: Run `pstack:blast-radius`. Scope: the whole branch against its base. One pass by you: do not run it as an arena. Did it prove that the branch breaks something? If yes, go on to step 1 of "Only when a check of this stage sent you here: fix, then start the stage again" in stage 4. If no, go on to step 2.
2. `verification`: Run `pstack:create-verification-skill`. Skip this step when the repository already has a verification skill.
3. `swarm`: Run `pstack:swarm`. The workers run the test suite and drive the app through the spec's user stories with the verification skill, on the current commit. Did every worker report PASS, with no gap? If yes, go on to step 4. If no, go on to step 1 of "Only when a check of this stage sent you here: fix, then start the stage again" in stage 4.
4. `branch-review`: Run `matt:code-review`. The fixed point is the branch's base, so do not ask the user for it. LEVELS and SCORING apply, scored against the spec's user stories. After a fix this is a repeat round under ROUNDS that scores again only the stories that were below the threshold. Did it leave a blocking finding, or a user story below the SCORING threshold? If yes, go on to step 1 of "Only when a check of this stage sent you here: fix, then start the stage again" in stage 4. If no, go on to step 5.
5. `attack`: Run `pstack:interrogate`. Scope: the whole diff of the branch. Level each finding by LEVELS. After a fix this is a repeat round under ROUNDS. Did it leave a blocking finding? If yes, go on to step 6. If no, skip to step 7.
6. `attack-budget`: Count the returns this attack has already caused in this stage. When the attack's returns of LIMITS are used up, put the findings still open into the report with their proof. Is a return left? If yes, go on to step 1 of "Only when a check of this stage sent you here: fix, then start the stage again" in stage 4. If no, go on to step 7.
7. `quality`: Run `pstack:thermo-nuclear-code-quality-review`. One pass in the whole run: skip this step when it has already run. Apply the restructurings that do not change behaviour, then run every test. Level the rest by LEVELS for the report. Nothing it finds sends you back.
8. `final`: Run every test and drive the app on the last commit, after every edit above. The playbook may end only after this step passes. Did every test pass and the app behave on the last commit? If yes, go on to step 9. If no, go on to step 1 of "Only when a check of this stage sent you here: fix, then start the stage again" in stage 4.
9. `report`: Write the report: the SCORING table, every finding still open with its level and proof, and each limit that was reached. Then close the log as `pstack:show-me-your-work` says. Then stop and report to the user.

### Only when a check of this stage sent you here: fix, then start the stage again

1. `test-cause`: Run `pstack:principle-fix-root-causes`. Count this return for the stage. Go no further when LIMITS, ROUNDS or SCORING says stop. Otherwise trace what failed to its root cause. Do the rules let this return go ahead? If yes, go on to step 2. If no, stop and report to the user.
2. `test-premise`: Run `pstack:principle-attack-the-premise`. Skip this step unless an earlier fix that rests on the same premise already failed this same check. Otherwise write that premise down and test it directly before you write the next fix.
3. `test-fix`: Run `pstack:tdd`. Fix by FIXING.
4. `test-behavior`: Run `pstack:principle-test-behavior-not-implementation`. Scope: the tests in this fix. Rewrite each test that asserts internals so it asserts what the code's users can observe.
5. `test-deslop`: Run `pstack:deslop`. Scope: this fix.
6. `test-comments`: Run `pstack:no-comments`. Scope: this fix. Do not run arena from inside it. Then go back to step 1 of "Every branch: prove, review, attack, finish" in stage 4.
