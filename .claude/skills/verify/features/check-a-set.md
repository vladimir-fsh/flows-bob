# Check a set

The check command tells a set author whether every set can become a playbook and whether the committed playbooks are what the sets generate. It prints one line per problem, each naming the set and the place, and exits with code 1.

## Sub-features

- `check-pass` prints one line of success and exits 0 when every set is sound and the playbooks are current.
- `check-step-id` refuses a step id that is not lowercase letters, digits and dashes, starting with a letter, 40 at most.
- `check-missing-id` refuses a missing, blank or repeated step id.
- `check-unknown-skill` refuses a step that names a skill no source ships.
- `check-stale` reports playbooks that differ from what the sets generate.

## How to get to it (user POV)

- Run `python3 scripts/flows.py check` in a terminal.
- Push to GitHub: the `Check` workflow runs the same command.

## Driving it with control.py

Preconditions:

- A fresh run, and `control doctor "$RUN"` exits 0.

- **Pass.** Run `control cli "$RUN" check`. Exit code 0 and stdout is `Every set names skills its sources ship, and plugin/skills is what sets/ generates.`
- **Badly shaped step id.** In `$RUN/copy/sets/strict-loop.json` change the first step's `"id": "log"` to `"id": "Review"`. Run `control cli "$RUN" check`. Exit code 1 and stderr is `strict-loop: stage 1, route 1, step 1: id: use lowercase letters, digits and dashes, starting with a letter, 40 at most`.
- **Blank step id.** Change that id to `""`. Run `control cli "$RUN" check`. Exit code 1 and stderr holds `strict-loop: stage 1, route 1, step 1: needs an id no other step has` and no line about its shape.
- **Unknown skill.** Restore the id and change that step's `"skill"` to `"matt:gone"`. Run `control cli "$RUN" check`. Exit code 1 and stderr holds `` `matt:gone` is not a skill of any source ``.
- **Stale playbooks.** Restore the set, then change one word of a note in `$RUN/copy/sets/strict-loop.json`. Run `control cli "$RUN" check`. Exit code 1 and stderr is `plugin/skills differs from what sets/ generates; run scripts/flows.py build`.

## Gotchas

- The check stops at the first kind of problem: while any set has a problem, it does not report stale playbooks.
- One refused set fails the check for every set.
- A step whose id changes must have every branch that points at it changed too, or the check reports the branch instead.
- The check reads sources from GitHub in the copy; without the network it fails with `cannot read matt from …`.
