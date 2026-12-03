# Assemble a set on the admin page

The admin page lets a set author assemble a set in the browser: stages, routes and steps on a board, with a preview of the exact text the agent will read. Saving writes the set and rebuilds the playbooks.

## Sub-features

- `admin-state` lists every set with its problems, the sources' skills and the plugin's version.
- `admin-preview` returns the playbook text of a draft, or its problems and no text.
- `admin-save` writes `sets/<name>.json` and rebuilds; a set with problems is refused with status 422.
- `admin-delete` removes a set and rebuilds.
- `admin-token` refuses a request without the page's token with status 403.

## How to get to it (user POV)

- Run `python3 scripts/admin.py`; the browser opens `http://127.0.0.1:8765/`.
- Select a set in the list, edit it on the board, read the preview below, press save.

## Driving it with control.py

Preconditions:

- A fresh run, `control admin-start "$RUN"` printed the ready line, and `control doctor "$RUN"` exits 0.
- `set.json` below is a file you write: `{"name": "probe", "description": "Use when asked.", "enabled": true, "stages": [{"title": "Build", "routes": [{"steps": [{"id": "hello", "note": "Say hello"}]}]}]}`.

- **State.** Run `control admin "$RUN" GET /api/state`. Status 200; `sets` lists every file of `$RUN/copy/sets/`, each with `"problems": []`.
- **Preview.** Run `control admin "$RUN" POST /api/preview --body set.json`. Status 200, `"problems": []`, and `markdown` ends with ``1. `hello`: Say hello.``
- **Preview of a refused draft.** Change the id in `set.json` to `Hello`. Run the same command. Status 200, `markdown` is null, and `problems` holds `stage 1, route 1, step 1: id: use lowercase letters, digits and dashes, starting with a letter, 40 at most`.
- **Save.** Restore the id. Run `control admin "$RUN" PUT /api/sets/probe --body set.json`. Status 200, `$RUN/copy/sets/probe.json` exists, and `$RUN/copy/plugin/skills/probe/SKILL.md` holds the step.
- **Save refused.** Change the id to `Hello` and run the same command. Status 422 and the response names the step.
- **Delete.** Run `control admin "$RUN" DELETE /api/sets/probe`. Status 200 and both the set and its playbook are gone.
- **The page itself.** Open the ready address in a browser tool, select a set in the list on the left, and read the preview, the element `pre#preview`. Its text is the playbook, so each step line carries its step id.

## Gotchas

- The page gives a new step a random step id such as `s4f2k` and offers no way to edit it.
- A save builds, so it raises the plugin's version in the copy.
- One set with a problem stops the rebuild for every set, although the saved file is already written.
- Only requests whose `Host` is `127.0.0.1:<port>` or `localhost:<port>` are answered.
