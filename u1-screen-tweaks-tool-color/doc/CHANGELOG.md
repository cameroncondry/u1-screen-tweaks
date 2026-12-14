# Changelog

## 0.1.0

- Restores the steady border after a screen change without waiting for
  the next printer reading. Checks for the next pickup faster after docking.
- Requires the 0.16.0 daemon series for root service file ownership.
- Shows the mounted tool's filament color on the stock U1 touchscreen,
  including during manual nozzle cleaning, travel and pauses.
- Animates forward extrusion. Choose Thread, Smooth, Loop or Spool,
  adjust the thickness and speed, or turn motion off.
- Adds TEST_TOOL_COLORS and TEST_FILAMENT to Fluidd and Mainsail for
  previews with the loaded colors and tool numbers.
- Leaves room for the IP address and detected messages. Clears stale
  status and restores covered pixels after a service restart when possible.
