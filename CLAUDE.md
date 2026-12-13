# u1-screen-tweaks: instructions for AI assistants

This repo publishes small Bespok3d plugins that change what the Snapmaker U1 touchscreen shows. Each
top-level directory holding a `manifest.json` is one plugin, built into its own signed `.b3` package
that the Bespok3d desktop app installs through the on-printer daemon. The repo is worked on with AI
assistance; this file is the contract every assistant follows. Non-Claude tools arrive here from
`AGENTS.md`.

Safety stance: the screen belongs to Snapmaker's own interface. A plugin here draws only while its
condition holds, plus at most one short, self-clearing check at start-up so a user can see it works.
It puts back every pixel it covered when it stops for any reason, and draws nothing at all on a
screen whose shape it was not measured on.

## The model: a plugin declares WHAT, never HOW

- `manifest.json` declares files placed at a destination `class`, services to supervise and core
  services to restart. Never a path, a raw shell command, a `postinstall` or a setup script.
- A plugin owns its own directory on the printer. Uninstall removes its files and leaves the printer
  as it was.
- The printer is never left broken. Do not defeat the daemon's auto-deactivate safety net.
- `manifest.json` is the release contract: bumping `version` cuts a release. `publisher` stays the
  literal `PLACEHOLDER` and `files` stays `[]`; the builder fills both.

## The non-negotiables

1. **RULE ZERO: no em-dash or en-dash, anywhere**, commit messages included. The gate fails on one.
2. **Every identifier carries domain meaning.** No `a`, `tmp`, `data` or single letters.
3. **Nesting beyond one level is suspicious.** Guard clauses, early returns, extracted functions.
4. **One responsibility per file and function.** About 150 lines is the ceiling for a file.
5. **Rule of three.** The third copy of anything gets extracted.
6. **Never commit a real secret or LAN value.** Fixtures are obviously fake (`192.0.2.x`).
7. **Write less first.** Standard library before a dependency; a class only for changing state.
8. **Python 3.11, typed signatures**, one terminating newline per file.

## How to work a change

1. Read the plugin's `manifest.json`, `files/` and `doc/README.md`. If the intent is unclear, ask one
   specific question and stop.
2. Scope it to a user story: "As a [role], I want [capability] so that [value]."
3. Write the change, then run `bash scripts/check.sh` until it is green. Say which checks actually
   ran: shellcheck reports a skip, not a failure, when it is not installed.
4. A fix ships with a test that fails without it. Prove that by running the test against the old code.
5. Tests stay a small, living description of the system: drive behavior through the narrowest public
   surface and describe outcomes as data tables. After new tests pass, review the existing ones and
   merge, shorten or retire any that the new ones cover.
6. Update the plugin's `doc/README.md` and `doc/CHANGELOG.md` in the same change. Every version bump
   gets a changelog entry; a commit that bumps a version starts its title with that version.

## Hard constraints

- **Never run git**, apart from a read-only `git status` the maintainer allowed. The maintainer
  commits, pushes and tags. Commits carry no sign-off or other trailer. Hand over exact commands,
  one per code block.
- **Never delete a file.** Move it to `_trash/` and say so.
- **No attribution lines or assistant session links** in commits, pull requests, files or docs.
- **Never change a live printer** without explicit authorization for that action. Performance numbers
  come from the printer, never from a laptop.
- The gate must be green before a change is called done.

When you are unsure, ask one specific question and stop.
