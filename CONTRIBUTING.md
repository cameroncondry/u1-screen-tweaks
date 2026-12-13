# Contributing

Read [CLAUDE.md](CLAUDE.md) first: it holds the plugin model and the rules a change is reviewed
against. If you work with an AI assistant, point it at that file.

## Tools

Python 3.11 (the printer's runtime; the gate refuses any other version), Node 20 or newer (the shared
detectors and the builder), shellcheck, jq and Git.

## Set up

```sh
git clone --recurse-submodules git@github.com:cameroncondry/u1-screen-tweaks.git
```

On an existing clone without the shared gate helpers:

```sh
git submodule sync --recursive && git submodule update --init --recursive
```

## Make a change

Branch off `main`, make the change, then run the gate until it is green:

```sh
bash scripts/check.sh
```

The first run builds a Python 3.11 tool venv inside `lib_bespok3d/tooling/`. Nothing is installed
into your system Python.

## Try it on a printer

Install the builder once, then build the plugin you changed:

```sh
npm install --prefix ~/.b3-builder @bespok3d/builder@0.1.1
```

```sh
~/.b3-builder/node_modules/.bin/b3-builder build --source ./u1-screen-tweaks-tool-color --out dist --atom-repo cameroncondry/u1-screen-tweaks --release-kind prerelease
```

Leave off `--release-kind prerelease` when the version has no `-pre.N`.

Drag `dist/<name>-<version>.b3` onto the Bespok3d app window and install it. Installs are refused
while a print is running. Bump the version for every build you put on a
printer: `-pre.1`, `-pre.2` and so on while testing.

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
tree. A pre-release tag publishes a downloadable asset, even for an
unsigned build. Wait for tester feedback before tagging.

## Release

A `plugin-<name>-v<version>` tag that matches the plugin's `manifest.json` runs the gate, builds the
plugin and publishes a GitHub release with the `.b3` attached.

- **Test build:** set the version to `<version>-pre.1` (then `-pre.2`, and so on). It becomes a
  GitHub pre-release and may be unsigned. Keep its changes under the changelog heading of the version
  it leads to.
- **Full release:** drop the `-pre.N`. It needs the `REGISTRY_SIGNING_KEY` Actions secret.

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
   CI may sign the archive, so the whole file's hash can differ.

Keep local builds in `dist/`. Don't commit them.

Publishing on GitHub does not add the plugin to the Bespok3d store.
For that step, follow the
[Bespok3d publishing guide](https://github.com/Bespok3d/b3-builder/blob/main/doc/publishing-a-plugin.md).
