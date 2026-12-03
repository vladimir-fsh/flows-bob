from pathlib import Path
import sys
import unicodedata
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import flows

SKILLS = {
    "matt:tdd": flows.Skill("matt:tdd", "Test first.", False),
    "matt:pr": flows.Skill("matt:pr", "Write the PR body.", False),
    "matt:teach": flows.Skill("matt:teach", "Teach.", True),
}


def playbook(steps, **changes):
    """A set with one stage whose only route is these steps."""
    return staged([{"title": "Build", "routes": [{"steps": steps}]}], **changes)


def staged(stages, **changes):
    return {"name": "my-flow", "description": "Use when asked.", "enabled": True, "stages": stages, **changes}


def body(markdown):
    return markdown.split("## Stage 1: Build\n\n")[-1]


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
        self.assertEqual(flows.problems_in(playbook([]), SKILLS), ["stage 1, route 1: add at least one step"])
        self.assertEqual(flows.problems_in(staged([]), SKILLS), ["stages: add at least one stage"])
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
            "stage 1, route 1, step 1: needs an id no other step has",
            "stage 1, route 1, step 1: `matt:gone` is not a skill of any source",
            "stage 1, route 1, step 2: only the user can start `matt:teach`; unlock it in its port first",
            "stage 1, route 1, step 3: name a skill or write an instruction",
            "stage 1, route 1, step 4: yes and no lead to the same place",
            "stage 1, route 1, step 5: yes and no each lead to next, stop, or another step",
            "stage 1, route 1, step 6: needs an id no other step has",
        ])


class StepIds(unittest.TestCase):
    SHAPE = "stage 1, route 1, step 1: id: use lowercase letters, digits and dashes, starting with a letter, 40 at most"
    MISSING = "stage 1, route 1, step 1: needs an id no other step has"

    def problems(self, step_id):
        return flows.problems_in(playbook([{"id": step_id, "note": "Go"}]), SKILLS)

    def test_a_step_id_with_a_capital_letter_is_refused_with_the_rule(self):
        self.assertEqual(self.problems("Review"), [self.SHAPE])

    def test_a_step_id_that_breaks_any_part_of_the_rule_is_refused(self):
        for step_id in ("spec attack", " spec", "spec ", "spec`attack", "1st", "a" * 41, "a\u2028b"):
            with self.subTest(step_id=step_id):
                self.assertEqual(self.problems(step_id), [self.SHAPE])

    def test_a_well_shaped_step_id_passes(self):
        for step_id in ("a", "spec-attack", "s4f2k", "a" * 40):
            with self.subTest(step_id=step_id):
                self.assertEqual(self.problems(step_id), [])

    def test_a_missing_or_blank_step_id_is_reported_as_before_with_no_line_about_its_shape(self):
        for step_id in (None, 5, "", "  ", "a\nb", "a\n", "a\rb"):
            with self.subTest(step_id=step_id):
                self.assertEqual(self.problems(step_id), [self.MISSING])
        self.assertEqual(flows.problems_in(playbook([{"note": "Go"}]), SKILLS), [self.MISSING])

    def test_a_repeated_badly_shaped_step_id_gets_both_lines_with_its_shape_first(self):
        steps = [{"id": "Review", "skill": "matt:gone"}, {"id": "Review", "note": "Again"}]
        self.assertEqual(flows.problems_in(playbook(steps), SKILLS), [
            self.SHAPE,
            self.MISSING,
            "stage 1, route 1, step 1: `matt:gone` is not a skill of any source",
            "stage 1, route 1, step 2: id: use lowercase letters, digits and dashes, starting with a letter, 40 at most",
            "stage 1, route 1, step 2: needs an id no other step has",
        ])


class ReservedSkills(unittest.TestCase):
    FOLLOWING = {**SKILLS, "matt:teach": flows.Skill("matt:teach", "Teach.", True, True)}

    def test_a_reserved_skill_can_be_named_when_its_port_follows_the_sets(self):
        steps = [{"id": "a", "skill": "matt:teach"}]
        self.assertEqual(flows.problems_in(playbook(steps), self.FOLLOWING), [])
        self.assertEqual(flows.problems_in(playbook(steps), SKILLS), [
            "stage 1, route 1, step 1: only the user can start `matt:teach`; unlock it in its port first",
        ])

    def test_a_skill_still_reserved_after_the_port_ran_is_reported(self):
        playbooks = {"my-flow": playbook([{"id": "a", "skill": "matt:teach"}, {"id": "b", "skill": "matt:tdd"}])}
        self.assertEqual(flows.reserved_skills(playbooks, self.FOLLOWING), [
            "my-flow: `matt:teach` is reserved for the user; run scripts/flows.py build so its port opens it",
        ])


class Render(unittest.TestCase):
    def test_steps_read_as_numbered_instructions_that_name_their_step_id(self):
        steps = [{"id": "a", "skill": "matt:tdd", "note": "One ticket at a time"}, {"id": "b", "note": "Tidy up."}]
        markdown = flows.render(flows.normalised(playbook(steps)))
        self.assertTrue(markdown.startswith('---\nname: my-flow\ndescription: "Use when asked."\n---\n\n'))
        self.assertEqual(body(markdown), "1. `a`: Run `matt:tdd`. One ticket at a time.\n2. `b`: Tidy up.\n")
        self.assertNotIn("At a question", markdown)

    def test_the_opening_text_says_what_the_word_after_a_step_number_is(self):
        markdown = flows.render(flows.normalised(playbook([{"id": "a", "note": "Go"}])))
        self.assertIn(
            "\n\nThe word in backticks after a step's number is the step's id: "
            "its name, which stays the same when the steps are reordered. "
            "A step that names a skill means: invoke that skill",
            markdown,
        )

    def test_branches_name_the_step_number_they_lead_to(self):
        steps = [
            {"id": "a", "skill": "matt:tdd", "check": "Green", "yes": "c", "no": "a"},
            {"id": "b", "note": "Tidy up", "check": "Clean?", "yes": "next", "no": "stop"},
            {"id": "c", "skill": "matt:pr", "check": "Approved?", "yes": "next", "no": "a"},
        ]
        markdown = flows.render(flows.normalised(playbook(steps)))
        self.assertEqual(body(markdown), (
            "1. `a`: Run `matt:tdd`. Green? If yes, skip to step 3. If no, repeat this step.\n"
            "2. `b`: Tidy up. Clean? If yes, go on to step 3. If no, stop and report to the user.\n"
            "3. `c`: Run `matt:pr`. Approved? If yes, this route is done. If no, go back to step 1.\n"
        ))
        self.assertIn("At a question", markdown)

    def test_a_description_with_quotes_stays_one_yaml_scalar(self):
        markdown = flows.render(flows.normalised(playbook([{"id": "a", "note": "Go"}], description='Use for "my flow": always.')))
        self.assertIn('description: "Use for \\"my flow\\": always."\n', markdown)


class Stages(unittest.TestCase):
    ROUTES = [
        {"title": "Build one piece", "steps": [{"id": "a", "skill": "matt:tdd", "check": "Green?", "yes": "next", "no": "a"}]},
        {"title": "Ship it", "steps": [{"id": "b", "skill": "matt:pr"}]},
    ]

    def test_stages_and_titled_routes_become_headings(self):
        stages = [{"title": "Build", "routes": self.ROUTES}, {"title": "Deploy", "routes": [{"steps": [{"id": "c", "note": "Tell the user"}]}]}]
        markdown = flows.render(flows.normalised(staged(stages)))
        self.assertEqual(body(markdown), (
            "### Build one piece\n\n1. `a`: Run `matt:tdd`. Green? If yes, this route is done. If no, repeat this step.\n\n"
            "### Ship it\n\n1. `b`: Run `matt:pr`.\n\n"
            "## Stage 2: Deploy\n\n1. `c`: Tell the user.\n"
        ))

    def test_routes_need_titles_once_a_stage_has_several(self):
        untitled = [{"steps": route["steps"]} for route in self.ROUTES]
        self.assertEqual(flows.problems_in(staged([{"title": "", "routes": untitled}]), SKILLS), [
            "stage 1: give it a title",
            "stage 1, route 1: give it a title that says when it fits; the stage has several routes",
            "stage 1, route 2: give it a title that says when it fits; the stage has several routes",
        ])
        self.assertEqual(flows.problems_in(staged([{"title": "Build", "routes": []}]), SKILLS), ["stage 1: add at least one route"])

    def test_ids_are_unique_across_routes(self):
        routes = [
            {"title": "One", "steps": [{"id": "a", "note": "Go"}]},
            {"title": "Two", "steps": [{"id": "b", "note": "Go"}, {"id": "a", "note": "Again"}]},
        ]
        self.assertEqual(flows.problems_in(staged([{"title": "Build", "routes": routes}]), SKILLS), [
            "stage 1, route 1, step 1: needs an id no other step has",
            "stage 1, route 2, step 2: needs an id no other step has",
        ])


class Jumps(unittest.TestCase):
    STAGES = [
        {"title": "Find", "routes": [
            {"title": "An idea", "steps": [{"id": "idea", "note": "Ask"}]},
            {"title": "Bugs", "steps": [{"id": "collect", "note": "Collect", "check": "Found one?", "yes": "next", "no": "stop"}]},
        ]},
        {"title": "Build", "routes": [{"steps": [
            {"id": "build", "skill": "matt:tdd", "check": "All built?", "yes": "next", "no": "ship"},
            {"id": "ship", "skill": "matt:pr", "then": "collect"},
        ]}]},
    ]

    def test_a_step_can_lead_into_another_route_with_or_without_a_question(self):
        markdown = flows.render(flows.normalised(staged(self.STAGES)))
        self.assertEqual(flows.problems_in(staged(self.STAGES), SKILLS), [])
        self.assertTrue(markdown.endswith(
            "## Stage 2: Build\n\n"
            "1. `build`: Run `matt:tdd`. All built? If yes, go on to step 2. If no, skip to step 2.\n"
            '2. `ship`: Run `matt:pr`. Then go back to step 1 of "Bugs" in stage 1.\n'
        ))
        self.assertIn("After a jump into another route", markdown)

    def test_a_jump_forward_into_an_untitled_route_names_its_stage(self):
        stages = [{"title": "Find", "routes": [{"steps": [{"id": "a", "note": "Look", "then": "c"}]}]},
                  {"title": "Build", "routes": [{"steps": [{"id": "b", "note": "One"}, {"id": "c", "note": "Two"}]}]}]
        self.assertIn("1. `a`: Look. Then go on to step 2 in stage 2.\n", flows.render(flows.normalised(staged(stages))))

    def test_then_is_dropped_when_it_only_says_next_and_refused_when_it_leads_nowhere(self):
        steps = [{"id": "a", "note": "Go", "then": "next"}, {"id": "b", "note": "Go", "then": "gone"}, {"id": "c", "note": "Go", "then": "c"}]
        self.assertEqual(flows.problems_in(playbook(steps), SKILLS), [
            "stage 1, route 1, step 2: then leads to next, stop, or another step",
            "stage 1, route 1, step 3: without a question it cannot lead back to itself",
        ])
        self.assertEqual(flows.normalised(playbook(steps[:1]))["stages"][0]["routes"][0]["steps"], [{"id": "a", "note": "Go"}])


class Normalised(unittest.TestCase):
    def test_empty_fields_and_branches_without_a_question_are_dropped(self):
        steps = [{"id": " a ", "skill": "matt:tdd", "note": "", "check": "", "yes": "next", "no": "stop", "extra": 1}]
        clean = flows.normalised(playbook(steps, description="  Use   when asked. "))
        self.assertEqual(clean["stages"], [{"title": "Build", "routes": [{"steps": [{"id": "a", "skill": "matt:tdd"}]}]}])
        self.assertEqual(clean["description"], "Use when asked.")


class Generate(unittest.TestCase):
    def test_only_enabled_sets_become_skills(self):
        step = [{"id": "a", "note": "Go"}]
        playbooks = {"on": playbook(step, name="on"), "off": playbook(step, name="off", enabled=False)}
        self.assertEqual(list(flows.generate(playbooks)), ["on/SKILL.md"])


class PluginsNamed(unittest.TestCase):
    def test_names_only_the_plugins_whose_skills_the_sets_use(self):
        playbooks = {
            "one": playbook([{"id": "a", "skill": "matt:tdd"}, {"id": "b", "note": "Go"}]),
            "two": playbook([{"id": "c", "skill": "pstack:arena"}]),
            "broken": {"stages": "none"},
        }
        self.assertEqual(flows.plugins_named(playbooks), {"matt", "pstack"})
        self.assertEqual(flows.plugins_named({"one": playbooks["one"]}), {"matt"})


class Unquoted(unittest.TestCase):
    def test_yaml_scalars_lose_their_quotes_and_escapes(self):
        self.assertEqual(flows.unquoted('"Use for \\"how\\"."'), 'Use for "how".')
        self.assertEqual(flows.unquoted("'It''s fine.'"), "It's fine.")
        self.assertEqual(flows.unquoted("Plain text."), "Plain text.")


class Sources(unittest.TestCase):
    def test_no_python_source_holds_an_invisible_character(self):
        invisible = {
            f"{path.relative_to(flows.ROOT)}: U+{ord(char):04X}"
            for path in [*flows.ROOT.glob("scripts/*.py"), *flows.ROOT.glob("tests/*.py")]
            for char in path.read_text(encoding="utf-8")
            if char != "\n" and unicodedata.category(char) in ("Cc", "Cf", "Zl", "Zp")
        }
        self.assertEqual(invisible, set())


if __name__ == "__main__":
    unittest.main()
