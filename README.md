# flows-bob

Playbooks assembled from other plugins' skills, for Claude Code and Codex. A playbook is a set: stages in order, each with one or more routes, and each route a run of steps that name the skills to run, with yes or no questions that decide where to go next.

Each enabled set becomes one skill of the `flows` plugin, such as `flows:strict-loop`.

## Assemble a set

```bash
python3 scripts/admin.py
```

The page opens in the browser and listens on this machine only. Stages are the columns of the board. Give a stage several routes and title each one with when it fits ("Fix a hard bug"): the agent runs the routes whose title fits the task and skips the others. Select a route, pick skills from the list on the left, add a yes or no question to a step and choose where each answer leads. An answer, or the plain "then" of a step without a question, can lead to any step of the set, which is how a set loops back to an earlier stage. Below the board are the diagram and the exact text the agent will read. Saving writes `sets/<name>.json` and rebuilds the plugin.

A set that is switched off stays in `sets/` and is left out of the plugin.

Skills come from the plugins in [sources.json](sources.json):

| Plugin | Repository |
| --- | --- |
| `matt` | [vladimir-fsh/matt-skills-bob](https://github.com/vladimir-fsh/matt-skills-bob) |
| `pstack` | [vladimir-fsh/pstack-bob](https://github.com/vladimir-fsh/pstack-bob) |

A source with a `port` entry follows these sets: its repository decides from them which skills an agent may start. Saving a set reruns that port in its sibling checkout, so a skill you add is opened and one you no longer use goes back to being yours alone. The port's files change with it; commit both repositories. A skill with a closed lock comes from a source that does not follow the sets, and a set cannot name it.

## Install

Install the source plugins first: a playbook only names their skills.

```bash
claude plugin marketplace add vladimir-fsh/flows-bob
claude plugin install flows@flows-bob --scope user
```

```bash
codex plugin marketplace add vladimir-fsh/flows-bob
codex plugin add flows@flows-bob
```

## What a playbook cannot do

The agent reads the playbook as text and decides each yes or no itself; nothing enforces the branch. Ask questions with an answer it can observe, such as "Do all tests pass?".

## How it stays current

A workflow checks every day that each skill a set names still exists in its source and can still be started by an agent. It fails when a source renamed, removed or locked one. It reads only the sources that a set names. A private source repository cannot be read there, so a set that names its skills fails the check until that repository is public or the workflow is given a token.
