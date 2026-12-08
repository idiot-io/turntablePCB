# Wheel Gray-code PCB

A standalone 100 mm round wheel board that carries the encoder artwork from
[`../wheel_quadrature_100mm_diagonal.svg`](../wheel_quadrature_100mm_diagonal.svg).
It is a mechanical part: no nets, no components, no BOM or position entries,
but both copper layers are flooded with a solid plane so the mask openings on
the front face expose metal.

## Board

- Ø100 mm outline, 1.6 mm FR-4, two layers. The fabricator follows the
  `Edge.Cuts` centreline.
- H1: 3.2 mm non-plated centre hole, M3 clearance, for the screw that runs
  through the MF63ZZ bearing bore on the base board. For M2 set `CENTER_HOLE`
  to `MountingHole_2.2mm_M2` in the generator and re-run it.
- Coordinates come straight from the artwork, so the code keeps the base
  board's top-view registration and no alignment offset is baked in.
- `F.Cu` and `B.Cu` each carry one filled zone: Ø99 mm (0.5 mm edge clearance)
  with the centre kept clear to Ø5.2 mm so the M3 hole and screw hardware sit on
  laminate, not copper. The zones carry no net.

## Layers

In the SVG, `F.silk` contains front-face guide rings and rim dots that help
users paint their own codes, whether Gray code or another pattern. These marks
are not themselves the encoder code. `B.Silk - 10-bit Gray wheel` contains the
back-silkscreen encoder pattern, which faces the reflectance sensors. The
table below describes how the current PCB implements that artwork; its front
guides are mask openings, not front silkscreen.

| PCB layer | Wheel SVG layer | Content |
|-----------|-----------------|---------|
| `B.SilkS` | `B.Silk - 10-bit Gray wheel` | Ten Gray-code tracks, 32 sectors each, bits 9 (inside) to 0 (outside) |
| `F.Mask` | `Gray code track separators` | Eleven guide rings, one between each pair of tracks plus an outer one at r 49.04 |
| `F.Mask` | `DIY beat pattern guide - rim dots` | 32 beat marks outside the outermost track (largest dot = beat one) |

The code has to be the face turned toward the base board, i.e. `B.SilkS`, and
the wheel is mounted back-side down. The guide rings and dots are soldermask
openings on the opposite face, so the sensors cannot see them; the rim dots
also sit outside the outer track radius. Viewed from the front the code looks
mirrored, which is expected: flip the board over to read it.

The guides are drawn on `F.Mask` rather than `F.SilkS` so their edges come from
the mask artwork instead of ink, and every ring and dot sits over the `F.Cu`
plane, so those openings come out as exposed, finished metal. Select the mask
colour accordingly (and keep the plane intact if you rework this file).

## Registering the print

Coordinates come straight from the SVG's 0–100 mm viewBox, which the base
board already uses for its sensor rows, so there is no offset to apply. Before
a production run, print the back face on paper, lay the proof over the sensor
array with the print toward the sensors, and check that sector zero and the
two 45° diagonal rows line up. Silkscreen is a print, not copper: confirm with
the fabricator that the code lands on the face you expect, and keep the same
orientation across the batch.

## Fabrication notes

- The code is silkscreen; the guides are soldermask openings. Ten rings and
  all rim dots are 0.20 mm / 0.30 mm or wider; the one ring between bits 9 and
  8 is 0.15 mm with 0.03 mm clearance, so a standard 0.15 mm mask holds the
  whole board.
- The outer ring at r 49.04 deliberately crosses the rim dots (kept as drawn
  in the SVG), so those marks read as bumps on the ring rather than free dots.
- Copper: one netless zone per side, Ø99 mm, cleared to Ø5.2 mm at the centre.
  Because the zones connect to nothing, the `isolated_copper` DRC check is set
  to ignore in `wheel_graycode_pcb.kicad_pro`; leave it that way or give the
  planes a net if you rework the file.

## Regenerating

The SVG is the source of truth. After editing it, rebuild with the KiCad 10
Python interpreter (it needs `pcbnew`):

```bash
python build_wheel_graycode.py
kicad-cli pcb drc --exit-code-violations wheel_graycode_pcb.kicad_pcb
```

The script flattens the SVG arcs to polygons with a 2 µm chord tolerance and
asserts the expected 10 tracks, 512 sectors, 10 separator rings and 32 rim dots
before saving, so a changed artwork structure fails loudly instead of
producing a silently wrong wheel.
