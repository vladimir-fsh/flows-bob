# Build the playbooks

The build command turns every enabled set into one playbook under `plugin/skills/` and raises the plugin's version when the text changed.

## Sub-features

- `build-generate` writes `plugin/skills/<set>/SKILL.md` for every enabled set.
- `build-bump` raises the patch version in both manifests when the playbooks' text changed.
- `build-current` changes nothing and keeps the version when the playbooks are already current.
- `build-refuse` writes nothing when a set has a problem.

## How to get to it (user POV)

- Run `python3 scripts/flows.py build` in a terminal.
- Save a set on the admin page, which builds.

## Driving it with control.py

Preconditions:

- A fresh run, and `control doctor "$RUN"` exits 0. Note the version it prints.

- **Current.** Run `control cli "$RUN" build`. Exit code 0 and stdout is `plugin/skills is current, plugin version <the noted version>.`
- **Generate and bump.** Change one word of a note in `$RUN/copy/sets/strict-loop.json`. Run `control cli "$RUN" build`. Exit code 0, stdout names the next patch version, `$RUN/copy/plugin/skills/strict-loop/SKILL.md` holds the new word, and both `$RUN/copy/plugin/.claude-plugin/plugin.json` and `$RUN/copy/plugin/.codex-plugin/plugin.json` carry the new version.
- **Check agrees.** Run `control cli "$RUN" check`. Exit code 0.
- **Refuse.** Change a step id in a set to `Review`. Run `control cli "$RUN" build`. Exit code 1, stderr names the set and the step, and no file under `$RUN/copy/plugin/` changed.

## Gotchas

- Every build that changes playbook text raises the version, so two builds in one change raise it twice.
- In a checkout with `../matt-skills-bob` or `../pstack-bob` beside it, the build reruns that repository's port. The copy has no such sibling, so this is not exercised here.
- A set with `"enabled": false` gets no playbook.
