# Contributing

Read [CLAUDE.md](CLAUDE.md) first: it holds the plugin model and the rules a change is reviewed
against. If you work with an AI assistant, point it at that file.

## Tools

Use Python 3.11, Node 22 or newer, npm, ShellCheck, jq and Git. From a
fresh checkout, install the pinned Bespok3d tooling and builder.

```sh
npm ci --ignore-scripts
```

## Layout

Each top-level plugin directory matches its manifest name. Only its
`files/` and `doc/` payloads go into the package with the built manifest.
The tests stay in the plugin's `tests/` directory. The shared gate and
builder are development dependencies. No submodule checkout is needed.

## Make a change

Branch off `main`, make the change, then run the gate until it is green:

```sh
bash scripts/check.sh
```

The first gate run provisions a Python 3.11 environment in the installed
tooling directory. Run `npm ci --ignore-scripts` again after a lockfile
change. The PR check runs the same gate, including an unsigned package
build and checks of the declared install paths and generated catalog metadata.

## How display updates work

The service reads Moonraker on a worker thread. Playback selects the
physical tool and decides whether its color moves. Cadence schedules frame
updates independently from status reads. For steady colors, the service checks a few
screen spans at 60 Hz and reuses its cached pixels after a native redraw.
It still checks all covered pixels on each new printer reading.
For three seconds after docking, it checks for pickup every 100 ms plus
request time. After that, idle polling returns to once per second.

BorderPainter saves changed pixels before writing. The recovery record in
/run allows a restart to restore them. Native drawing can still race a write
or match the plugin's RGB exactly. Verify screen changes and messages on the
physical panel, especially with black filament. Measure CPU and timing with
capture off as a control. A simulation only tests the scheduling logic.

## Try it on a printer

Build a local test package.

```sh
node_modules/.bin/b3-builder build --source ./u1-screen-tweaks-tool-color --out dist --atom-repo cameroncondry/u1-screen-tweaks --release-kind prerelease
```

Leave off `--release-kind prerelease` when the version has no `-pre.N`.

Drag `dist/<name>-<version>.b3` onto the Bespok3d app window and install it. Use an idle printer.
Staging can queue changes until the current job finishes. Bump the version
for every build you put on a printer, using `-pre.1`, `-pre.2` and so on.

Before sharing a build, check the settings and permission prompt. Make sure
the printer is idle and the new macro names don't conflict with existing ones.
For Tool Color, check `TEST_TOOL_COLORS`, `TEST_FILAMENT` and `_SCREEN_TEST`.

Follow the [preview steps](README.md#try-the-preview). Record the versions
you tested and distinguish printer results from simulated tests. Before a
stable release, test a full power cycle, upgrade, uninstall and reinstall.
Verify that Klipper starts, the service and macros appear or disappear as
expected, and saved settings still make sense.

Open a pull request into `main`. Commits carry no `Signed-off-by` or other trailer.

## Private testing

Send testers the reviewed local `.b3` directly. Keep it out of the source
tree. A successful tagged release publishes a signed download. Wait for
tester feedback before tagging.

## Release

A `plugin-<name>-v<version>` tag that matches the plugin's `manifest.json` runs the gate, builds the
plugin and publishes a GitHub release with the `.b3` attached.

- **Test build:** set the version to `<version>-pre.1` (then `-pre.2`, and so on). It becomes a
  signed GitHub pre-release. Keep its changes under the changelog heading of the version
  it leads to.
- **Full release:** drop the `-pre.N`. It needs the `REGISTRY_SIGNING_KEY` Actions secret.

Both kinds require signing in CI. A pull request runs the checks and
builds an unsigned test archive without publishing. The release workflow
also checks that the tagged revision belongs to main.

## Publish from main

1. Merge the reviewed pull request. Check the manifest on the merged
   `main` commit and run the gate on that revision.
2. Run `sh scripts/tag_version_guard.sh <tag>` with the proposed tag. The
   guard checks the name and version. Verify the commit separately.
3. Tag that exact commit and push only that tag. Wait for the release
   workflow to finish before publishing another plugin. Merging alone
   doesn't publish a package.
4. Open [Releases](https://github.com/cameroncondry/u1-screen-tweaks/releases).
   Check the release type, download the attached `.b3` and compare its
   manifest and payloads with the reviewed revision before sharing the link.
   CI signs the archive, so its hash differs from an unsigned build.

Keep local builds in `dist/`. Don't commit them.

## Submit an Experiment preview

Publishing on GitHub does not add the plugin to the Bespok3d store.
Download the registration-atom artifact from the release run. Verify the
public signing identity, root declaration, channel and release asset URL.
Submit the finalized plugin entry to Bespok3d/main-index through a separate
pull request targeting dev. Keep the channel set to `experiment`. Confirm
the listing in Staging with Experiment enabled after the PR is merged.
Keep promotion to Live separate.
See the [Bespok3d publishing guide](https://github.com/Bespok3d/b3-builder/blob/dev/doc/publishing-a-plugin.md)
for submission requirements.
