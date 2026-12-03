# flows

Playbooks that an agent follows, assembled from the skills of other plugins.

## Language

**Set**:
The source description of one playbook: when to run it, and its stages.
_Avoid_: Flow, workflow, config

**Playbook**:
The text an agent reads and follows, generated from one enabled set.
_Avoid_: Flow, script, generated skill

**Stage**:
One part of a playbook, done in order with the others.
_Avoid_: Phase, column

**Route**:
A run of steps inside a stage. When a stage has several, each carries a title that says which tasks it fits.
_Avoid_: Path, track, lane

**Step**:
One instruction of a route: a skill to run, a note to follow, or both, with an optional yes or no question.
_Avoid_: Task, action, item

**Step id**:
The name of a step, unique in its set, that stays the same when steps are reordered.
_Avoid_: Log id, step name, step number
