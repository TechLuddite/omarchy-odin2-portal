# C011: Investigate fullscreen black capture before proposing recorder changes

Target: [ammen99/wf-recorder](https://github.com/ammen99/wf-recorder), provisional.
Status: `research_only`. Priority: 3. Initial evidence October 13, reviewed
October 15, 2026. Not submitted.

## Problem

The desktop video feed sent to OBS turns black while a fullscreen game runs,
although native screenshots show the game. Desktop video at 1280×720 and 30 fps
works. Fullscreen game capture does not.

## Proposed change

Reduce the problem to a capture/compositor reproducer, identify the responsible
project among the compositor, the capture protocol and the recorder, and propose
a patch only after a measured fix.

## Evidence

The `--no-dmabuf` diagnostic did not fix it. No cause is localized yet. Upstream
`master` was `c5de47440e8e81c92befb696cb69819cdb3bfe8a`. See the
[upstream review record](upstream-review.json) and the [backlog](../backlog.md).

## Before submission

- Measure fullscreen capture, latency and performance.
- Keep account imagery out of public reproductions.

## Credits

wf-recorder, Hyprland, FFmpeg/x264 and OBS contributors. See
[source pins](../../sources.json) and [credits](../../CREDITS.md).
