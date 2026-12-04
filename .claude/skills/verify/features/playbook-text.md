# Read a playbook

A playbook is the text an agent follows. It opens with the shared instructions, then lists stages, routes and numbered steps. Each step shows its step id in backticks after its number, then the skill to run, the note, and the question with its branches.

## Sub-features

- `text-opening` carries the shared opening text, with the sentence that says what the word after a step's number is.
- `text-step-id` shows each step as `N. \`<step id>\`: …`, in the order of the set.
- `text-branches` words each branch with step numbers, route titles and stage numbers, never a step id.
- `text-frontmatter` starts with the set's name and description as YAML frontmatter.

## How to get to it (user POV)

- Open `plugin/skills/<set>/SKILL.md`.
- Invoke the skill `flows:<set>` in an agent that has the plugin installed.
- Read the preview on the admin page.

## Driving it with control.py

Preconditions:

- A fresh run, and `control doctor "$RUN"` exits 0.
- `control cli "$RUN" check` exits 0, so the playbooks in the copy are what the sets generate.

- **Step ids.** Run `grep -cE '^[0-9]+\. `[a-z][a-z0-9-]*`: ' "$RUN/copy/plugin/skills/strict-loop/SKILL.md"`. The count equals the number of steps in `$RUN/copy/sets/strict-loop.json`, and the ids appear in the set's order.
- **Opening sentence.** Run `grep -c "The word in backticks after a step's number is the step's id" "$RUN/copy/plugin/skills/strict-loop/SKILL.md"`. The count is 1.
- **Branches.** Run `grep -cE '(to|of) step `' "$RUN/copy/plugin/skills/strict-loop/SKILL.md"`. The count is 0.
- **A new step.** Add a step `{"id": "probe", "note": "Say hello"}` at the end of a route in `$RUN/copy/sets/strict-loop.json`, run `control cli "$RUN" build`, and read the route in `$RUN/copy/plugin/skills/strict-loop/SKILL.md`. Its last line is `N. \`probe\`: Say hello.`
- **Proof.** Copy the playbook to `$RUN/evidence/`.

## Gotchas

- `plugin/skills/` is output. Change the set and build; a hand edit is overwritten and fails the check.
- A set with no question and no "then" carries no paragraph about branches.
- The installed plugin serves the version in its cache, not this checkout, until the plugin is updated.
