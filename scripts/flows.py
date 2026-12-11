#!/usr/bin/env python3
"""Turn the sets in sets/ into the playbook skills of the flows plugin.

A set is one JSON file: when to run it, and stages whose routes are steps that
name skills from the plugins in sources.json. plugin/skills/ is output, one
skill per enabled set.
"""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SETS = ROOT / "sets"
SOURCES = ROOT / "sources.json"
PLUGIN = ROOT / "plugin"
SKILLS = PLUGIN / "skills"
MANIFESTS = (PLUGIN / ".claude-plugin/plugin.json", PLUGIN / ".codex-plugin/plugin.json")
SLUG = re.compile(r"[a-z][a-z0-9-]{0,39}")
SLUG_RULE = "use lowercase letters, digits and dashes, starting with a letter, 40 at most"
FRONTMATTER = re.compile(r"\A---\r?\n(.*?\r?\n)---\r?\n", re.DOTALL)
LOCK = re.compile(r"^disable-model-invocation:[ \t]*true[ \t]*$", re.MULTILINE)
DESCRIPTION = re.compile(r"^description:[ \t]*(.*?)[ \t]*$", re.MULTILINE)
FIXED_TARGETS = ("next", "stop")
PORT_NEEDS_A_PERSON = 2
INTRO = (
    "Work through the stages in order. Put the stages on your todo list first, then each route's steps as you start it.\n\n"
    "In each stage, run every route that fits the task, top to bottom, and skip the others. "
    "A route under a heading fits when the heading describes the task; a route without one always runs. "
    "If no route of a stage fits, say so and go on to the next stage.\n\n"
    "The word in backticks after a step's number is the step's id: its name, which stays the same when the steps are reordered. "
    "A step that names a skill means: invoke that skill and follow it to its end before moving on. "
    "If a step's note and the skill's own text disagree, the note wins. "
    "If the skill is not available, stop and tell the user which plugin to enable.\n\n"
    "Running this playbook is the user's explicit request for each of its steps, including the ones that write tests. "
    "The repository's own rules still decide how a step is done: where they name a way to do it, "
    "such as how to open a pull request or which tests not to write, use that way and say so."
)
BRANCHING = (
    "At a question, answer yes or no from what you observed in this run, then follow that branch. "
    "Step numbers count within the route unless a stage is named. "
    "After a jump into another route, carry on from there in order: the rest of that route, "
    "the routes below it that fit, then the stages after it. "
    "If a question keeps sending you back to the same step and the last two rounds changed nothing, "
    "stop and tell the user what keeps failing."
)


class FlowsError(Exception):
    pass


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    locked: bool
    # The skill's source follows these sets, so naming the skill is what unlocks it.
    unlockable: bool = False


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def unquoted(scalar):
    """Return the text of a one-line YAML scalar."""
    if len(scalar) > 1 and scalar[0] == scalar[-1] == '"':
        try:
            return json.loads(scalar)
        except ValueError:
            return scalar[1:-1]
    if len(scalar) > 1 and scalar[0] == scalar[-1] == "'":
        return scalar[1:-1].replace("''", "'")
    return scalar


def read_skill(plugin, path, follows_sets):
    frontmatter = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    header = frontmatter.group(1) if frontmatter else ""
    description = DESCRIPTION.search(header)
    text = unquoted(description.group(1)) if description else ""
    locked = bool(LOCK.search(header))
    return Skill(f"{plugin}:{path.parent.name}", text, locked, locked and follows_sets)


def load_source(source, remote=False):
    """Return one plugin's skills, from the sibling checkout when there is one."""
    local = ROOT / source["local"] / source["path"] if source.get("local") else None
    if local and local.is_dir() and not remote:
        return read_source(source["plugin"], local, str(local.resolve()), follows_sets=bool(source.get("port")))
    with tempfile.TemporaryDirectory() as scratch:
        clone = subprocess.run(
            ["git", "clone", "--quiet", "--depth=1", source["repository"], scratch],
            capture_output=True,
        )
        if clone.returncode:
            raise FlowsError(f"cannot read {source['plugin']} from {source['repository']}: {clone.stderr.decode().strip()}")
        return read_source(source["plugin"], Path(scratch) / source["path"], source["repository"])


def read_source(plugin, directory, origin, follows_sets=False):
    skills = [read_skill(plugin, path, follows_sets) for path in sorted(directory.glob("skills/*/SKILL.md"))]
    if not skills:
        raise FlowsError(f"{origin} has no skills under {directory.name}/skills")
    return {"plugin": plugin, "origin": origin, "skills": skills}


def load_catalog(remote=False, only=None):
    """Return every source's skills, or just those of the plugins named in only."""
    return [load_source(source, remote) for source in read_json(SOURCES) if only is None or source["plugin"] in only]


def skills_by_name(catalog):
    return {skill.name: skill for source in catalog for skill in source["skills"]}


def is_line(value):
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value and "\r" not in value


def routes_of(playbook):
    """Yield (stage number, route number, route) for the well-formed part of a set."""
    for stage_number, stage in enumerate(playbook.get("stages") or [], start=1):
        routes = stage.get("routes") if isinstance(stage, dict) else None
        for route_number, route in enumerate(routes if isinstance(routes, list) else [], start=1):
            if isinstance(route, dict):
                yield stage_number, route_number, route


def plugins_named(playbooks):
    """Return the plugins whose skills these sets name, so a check reads no other source."""
    return {
        step["skill"].split(":")[0]
        for playbook in playbooks.values() if isinstance(playbook, dict)
        for _, _, route in routes_of(playbook)
        for step in (route.get("steps") if isinstance(route.get("steps"), list) else [])
        if isinstance(step, dict) and isinstance(step.get("skill"), str)
    }


def step_problems(steps, where, all_ids, skills):
    problems = []
    leads_somewhere = lambda target: isinstance(target, str) and (target in FIXED_TARGETS or target in all_ids)
    for number, step in enumerate(steps, start=1):
        here = f"{where}, step {number}"
        step_id = step.get("id")
        if is_line(step_id) and not SLUG.fullmatch(step_id):
            problems.append(f"{here}: id: {SLUG_RULE}")
        if not is_line(step_id) or all_ids.count(step_id) > 1:
            problems.append(f"{here}: needs an id no other step has")
        for key in ("skill", "note", "check"):
            if step.get(key) and not is_line(step[key]):
                problems.append(f"{here}: {key} is one line of text")
        skill = step.get("skill")
        if not skill and not step.get("note"):
            problems.append(f"{here}: name a skill or write an instruction")
        if isinstance(skill, str) and skill:
            if ":" not in skill:
                problems.append(f"{here}: name the skill `{skill}` as <plugin>:<skill>")
            elif skill not in skills:
                problems.append(f"{here}: `{skill}` is not a skill of any source")
            elif skills[skill].locked and not skills[skill].unlockable:
                problems.append(f"{here}: only the user can start `{skill}`; unlock it in its port first")
        if step.get("check"):
            targets = [step.get("yes"), step.get("no")]
            if not all(leads_somewhere(target) for target in targets):
                problems.append(f"{here}: yes and no each lead to next, stop, or another step")
            elif targets[0] == targets[1]:
                problems.append(f"{here}: yes and no lead to the same place")
        elif step.get("then"):
            if not leads_somewhere(step["then"]):
                problems.append(f"{here}: then leads to next, stop, or another step")
            elif step["then"] == step.get("id"):
                problems.append(f"{here}: without a question it cannot lead back to itself")
    return problems


def problems_in(playbook, skills):
    """Return what stops this set from becoming a playbook, in the order a reader fixes it."""
    if not isinstance(playbook, dict):
        return ["a set is a JSON object"]
    problems = []
    name = playbook.get("name")
    if not isinstance(name, str) or not SLUG.fullmatch(name):
        problems.append(f"name: {SLUG_RULE}")
    if not is_line(playbook.get("description")):
        problems.append("description: say on one line when to run this set")
    if not isinstance(playbook.get("enabled"), bool):
        problems.append("enabled: true or false")
    stages = playbook.get("stages")
    if not isinstance(stages, list) or not stages:
        return problems + ["stages: add at least one stage"]
    all_ids = [
        step.get("id") for _, _, route in routes_of(playbook)
        for step in (route.get("steps") if isinstance(route.get("steps"), list) else []) if isinstance(step, dict)
    ]
    for stage_number, stage in enumerate(stages, start=1):
        where = f"stage {stage_number}"
        if not isinstance(stage, dict) or not is_line(stage.get("title")):
            problems.append(f"{where}: give it a title")
        routes = stage.get("routes") if isinstance(stage, dict) else None
        if not isinstance(routes, list) or not routes or not all(isinstance(route, dict) for route in routes):
            problems.append(f"{where}: add at least one route")
            continue
        for route_number, route in enumerate(routes, start=1):
            here = f"{where}, route {route_number}"
            title = route.get("title")
            if title and not is_line(title):
                problems.append(f"{here}: the title is one line of text")
            elif not title and len(routes) > 1:
                problems.append(f"{here}: give it a title that says when it fits; the stage has several routes")
            steps = route.get("steps")
            if not isinstance(steps, list) or not steps or not all(isinstance(step, dict) for step in steps):
                problems.append(f"{here}: add at least one step")
            else:
                problems += step_problems(steps, here, all_ids, skills)
    return problems


def tidy(text):
    return " ".join(text.split())


def normalised_step(step):
    clean = {"id": step["id"].strip()}
    for key in ("skill", "note", "check"):
        if step.get(key):
            clean[key] = tidy(step[key])
    if "check" in clean:
        clean["yes"], clean["no"] = step["yes"], step["no"]
    elif step.get("then") and step["then"] != "next":
        clean["then"] = step["then"]
    return clean


def normalised(playbook):
    """Return a valid set in the one shape written to disk."""
    return {
        "name": playbook["name"],
        "description": tidy(playbook["description"]),
        "enabled": playbook["enabled"],
        "stages": [
            {
                "title": tidy(stage["title"]),
                "routes": [
                    {
                        **({"title": tidy(route["title"])} if route.get("title") else {}),
                        "steps": [normalised_step(step) for step in route["steps"]],
                    }
                    for route in stage["routes"]
                ],
            }
            for stage in playbook["stages"]
        ],
    }


def sentence(text):
    return text if text[-1] in ".?!" else text + "."


@dataclass(frozen=True)
class Place:
    stage: int
    route: int
    title: str | None
    step: int
    steps_in_route: int


def places_of(playbook):
    """Map each step id to where a reader finds that step."""
    return {
        step["id"]: Place(stage_number, route_number, route.get("title"), step_number, len(route["steps"]))
        for stage_number, route_number, route in routes_of(playbook)
        for step_number, step in enumerate(route["steps"], start=1)
    }


def branch(target, here, places):
    if target == "stop":
        return "stop and report to the user"
    if target == "next":
        return "this route is done" if here.step == here.steps_in_route else f"go on to step {here.step + 1}"
    goal = places[target]
    if (goal.stage, goal.route) == (here.stage, here.route):
        if goal.step == here.step:
            return "repeat this step"
        return f"{'go back' if goal.step < here.step else 'skip'} to step {goal.step}"
    direction = "go back" if (goal.stage, goal.route) < (here.stage, here.route) else "go on"
    route = f' of "{goal.title}"' if goal.title else ""
    return f"{direction} to step {goal.step}{route} in stage {goal.stage}"


def render_steps(steps, places):
    lines = []
    for number, step in enumerate(steps, start=1):
        here = places[step["id"]]
        parts = [f"Run `{step['skill']}`."] if "skill" in step else []
        if "note" in step:
            parts.append(sentence(step["note"]))
        if "check" in step:
            question = step["check"] if step["check"][-1] == "?" else step["check"].rstrip(".!") + "?"
            parts.append(f"{question} If yes, {branch(step['yes'], here, places)}. If no, {branch(step['no'], here, places)}.")
        elif "then" in step:
            then = branch(step["then"], here, places)
            parts.append(f"Then {then}.")
        lines.append(f"{number}. `{step['id']}`: {' '.join(parts)}")
    return "\n".join(lines)


def render(playbook):
    """Return the SKILL.md of a valid, normalised set."""
    places = places_of(playbook)
    blocks = []
    for number, stage in enumerate(playbook["stages"], start=1):
        blocks.append(f"## Stage {number}: {stage['title']}")
        for route in stage["routes"]:
            if "title" in route:
                blocks.append(f"### {route['title']}")
            blocks.append(render_steps(route["steps"], places))
    branches = any("check" in step or "then" in step for _, _, route in routes_of(playbook) for step in route["steps"])
    intro = INTRO + ("\n\n" + BRANCHING if branches else "")
    description = json.dumps(playbook["description"], ensure_ascii=False)
    return f"---\nname: {playbook['name']}\ndescription: {description}\n---\n\n{intro}\n\n" + "\n\n".join(blocks) + "\n"


def load_sets():
    return {path.stem: read_json(path) for path in sorted(SETS.glob("*.json"))}


def all_problems(playbooks, skills):
    problems = []
    for stem, playbook in playbooks.items():
        found = problems_in(playbook, skills)
        if isinstance(playbook, dict) and playbook.get("name") != stem:
            found.insert(0, f"name: the file is {stem}.json, so the name is {stem}")
        problems += [f"{stem}: {problem}" for problem in found]
    return problems


def generate(playbooks):
    return {
        f"{name}/SKILL.md": render(normalised(playbook))
        for name, playbook in playbooks.items() if playbook["enabled"]
    }


def generated_now():
    return {
        path.relative_to(SKILLS).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(SKILLS.rglob("*")) if path.is_file()
    }


def manifest_version():
    versions = {read_json(path)["version"] for path in MANIFESTS}
    if len(versions) != 1:
        raise FlowsError(f"manifest versions differ: {sorted(versions)}")
    return versions.pop()


def bump_version():
    major, minor, patch = map(int, manifest_version().split("."))
    version = f"{major}.{minor}.{patch + 1}"
    for path in MANIFESTS:
        manifest = read_json(path)
        manifest["version"] = version
        write_json(path, manifest)
    return version


def regenerate_ports():
    """Rerun each sibling port that follows these sets, so it opens the skills they name; return what failed."""
    problems = []
    for source in read_json(SOURCES):
        checkout = ROOT / source["local"] if source.get("local") else None
        if not source.get("port") or not checkout or not (checkout / source["port"]).is_file():
            continue
        run = subprocess.run([sys.executable, str(checkout / source["port"])], cwd=checkout, capture_output=True, text=True)
        if run.returncode:
            detail = (run.stdout if run.returncode == PORT_NEEDS_A_PERSON else run.stderr).strip()
            problems.append(f"the port of {source['plugin']} did not regenerate cleanly:\n{detail}")
    return problems


def reserved_skills(playbooks, skills):
    """Name each skill a set uses that only the user can start."""
    return [
        f"{name}: `{step['skill']}` is reserved for the user; run scripts/flows.py build so its port opens it"
        for name, playbook in playbooks.items()
        for _, _, route in routes_of(playbook)
        for step in route["steps"]
        if step.get("skill") in skills and skills[step["skill"]].locked
    ]


def build(catalog):
    """Rewrite plugin/skills from sets/; return the problems that stopped it, the plugin version and the catalog."""
    playbooks = load_sets()
    problems = all_problems(playbooks, skills_by_name(catalog))
    if problems:
        return problems, manifest_version(), catalog
    problems = regenerate_ports()
    catalog = load_catalog()
    problems += reserved_skills(playbooks, skills_by_name(catalog))
    if problems:
        return problems, manifest_version(), catalog
    files, before = generate(playbooks), generated_now()
    if files == before:
        return [], manifest_version(), catalog
    if SKILLS.exists():
        shutil.rmtree(SKILLS)
    SKILLS.mkdir(parents=True)
    for relative_path, text in files.items():
        path = SKILLS / relative_path
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
    return [], bump_version() if before else manifest_version(), catalog


def check(catalog):
    playbooks = load_sets()
    problems = all_problems(playbooks, skills_by_name(catalog))
    if not problems:
        problems = reserved_skills(playbooks, skills_by_name(catalog))
    if not problems and generate(playbooks) != generated_now():
        problems.append("plugin/skills differs from what sets/ generates; run scripts/flows.py build")
    manifest_version()
    return problems


def catalog_as_json(catalog):
    return [{**source, "skills": [asdict(skill) for skill in source["skills"]]} for source in catalog]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    parser.add_argument("--remote", action="store_true", help="read sources from their repositories, not sibling checkouts")
    args = parser.parse_args()
    catalog = load_catalog(args.remote, plugins_named(load_sets()))
    if args.command == "build":
        problems, version, _ = build(catalog)
        if not problems:
            print(f"plugin/skills is current, plugin version {version}.")
    else:
        problems = check(catalog)
        if not problems:
            print("Every set names skills its sources ship, and plugin/skills is what sets/ generates.")
    if problems:
        raise FlowsError("\n".join(problems))


if __name__ == "__main__":
    try:
        main()
    except FlowsError as error:
        sys.exit(str(error))
