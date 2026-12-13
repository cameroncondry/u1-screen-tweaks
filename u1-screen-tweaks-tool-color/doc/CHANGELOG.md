# Changelog

## 0.1.0

- Shows a border around the touchscreen in the color of the tool that's printing.
- Adds a TEST_TOOL_COLORS button in Fluidd and Mainsail to check that it works.
- Adds Thread (default), Smooth, Loop and Spool and a TEST_FILAMENT button to compare them on loaded tools.
- Lets you turn off motion and choose the speed and strand thickness in Bespok3d.
- Moves T0 to T3 next to the temperatures and leaves the IP address clear.
- Interrupts tests when printing starts and improves recovery after a redraw or crash.
- Shows the style below the tool number during tests.
- Keeps animation frames on their own clock while checking printer status.
- Follows the mounted tool through warmup and pauses and ignores tiny velocity readings at rest.
- Leaves room for stock touchscreen messages.
