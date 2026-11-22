#!/usr/bin/env python3
"""Turn the sets in sets/ into the playbook skills of the flows plugin.

A set is one JSON file: when to run it, and steps that name skills from the
plugins in sources.json. plugin/skills/ is output, one skill per enabled set.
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
SET_NAME = re.compile(r"[a-z][a-z0-9-]{0,39}")
FRONTMATTER = re.compile(r"\A---\r?\n(.*?\r?\n)---\r?\n", re.DOTALL)
LOCK = re.compile(r"^disable-model-invocation:[ \t]*true[ \t]*$", re.MULTILINE)
DESCRIPTION = re.compile(r"^description:[ \t]*(.*?)[ \t]*$", re.MULTILINE)
FIXED_TARGETS = ("next", "stop")
INTRO = (
    "Follow these steps in order. Put them on your todo list first, one item per step.\n\n"
    "A step that names a skill means: invoke that skill and follow it to its end before moving on. "
    "If the skill is not available, stop and tell the user which plugin to enable."
)
BRANCHING = (
    "At a question, answer yes or no from what you observed in this run, then follow that branch. "
    "If a branch sends you to the same step a third time, stop and tell the user what keeps failing."
)


class FlowsError(Exception):
    pass


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    locked: bool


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


def read_skill(plugin, path):
    frontmatter = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    header = frontmatter.group(1) if frontmatter else ""
    description = DESCRIPTION.search(header)
    text = unquoted(description.group(1)) if description else ""
    return Skill(f"{plugin}:{path.parent.name}", text, bool(LOCK.search(header)))


def load_source(source, remote=False):
    """Return one plugin's skills, from the sibling checkout when there is one."""
    local = ROOT / source["local"] / source["path"] if source.get("local") else None
    if local and local.is_dir() and not remote:
        return read_source(source["plugin"], local, str(local.resolve()))
    with tempfile.TemporaryDirectory() as scratch:
        clone = subprocess.run(
            ["git", "clone", "--quiet", "--depth=1", source["repository"], scratch],
            capture_output=True,
        )
        if clone.returncode:
            raise FlowsError(f"cannot read {source['plugin']} from {source['repository']}: {clone.stderr.decode().strip()}")
        return read_source(source["plugin"], Path(scratch) / source["path"], source["repository"])


def read_source(plugin, directory, origin):
    skills = [read_skill(plugin, path) for path in sorted(directory.glob("skills/*/SKILL.md"))]
    if not skills:
        raise FlowsError(f"{origin} has no skills under {directory.name}/skills")
    return {"plugin": plugin, "origin": origin, "skills": skills}


def load_catalog(remote=False):
    return [load_source(source, remote) for source in read_json(SOURCES)]


def skills_by_name(catalog):
    return {skill.name: skill for source in catalog for skill in source["skills"]}


def is_line(value):
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value and "\r" not in value


def problems_in(playbook, skills):
    """Return what stops this set from becoming a playbook, in the order a reader fixes it."""
    if not isinstance(playbook, dict):
        return ["a set is a JSON object"]
    problems = []
    name = playbook.get("name")
    if not isinstance(name, str) or not SET_NAME.fullmatch(name):
        problems.append("name: use lowercase letters, digits and dashes, starting with a letter, 40 at most")
    if not is_line(playbook.get("description")):
        problems.append("description: say on one line when to run this set")
    if not isinstance(playbook.get("enabled"), bool):
        problems.append("enabled: true or false")
    steps = playbook.get("steps")
    if not isinstance(steps, list) or not steps or not all(isinstance(step, dict) for step in steps):
        return problems + ["steps: add at least one step"]
    ids = [step.get("id") for step in steps]
    for number, step in enumerate(steps, start=1):
        where = f"step {number}"
        if not is_line(step.get("id")) or ids.count(step["id"]) > 1:
            problems.append(f"{where}: needs an id no other step has")
        for key in ("skill", "note", "check"):
            if step.get(key) and not is_line(step[key]):
                problems.append(f"{where}: {key} is one line of text")
        skill = step.get("skill")
        if not skill and not step.get("note"):
            problems.append(f"{where}: name a skill or write an instruction")
        if isinstance(skill, str) and skill:
            if skill not in skills:
                problems.append(f"{where}: `{skill}` is not a skill of any source")
            elif skills[skill].locked:
                problems.append(f"{where}: only the user can start `{skill}`; unlock it in its port first")
        if step.get("check"):
            targets = [step.get("yes"), step.get("no")]
            if any(not isinstance(target, str) or (target not in FIXED_TARGETS and target not in ids) for target in targets):
                problems.append(f"{where}: yes and no each lead to next, stop, or another step")
            elif targets[0] == targets[1]:
                problems.append(f"{where}: yes and no lead to the same place")
    return problems


def normalised(playbook):
    """Return a valid set in the one shape written to disk."""
    steps = []
    for step in playbook["steps"]:
        clean = {"id": step["id"].strip()}
        for key in ("skill", "note", "check"):
            if step.get(key):
                clean[key] = " ".join(step[key].split())
        if "check" in clean:
            clean["yes"], clean["no"] = step["yes"], step["no"]
        steps.append(clean)
    return {
        "name": playbook["name"],
        "description": " ".join(playbook["description"].split()),
        "enabled": playbook["enabled"],
        "steps": steps,
    }


def sentence(text):
    return text if text[-1] in ".?!" else text + "."


def branch(target, index, ids):
    last = index == len(ids) - 1
    if target == "stop":
        return "stop and report to the user"
    if target == "next":
        return "you are done" if last else f"go on to step {index + 2}"
    goal = ids.index(target)
    if goal == index:
        return "repeat this step"
    return f"{'go back' if goal < index else 'skip'} to step {goal + 1}"


def render(playbook):
    """Return the SKILL.md of a valid, normalised set."""
    steps = playbook["steps"]
    ids = [step["id"] for step in steps]
    lines = []
    for index, step in enumerate(steps):
        parts = [f"Run `{step['skill']}`."] if "skill" in step else []
        if "note" in step:
            parts.append(sentence(step["note"]))
        if "check" in step:
            question = step["check"] if step["check"][-1] == "?" else step["check"].rstrip(".!") + "?"
            parts.append(f"{question} If yes, {branch(step['yes'], index, ids)}. If no, {branch(step['no'], index, ids)}.")
        lines.append(f"{index + 1}. {' '.join(parts)}")
    intro = INTRO + ("\n\n" + BRANCHING if any("check" in step for step in steps) else "")
    description = json.dumps(playbook["description"], ensure_ascii=False)
    return f"---\nname: {playbook['name']}\ndescription: {description}\n---\n\n{intro}\n\n" + "\n".join(lines) + "\n"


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


def build(catalog):
    """Rewrite plugin/skills from sets/; return the problems that stopped it and the plugin version."""
    playbooks = load_sets()
    problems = all_problems(playbooks, skills_by_name(catalog))
    if problems:
        return problems, manifest_version()
    files, before = generate(playbooks), generated_now()
    if files == before:
        return [], manifest_version()
    if SKILLS.exists():
        shutil.rmtree(SKILLS)
    SKILLS.mkdir(parents=True)
    for relative_path, text in files.items():
        path = SKILLS / relative_path
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
    return [], bump_version() if before else manifest_version()


def check(catalog):
    playbooks = load_sets()
    problems = all_problems(playbooks, skills_by_name(catalog))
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
    catalog = load_catalog(args.remote)
    if args.command == "build":
        problems, version = build(catalog)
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
