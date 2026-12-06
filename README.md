# turntablePCB

A 100 mm optical rotary encoder with diagonal sensor rows and direct RC readout.

[![Turntable assembly with the Gray-code wheel](hardware/absolute_turntable/render/preview.png)](https://graycode.z.idiot.io/)

[Open the interactive 3D viewer](https://graycode.z.idiot.io/) to rotate the assembly,
show or hide the wheel, flip it to the guide face, and start or stop the animation.

![KiCad 3D view of the turntable base board, showing the front silkscreen and diagonal sensor openings](hardware/absolute_turntable/board-3d.png)

- Open the [KiCad 10 project](hardware/absolute_turntable/absolute_turntable.kicad_pro) to load the base board and its local footprint library.
- Use the matching [diagonal wheel artwork](hardware/wheel_quadrature_100mm_diagonal.svg).
- Read the [layout and bring-up notes](hardware/absolute_turntable/DIAGONAL.md) before exporting artwork or building firmware.

Routing is complete; check the fabrication notes in [DIAGONAL.md](hardware/absolute_turntable/DIAGONAL.md) before ordering. Firmware for this revision is not included. Older revisions are available in Git history.
