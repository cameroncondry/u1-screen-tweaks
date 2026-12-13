# U1 Screen Tweaks

Small [Bespok3d](https://bespok3d.app/) plugins for the Snapmaker U1 touchscreen. Each one installs on
stock firmware from the Bespok3d app and uninstalls cleanly.

| Plugin | What it does |
| --- | --- |
| [tool-color-border](tool-color-border/doc/README.md) | Outlines the screen in the active tool's filament color while that tool is printing |

## Install

1. Open [Releases](https://github.com/cameroncondry/u1-screen-tweaks/releases) and download the
   `.b3` file under **Assets** of the newest release for the plugin.
2. Drag the file onto the Bespok3d app window, pick your printer and install it. Installs are
   refused while a print is running.

A **Pre-release** is an unsigned test build, so the app shows an unknown publisher. Please
report what you see in [Issues](https://github.com/cameroncondry/u1-screen-tweaks/issues).

## Layout

```text
u1-screen-tweaks/
  tool-color-border/     one plugin; the directory name is the manifest's name
    manifest.json        what the printer should end up with
    files/               what lands on the printer
    doc/                 the store page, changelog and attributions
    tests/               runs on a computer, never on the printer
  scripts/check.sh       the gate
  lib_bespok3d/          shared gate tooling (git submodule)
  FUTURE.md              ideas that are not built yet
```

Each plugin declares WHAT it needs (a service to run, files to place) and the printer's Bespok3d
adapter decides where those go, so an uninstall removes everything it added.

## Build and test

See [CONTRIBUTING.md](CONTRIBUTING.md) for the gate, the build and how to try a plugin on a printer.
It also covers how a release is made.

## Licence

AGPL-3.0-or-later. See [LICENSE](LICENSE).
