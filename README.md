# U1 Screen Tweaks

[Tool Color](u1-screen-tweaks-tool-color/doc/README.md) puts a border around
the Snapmaker U1 touchscreen in the color of the filament in the mounted tool.
It moves as the tool extrudes and clears when the tool docks or the print ends.

## Try the preview

You'll need a U1 with the stock touchscreen and [Bespok3d](https://bespok3d.app/)
set up on the printer (daemon 0.14.0 or newer). Tool Color draws directly on
the screen. Avoid running another screen overlay while you test it.

1. Use the Tool Color `.b3` I sent you. The preview is unsigned, so
   Bespok3d may show an unknown publisher.
2. With the printer idle, drag the file into Bespok3d, select your U1 and
   install it. This adds Klipper macros, starts a service and restarts Klipper.
3. Wake the screen and run `TEST_TOOL_COLORS` in Fluidd or Mainsail.
   To preview motion without heating or moving the printer, run
   `TEST_FILAMENT MODE=motion STYLE=thread`.
4. Print something and watch the touchscreen. A tool change is especially
   helpful. The old color should disappear when the tool docks. The new
   color should appear at pickup and start moving when filament feeds.

The default is Thread at 4 pixels and 1x speed. Bespok3d may keep earlier
settings. See [all commands and options](u1-screen-tweaks-tool-color/doc/README.md)
to try other styles or turn off motion.

## Feedback

I'd like to know how it looks on your U1 and whether I'm using Bespok3d's
plugin system correctly. If something goes wrong, please include your U1
firmware, Bespok3d and plugin versions, and what you were doing when
it happened. Send feedback directly to me and hide your IP address in photos.
For security issues, follow the
[private reporting instructions](SECURITY.md).

To remove Tool Color, uninstall it in Bespok3d with the printer idle. Check
that Klipper comes back up and the test buttons are gone.

## Layout

```text
u1-screen-tweaks/
  u1-screen-tweaks-tool-color/
                         one plugin; the directory name is the manifest's name
    manifest.json        what the printer should end up with
    files/               what lands on the printer
    doc/                 the store page, changelog and attributions
    tests/               runs on a computer, never on the printer
  scripts/check.sh       the gate
  lib_bespok3d/          shared gate tooling (git submodule)
  FUTURE.md              ideas that are not built yet
```

Each manifest declares the files and services a plugin needs. The Bespok3d
adapter handles installation and removal.

## Build and test

See [CONTRIBUTING.md](CONTRIBUTING.md) for the gate, the build and how to try a plugin on a printer.
It also covers how a release is made.

## Licence

AGPL-3.0-or-later. See [LICENSE](LICENSE).
