# U1 G-code Preview Colors

Fluidd's G-code preview colors each tool's lines from the file's Moonraker metadata array
`filament_colors`. On the Snapmaker U1 that array is always empty (the firmware stores a
different, singular field), so every file shows the same fallback palette. This plugin fills that
array from the colors the file was sliced with.

## What it does

- Writes a `filament_colors` array into each G-code file's Moonraker metadata, one entry per
  tool, taken from the file's own sliced colors, so Fluidd's preview (legend and lines) shows them.
- Keeps the sliced colors during a print too. A spool swapped mid print does not repaint the file.
- Leaves Fluidd's default palette for a tool the slicer gave no color.
- A file painted with loaded colors by an older version gets its sliced colors back when
  Moonraker starts.

## What it does not do

- It never changes Fluidd itself. Only the metadata Fluidd already reads is filled in.
- It never edits the G-code file's own sliced color comment.
- It never shows the colors loaded in the printer.

## Requirements

- A Snapmaker U1.

## Configuration

- **Fill per-tool colors** (toggle, on by default): turn off to stop filling new G-code files. A
  file already filled while the toggle was on keeps its colors until Moonraker recomputes that
  file's metadata (a rescan or re-add); it is not stripped immediately.

## Setup

1. Install this plugin from the Bespok3d store.
2. No further configuration is required; colors fill in automatically for every file.
