---
name: verify
description: "Drive flows-bob the way its user does and capture proof: the build and check commands, the playbooks they generate, and the admin page. Use to verify a change to scripts/flows.py, scripts/admin.py, admin/index.html or a set before calling it done."
---

# Verify flows-bob

flows-bob turns the sets in `sets/` into playbooks under `plugin/skills/`. A user touches it in three ways: the commands `python3 scripts/flows.py build` and `check`, the playbook text an agent then reads, and the admin page served by `python3 scripts/admin.py`.

Every drive runs on a disposable copy, never on the checkout. `build` rewrites `plugin/skills/` and bumps the version, and the admin page's save writes `sets/`. In a checkout that has `../matt-skills-bob` or `../pstack-bob` beside it, `build` also reruns that repository's port and edits its working tree. The copy has no sibling checkouts, so it reads both source plugins from GitHub and needs the network.

`control.py` below is `.claude/skills/verify/scripts/control.py`. Read [features/README.md](features/README.md) before driving, then use the file of the feature you changed.

## Launch

```bash
RUN=$(python3 .claude/skills/verify/scripts/control.py start)
```

`start` copies the working tree as it is to `$RUN/copy`: every tracked file with its uncommitted edits, and every new file that git does not ignore. It also makes `$RUN/evidence`. It prints the run directory. There is no build step and nothing to install: the scripts use the Python standard library only.

The commands are short-lived, so there is no server to wait for. The admin page is a server:

```bash
python3 .claude/skills/verify/scripts/control.py admin-start "$RUN"
```

It serves the copy's page on a free port and returns after the page answers, which takes up to half a minute because the page reads both source plugins from GitHub first. Ready is the line `admin page ready at http://127.0.0.1:<port>/`. If the command was interrupted before that line, run it again: it ends the server the first attempt left and starts a new one.

## Doctor

```bash
python3 .claude/skills/verify/scripts/control.py doctor "$RUN"
```

Read-only. It prints one `ok` or `FAIL` line for each of: the Python version, the copy, the absence of sibling checkouts, one version in both manifests, and the admin page if this run started one. It ends with the commit the copy was made from. Exit code 0 means the run is worth driving.

## Drive

- **A command.** `python3 .claude/skills/verify/scripts/control.py cli "$RUN" check` runs `python3 scripts/flows.py check` in the copy. Put `--` before a flag, as in `cli "$RUN" -- --remote check`. It prints the command, the exit code, stdout and stderr.
- **The unit tests.** `python3 .claude/skills/verify/scripts/control.py tests "$RUN"`.
- **A set.** Edit `$RUN/copy/sets/<name>.json` directly; it is the same file a set author edits.
- **A playbook.** Read `$RUN/copy/plugin/skills/<name>/SKILL.md` after a build.
- **The admin page.** `python3 .claude/skills/verify/scripts/control.py admin "$RUN" GET /api/state` sends one request with the page's token. The page itself calls `GET /api/state`, `POST /api/preview`, `POST /api/reload`, `PUT /api/sets/<name>` and `DELETE /api/sets/<name>`. Pass the JSON to send as a file: `admin "$RUN" POST /api/preview --body set.json`. A status of 400 or more gives exit code 1.
- **The page in a browser.** These requests are the boundary the page's own script uses. To prove what a person sees and clicks, open the ready address in a browser tool; the page carries its token.

## Evidence

Every `cli`, `tests` and `admin` call writes a numbered file to `$RUN/evidence/` with the command or request, the exit code or status, and the full output. The admin page's log is `$RUN/evidence/admin.log`. Copy a generated playbook there when its text is the proof.

Proof standards:

- Drive the real path: the command line and the page's requests, not `flows.render` or `Admin()` called from a script.
- Capture the action and the state it left: after a build, the playbook text and both manifest versions; after a save, the set file and the rebuilt playbook.
- A refused set is proven by the exit code and the problem line together.
- Sources are read from GitHub in the copy. Say so when a proof depends on what a source ships.

## Cleanup

```bash
python3 .claude/skills/verify/scripts/control.py stop "$RUN"
```

It stops the admin page this run started, by the process id it recorded, and removes `$RUN/copy`. It keeps `$RUN/evidence`. Run it after a failed drive too.

## Helpers

One helper, `scripts/control.py`, executable, with the subcommands shown above: `start`, `doctor`, `cli`, `tests`, `admin-start`, `admin`, `stop`. `control.py --help` lists them.

Keep the feature map current with `/maintain-verification-skill`.
