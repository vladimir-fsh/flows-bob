# flows-bob verification map

This directory is the maintained source for verifying what a user of flows-bob can see and do. Read this index before driving, then use the matching feature file as the recipe.

## Baseline preconditions

- Start a run with `RUN=$(python3 .claude/skills/verify/scripts/control.py start)`.
- Run `python3 .claude/skills/verify/scripts/control.py doctor "$RUN"` and require exit code 0.
- The network reaches github.com: the copy reads the `matt` and `pstack` plugins from their repositories.
- Never run `build`, or save in the admin page, in the checkout itself.

## Driving conventions

- `control` below stands for `python3 .claude/skills/verify/scripts/control.py`.
- Start every recipe from a fresh run unless its preconditions say otherwise: a build or a save changes the copy.
- Edit a set in `$RUN/copy/sets/`, as its author would.
- Treat every command as literal.

## Proof and skip reporting

- Command proof is the evidence file `control` names: the command, the exit code, stdout and stderr.
- A build's proof includes the generated playbook text and both manifest versions.
- An admin proof includes the request, the status and the response.
- Record the sub-feature ID with every artifact.
- Report a path you could not reach with the command you tried and what was missing. Do not report it as verified through another path.

## Feature entry contract

Each feature file starts with an H1 title and one paragraph on what the user sees. It then has four H2 sections in this order: `Sub-features`, `How to get to it (user POV)`, `Driving it with control.py`, `Gotchas`.

## Features

- [Check a set](./check-a-set.md) covers a passing check, each kind of refused set, and stale playbooks.
- [Build the playbooks](./build-playbooks.md) covers generating playbooks, the version bump, and a build that changes nothing.
- [Read a playbook](./playbook-text.md) covers the text an agent reads: the opening text, step lines with their step ids, and branches.
- [Assemble a set on the admin page](./admin-page.md) covers the page's state, preview, save and delete.
