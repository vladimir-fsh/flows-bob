from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import flows

SKILLS = {
    "matt:tdd": flows.Skill("matt:tdd", "Test first.", False),
    "matt:pr": flows.Skill("matt:pr", "Write the PR body.", False),
    "matt:teach": flows.Skill("matt:teach", "Teach.", True),
}


def playbook(steps, **changes):
    return {"name": "my-flow", "description": "Use when asked.", "enabled": True, "steps": steps, **changes}


def body(markdown):
    return markdown.split("\n\n")[-1]


class ProblemsIn(unittest.TestCase):
    def test_a_set_of_known_skills_and_reachable_branches_has_none(self):
        steps = [
            {"id": "a", "skill": "matt:tdd", "check": "Green?", "yes": "next", "no": "a"},
            {"id": "b", "note": "Tidy up"},
            {"id": "c", "skill": "matt:pr", "check": "Merged?", "yes": "stop", "no": "b"},
        ]
        self.assertEqual(flows.problems_in(playbook(steps), SKILLS), [])

    def test_each_broken_field_is_named(self):
        broken = playbook([{"id": "a", "skill": "matt:tdd"}], name="My Flow", description=" ", enabled="yes")
        self.assertEqual(flows.problems_in(broken, SKILLS), [
            "name: use lowercase letters, digits and dashes, starting with a letter, 40 at most",
            "description: say on one line when to run this set",
            "enabled: true or false",
        ])
        self.assertEqual(flows.problems_in(playbook([]), SKILLS), ["steps: add at least one step"])
        self.assertEqual(flows.problems_in([], SKILLS), ["a set is a JSON object"])

    def test_each_broken_step_is_named_by_its_number(self):
        steps = [
            {"id": "a", "skill": "matt:gone"},
            {"id": "b", "skill": "matt:teach"},
            {"id": "c"},
            {"id": "d", "note": "Check", "check": "Done?", "yes": "next", "no": "next"},
            {"id": "e", "note": "Check", "check": "Done?", "yes": "nowhere", "no": "stop"},
            {"id": "a", "note": "Twice"},
        ]
        self.assertEqual(flows.problems_in(playbook(steps), SKILLS), [
            "step 1: needs an id no other step has",
            "step 1: `matt:gone` is not a skill of any source",
            "step 2: only the user can start `matt:teach`; unlock it in its port first",
            "step 3: name a skill or write an instruction",
            "step 4: yes and no lead to the same place",
            "step 5: yes and no each lead to next, stop, or another step",
            "step 6: needs an id no other step has",
        ])


class Render(unittest.TestCase):
    def test_steps_read_as_numbered_instructions(self):
        steps = [{"id": "a", "skill": "matt:tdd", "note": "One ticket at a time"}, {"id": "b", "note": "Tidy up."}]
        markdown = flows.render(flows.normalised(playbook(steps)))
        self.assertTrue(markdown.startswith('---\nname: my-flow\ndescription: "Use when asked."\n---\n\n'))
        self.assertEqual(body(markdown), "1. Run `matt:tdd`. One ticket at a time.\n2. Tidy up.\n")
        self.assertNotIn("At a question", markdown)

    def test_branches_name_the_step_number_they_lead_to(self):
        steps = [
            {"id": "a", "skill": "matt:tdd", "check": "Green", "yes": "c", "no": "a"},
            {"id": "b", "note": "Tidy up", "check": "Clean?", "yes": "next", "no": "stop"},
            {"id": "c", "skill": "matt:pr", "check": "Approved?", "yes": "next", "no": "a"},
        ]
        markdown = flows.render(flows.normalised(playbook(steps)))
        self.assertEqual(body(markdown), (
            "1. Run `matt:tdd`. Green? If yes, skip to step 3. If no, repeat this step.\n"
            "2. Tidy up. Clean? If yes, go on to step 3. If no, stop and report to the user.\n"
            "3. Run `matt:pr`. Approved? If yes, you are done. If no, go back to step 1.\n"
        ))
        self.assertIn("At a question", markdown)

    def test_a_description_with_quotes_stays_one_yaml_scalar(self):
        markdown = flows.render(flows.normalised(playbook([{"id": "a", "note": "Go"}], description='Use for "my flow": always.')))
        self.assertIn('description: "Use for \\"my flow\\": always."\n', markdown)


class Normalised(unittest.TestCase):
    def test_empty_fields_and_branches_without_a_question_are_dropped(self):
        steps = [{"id": " a ", "skill": "matt:tdd", "note": "", "check": "", "yes": "next", "no": "stop", "extra": 1}]
        self.assertEqual(flows.normalised(playbook(steps, description="  Use   when asked. "))["steps"], [{"id": "a", "skill": "matt:tdd"}])
        self.assertEqual(flows.normalised(playbook(steps, description="  Use   when asked. "))["description"], "Use when asked.")


class Generate(unittest.TestCase):
    def test_only_enabled_sets_become_skills(self):
        step = [{"id": "a", "note": "Go"}]
        playbooks = {"on": playbook(step, name="on"), "off": playbook(step, name="off", enabled=False)}
        self.assertEqual(list(flows.generate(playbooks)), ["on/SKILL.md"])


class Unquoted(unittest.TestCase):
    def test_yaml_scalars_lose_their_quotes_and_escapes(self):
        self.assertEqual(flows.unquoted('"Use for \\"how\\"."'), 'Use for "how".')
        self.assertEqual(flows.unquoted("'It''s fine.'"), "It's fine.")
        self.assertEqual(flows.unquoted("Plain text."), "Plain text.")


if __name__ == "__main__":
    unittest.main()
