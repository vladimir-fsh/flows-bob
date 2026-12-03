# flows-bob

Playbooks assembled from other plugins' skills. `sets/*.json` is the source; `plugin/skills/` is output, one skill per enabled set.

- Change a set in `sets/<name>.json`, or in the admin page (`python3 scripts/admin.py`), then run `python3 scripts/flows.py build`. Edits made inside `plugin/skills/` are overwritten on the next build, and CI fails on them.
- A step names a skill as `<plugin>:<skill>`. The plugins a set may draw from are listed in `sources.json`; a source is read from its sibling checkout (`local`) when that exists, otherwise from its repository.
- `python3 scripts/flows.py check` fails when a set names a skill no source ships, or one that only the user can start.
- A source with `port` in `sources.json` follows these sets: `build` reruns that script in the sibling checkout, which opens the skills the sets name and reserves the rest for the user. It edits the other repository's working tree, so commit there too. A source without `port` keeps its own locks.
- A set is stages, a stage is routes, a route is steps. A route's title says when it fits; a stage with several routes needs a title on each.
- Steps point at each other by `id`, never by number, so reordering keeps every branch attached. A branch (`yes`, `no`, or `then` on a step without a question) leads to `next`, `stop`, or any step of the set. The playbook prints each step's `id` after the step's number, so an `id` is lowercase letters, digits and dashes.
- The wording every playbook shares lives in `INTRO` and `BRANCHING` in `scripts/flows.py`.
- The build bumps the patch version in both manifests whenever the output changes. Bump minor or major by hand in both `plugin/.claude-plugin/plugin.json` and `plugin/.codex-plugin/plugin.json`.
