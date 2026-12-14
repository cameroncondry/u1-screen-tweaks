# U1 Screen Tweaks: Tool Color

See the mounted tool's filament color while printing or using the manual
controls. Tool Color uses the colors already on your U1.

Use the stock U1 touchscreen and Bespok3d Staging with daemon 0.16.0-pre
or a compatible newer version. Enable Experiment to see the store listing.
Tool Color runs as root to access the framebuffer and save recovery data
in /run. Avoid other overlays that write to the screen.

## Try it

Wake the screen while the printer is idle. Press **TEST_TOOL_COLORS** in Fluidd
or Mainsail. Each loaded tool with a usable color gets 3 seconds. The style
name appears under the tool number. The labels
T0, T1, T2 and T3 match slots 1, 2, 3 and 4 on the touchscreen.

To compare styles, enter one of these in the console.

| Command | What you see |
| --- | --- |
| `TEST_FILAMENT` | Thread, Smooth, Loop and Spool, each on every loaded tool |
| `TEST_FILAMENT MODE=motion` | The same sequence with simulated extrusion |
| `TEST_FILAMENT MODE=motion STYLE=thread` | Just Thread. Try smooth, loop or spool to see one of the others. |

A test temporarily replaces the mounted color. When it ends, the current
tool color returns. A new test replaces the old one. Starting a print ends
the test. The macros don't heat, move or extrude anything.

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

Check **Turn off animations** to keep a steady color, even in the motion
test. Settings load on pickup, service start with a tool mounted or a test.
If you upgraded from Laydown, its new name is Smooth. Select Thread and
save if you want to switch to the new default.

## When the border changes

Pick up a tool and open the coordinates screen. The border stays steady
while you move the tool or clean its nozzle. Forward extrusion starts
the animation. Short retractions keep the motion smooth. During dynamic
flow calibration, it continues between strokes after extrusion starts.
When the screen refreshes, the plugin checks the edges and puts the strand
back if needed.

A pause keeps the color steady. When the job ends, the color stays until
the tool docks. The border clears if the printer can't confirm a mounted
tool and its color or if status goes stale.

Tool Color leaves room for detected stock messages. Firmware changes can
affect detection. If the screen layout is unsupported, the service stays
off. If the overlay interferes with controls, uninstall it in Bespok3d
while the printer is idle.
