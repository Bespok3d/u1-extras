# U1 Tool Park

Puts the tool back in its dock when the Snapmaker U1 leaves it on the carrier.

The stock U1 parks the tool only when a print finishes. Cancel a print, or load or unload filament
from the screen, and the last tool stays on the carrier.

## What you get

- Cancel a print: the tool goes back to its dock, then the printer stops as usual.
- Unload filament from the screen, one tool or several: the last tool goes back to its dock.
- Load filament from the screen: the same.

Nothing to set up. It works as soon as it is installed.

## When it does not park

- During a print, or while a print is paused. A load or unload then is a refill, and the print
  needs its tool.
- When the printer is not homed. Parking would move the head to home it first.
- When no tool is on the carrier, or the printer cannot tell which tool is there.

If a park fails, the console says so, and the rest of the cancel still runs: the heaters still
turn off.
