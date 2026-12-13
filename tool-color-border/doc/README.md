# Tool Color Border

The touchscreen gets a thin border in the color of the tool that is printing right now. On a
multicolor print it changes with every tool swap, so a glance at the printer tells you which spool
is going down.

## Check it is working

Right after you install it, with the printer idle, watch the touchscreen. Within a few seconds the
edge of the screen shows tool 1's color, then tool 2's, then tool 3's and tool 4's, for a moment
each, and then clears. That means the plugin is running, can draw on the screen and reads your
spool colors. Black filament can be hard to see against the dark screen edge, and two tools with the
same color look like one longer flash. The check runs again whenever the plugin starts, so a reboot
shows it again. It never runs while a print is running or paused.

## When the border shows

- It comes on when a tool starts extruding during a print, on the prime tower or on the part. A
  purge at the start of the print counts as extruding, so it can light the border too.
- It stays on through retractions and travel moves.
- It goes off when the next tool is picked up, and comes back in the new color once that tool starts
  extruding.
- It goes off when the print pauses, is cancelled or finishes. Outside a print, nothing is drawn
  apart from the start-up check.

## Where the color comes from

The color is the one the U1 already keeps for each tool: read from the spool's RFID tag, picked on
the touchscreen, or set by the Spoolman helper plugin. There is nothing to configure.

## Safe by default

The plugin only draws while a tool is printing, and for the few seconds of the start-up check. When
it stops for any reason (uninstall, an update, an error, a stop from the Bespok3d app), it puts back
the pixels it covered. If it is ever killed or crashes, the Bespok3d daemon restarts it and the
restart takes the old border down first. A reboot always clears the screen. On a screen with a
different size or color layout than the U1's, it draws nothing at all.

## Good to know

- Not yet tried alongside Remote Screen. Remote Screen is expected to only read the screen, so the
  two should not get in each other's way.
- Install it while the printer is idle: Bespok3d refuses installs during a print.
