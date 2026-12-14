# U1 Screen Tweaks

I wanted to be able to look over at my Snapmaker U1 from across the room
and see which color was printing.

[Tool Color](u1-screen-tweaks-tool-color/doc/README.md) draws a strand of
filament around the edge of the touchscreen. It gets the color from the U1,
so if you already have your filament colors set up, you're good to go.

The part I really like is the tool change. The strand disappears when the
U1 puts a tool away. As soon as it picks up the next one, you see the new
color. When filament starts feeding, the strand starts moving.

That also makes it handy when you're on the coordinates screen cleaning a
nozzle and just want to know which color you have loaded.

## Install Tool Color

You'll need a U1 with the stock touchscreen and [Bespok3d](https://bespok3d.app/)
Staging. Check the daemon version on the printer, too. Tool Color needs
0.16.0-pre or a compatible newer version.

Tool Color runs as root because it draws directly on the screen. If you're
already using another plugin that draws there, the two can interfere with
each other.

1. In Bespok3d Staging, enable **Experiment** under release channels.
   Look for **U1 Screen Tweaks: Tool Color** in the store. If the listing
   isn't available yet and you have a trusted local `.b3` file, you can
   drag it into Bespok3d instead.
2. Select your U1. Before installing, make sure the printer is idle and
   you don't already have macros named `TEST_TOOL_COLORS`, `TEST_FILAMENT`
   or `_SCREEN_TEST`.
3. Review the permissions and install. Bespok3d starts the service, adds
   the macros and restarts Klipper.

## Try it without starting a print

Wake up the touchscreen and press **TEST_TOOL_COLORS** in Fluidd or
Mainsail. You'll see each loaded color for three seconds. The tools are
labeled T0 through T3, which match slots 1 through 4 on the U1.

I went back and forth on which animation I liked best. I ended up making
**Thread** the default, but you can try all four by running this in the
console while the printer is idle.

```gcode
TEST_FILAMENT MODE=motion
```

Just want to see Thread?

```gcode
TEST_FILAMENT MODE=motion STYLE=thread
```

These tests don't heat anything, move the printer or extrude filament.
When the test finishes, the screen goes back to showing the color of the
mounted tool, if there is one.

You can change the style, thickness and speed in Bespok3d. If you'd rather
just see the color, check **Turn off animations**. That applies to the
motion test, too.

[See all four styles, settings and test commands](u1-screen-tweaks-tool-color/doc/README.md)

## What I'd like to know

I've seen the strand flash briefly when switching between Control and
Toolheads. Sometimes the top stays visible while the sides and bottom
disappear. If you see it too, [let me know](https://github.com/cameroncondry/u1-screen-tweaks/issues)
which screen you were on, which style you picked and whether the top
of the strand stayed visible.

Please include your U1 firmware, Bespok3d and Tool Color versions. If you're
sharing a photo or video, make sure you hide the IP address in the bottom
left corner. [Report security issues privately](SECURITY.md).

If you've built a Bespok3d plugin, I'd also love to know what you'd do
differently. I plan to use this one as a starting point for my next plugin.

## Uninstall

With the printer idle, remove Tool Color in Bespok3d. Check the printers
listed in the confirmation dialog, especially if you installed from a file.
Removing a local plugin can affect every printer using it.

Bespok3d keeps your settings unless you choose to erase the plugin's data.
After Klipper restarts, the **TEST_TOOL_COLORS** and **TEST_FILAMENT** macro
buttons should be gone from Fluidd or Mainsail.

## Build and test

[Build the plugin, run the checks or see how the screen updates](CONTRIBUTING.md)

[AGPL-3.0-or-later](LICENSE)
