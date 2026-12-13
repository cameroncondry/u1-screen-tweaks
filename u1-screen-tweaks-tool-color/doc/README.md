# U1 Screen Tweaks: Tool Color

See the mounted tool's filament color from across the room. The border uses the colors
already on your U1.

## Try it

Wake the screen while the printer is idle. Press **TEST_TOOL_COLORS** in Fluidd
or Mainsail. Each loaded tool with a usable color gets 3 seconds. The style name appears under the tool number. The labels
T0, T1, T2 and T3 match slots 1, 2, 3 and 4 on the touchscreen.

To compare styles, enter one of these in the console.

| Command | What you see |
| --- | --- |
| `TEST_FILAMENT` | Thread, Smooth, Loop and Spool, each on every loaded tool |
| `TEST_FILAMENT MODE=motion` | The same sequence with simulated extrusion |
| `TEST_FILAMENT MODE=motion STYLE=thread` | Just Thread. Try smooth, loop or spool to see one of the others. |

A new test replaces the current one. Starting a print ends the test. The macros
don't heat, move or extrude anything.

## Make it yours

In Bespok3d, choose a style and a filament thickness from 2 to 6 pixels.
Choose 0.25x, 1x or 1.5x for the animation speed. The default is Thread at
4 pixels and 1x.

| Style | What it looks like |
| --- | --- |
| Thread | Twisted strands with a moving shine |
| Smooth | A smooth bead with a moving shine |
| Loop | Two highlights that pass each other in opposite directions |
| Spool | Diagonal grooves like filament wound on a spool |

Check **Turn off animations** to keep a steady color, even in the motion test. Saved choices load on the next test or when
a tool starts printing.

## During a print

During a print, the border follows the tool the U1 reports as mounted.
The color stays steady during warmup and pauses. Forward extrusion starts
the animation. Short retractions keep it moving. During dynamic flow
calibration, motion continues between strokes after extrusion starts.

The border leaves room for touchscreen messages. It clears when all tools
are docked, the job ends or the printer stops reporting a valid tool and color.

This experimental plugin writes directly to the stock screen. Another screen
overlay can interfere with it. If the screen layout isn't recognized, Tool
Color stays off.
