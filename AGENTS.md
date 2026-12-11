# flows-bob

Playbooks assembled from other plugins' skills. `sets/*.json` is the source; `plugin/skills/` is generated from it, one skill per enabled set.

- Change a set in `sets/<name>.json`, or in the admin page (`python3 scripts/admin.py`), then run `python3 scripts/flows.py build`. `python3 scripts/flows.py check` names each rule a set breaks, and it fails, in CI too, when `plugin/skills/` is not what the sets generate.
- `build` reruns the `port` script of each source in `sources.json` inside its sibling checkout, which edits that repository's working tree: commit there too.
- The wording every playbook shares lives in `INTRO` and `BRANCHING` in `scripts/flows.py`.
- The build bumps the patch version. Bump minor or major by hand in both `plugin/.claude-plugin/plugin.json` and `plugin/.codex-plugin/plugin.json`.
