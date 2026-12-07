# Changelog

## 0.1.4 (2026-12-05)

- The preview shows the colors each file was sliced with, during a print too. Before, a spool
  swapped mid print repainted the file being printed with the new spool's color.
- A file already painted with loaded colors gets its sliced colors back when Moonraker starts.

## 0.1.3 (2026-11-09)

- The preview shows the loaded colors only for the file being printed or paused. Every other file,
  and every file between prints, now shows the colors it was sliced with, instead of colors taken
  from whatever the last print had loaded.
- When a print ends, its file goes back to its sliced colors. A file sliced with no colors goes
  back to showing none.

## 0.1.2 (2026-08-16)

U1 G-code Preview Colors is now a stable plugin. Before, it only showed up in the store if you had set your
plugin channel to testing; now it shows for everyone. Nothing about the plugin itself changed.

## 0.1.1 (2026-07-04)

- Verified on a real Snapmaker U1: the G-code preview now shows each tool's actually loaded
  filament color, confirmed against a live print with a tool-to-extruder remap made on the
  printer's screen at launch.

## 0.1.0

- Plugin skeleton: manifest, config toggle, Moonraker component load hook.
- Moonraker component that fills each G-code file's `filament_colors` metadata array from the
  U1's live `print_task` state, with a per-tool fallback to the file's sliced color and then
  Fluidd's palette.
