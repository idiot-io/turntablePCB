# turntablePCB

A 100 mm optical rotary encoder with diagonal sensor rows and direct RC readout.

[![Turntable assembly with the Gray-code wheel](hardware/absolute_turntable/render/preview.png)](https://graycode.z.idiot.io/)

[Open the interactive 3D viewer](https://graycode.z.idiot.io/) to rotate the assembly,
show or hide the wheel, flip it to the guide face, and start or stop the animation.
Below the model, an ideal 10-bit Gray-code simulator follows the animation and
lets you seek to a position. Its zero is the animation start, not a calibrated
sensor reading; it does not simulate the optical sensors or RC timing.

![KiCad 3D view of the turntable base board, showing the front silkscreen and diagonal sensor openings](hardware/absolute_turntable/board-3d.png)

- Open the [KiCad 10 project](hardware/absolute_turntable/absolute_turntable.kicad_pro) to load the base board and its local footprint library.
- Use the matching [diagonal wheel artwork](hardware/wheel_quadrature_100mm_diagonal.svg).
- Read the [layout and bring-up notes](#diagonal-direct-rc--midi-revision) before exporting artwork or building firmware.

Routing is complete; check the fabrication notes below before ordering. The
[ESP-IDF firmware](firmware/README.md) supports this revision; it requires
sensor calibration and hardware bring-up.

## Diagonal direct RC + MIDI revision

Open `hardware/absolute_turntable/absolute_turntable.kicad_pro` to load the schematic, PCB, and
local footprints. The matching wheel is
[`wheel_quadrature_100mm_diagonal.svg`](hardware/wheel_quadrature_100mm_diagonal.svg).

- The 100 × 100 mm base carries a flanged ball bearing at the
  center: MF63ZZ, 3 mm bore × 6 mm OD × 2.5 mm wide, flange Ø7.2 mm × 0.6 mm.
  H3 is a nominal Ø6 mm unplated hole on the board center, with the flange
  seating against the bottom face. Check the actual fit; the outer ring can
  be bonded in place if the hole is loose. An M3 screw through the 3 mm bore
  threads into the wheel hub. The hub and screw hardware clamp only the
  inner ring, leaving the outer ring and shields clear.
- The ten 3.75 × 3.5 mm sensor cutouts have 0.5 mm internal corner radii. The
  two rows are on board diagonals. U9 is 1 mm farther out than the original
  grid, leaving approximately 2.71 mm of FR-4 to the center bore, 2.11 mm
  to the nominal flange edge, and 4.11 mm to the next cutout in its row.
- In KiCad's top view, the northwest row carries U9, U7, U5, U3, U11
  (`SENSE_8`, `SENSE_6`, `SENSE_4`, `SENSE_2`, `SENSE_9`). The northeast row
  carries U8, U6, U4, U2, U12 (`SENSE_7`, `SENSE_5`, `SENSE_3`, `SENSE_1`,
  `SENSE_10`). Both lists run from the spindle outward, at radii 7.46, 15.47,
  24.48, 33.49, and 42.50 mm (northwest) and 10.96, 19.97, 28.98, 37.99, and
  47.00 mm (northeast).
- The wheel's Gray-code artwork is registered in the same
  top-view coordinates as the PCB. Gray bits 9 through 0 run from the spindle
  outward, at the same 7.46 – 47.00 mm track radii. Bit 9 is 3.20 mm wide,
  leaving about 0.20 mm to bit 8. Odd bits are rotated −45°
  for the northwest sensor row; even bits are rotated +45° for the northeast
  row. Check mirroring if printing from the opposite side. Hide the non-wheel
  reference layers when exporting.
- The ESP32 module and TRS jack are on `B.Cu`, with both ports facing the
  bottom edge in KiCad's top view. USB power and MIDI TX are routed on
  `B.Cu` after the module was moved.
- The passives follow the northeast placement pattern, mirrored for the
  northwest row. The ten series resistor outputs are routed on `B.Cu`
  without vias; the local sensor circuits and power are routed as well.
- External 5 V and GND hand-solder pads sit on `B.Cu` beside the module, at
  TP1 (181.5, 149.5, `USB_VBUS`) and TP2 (187.0, 149.5, `GND`). Each is a
  2.0 × 2.5 mm exposed SMD pad with no paste; the GND pad merges into the
  `B.Cu` ground zone, while the 5 V pad is intentionally left unrouted.
- U1 pads 9, 8, 7, 5, and 4 carry `SENSE_7`, `SENSE_5`, `SENSE_3`,
  `SENSE_1`, and `SENSE_10`, respectively. Pads 10, 11, 12, 14, and 15 carry
  `SENSE_8`, `SENSE_6`, `SENSE_4`, `SENSE_2`, and `SENSE_9`. Update any
  firmware pin definitions to match. MIDI TX stays on pad 6.
- Read `SENSE_8`, `SENSE_7`, `SENSE_6`, `SENSE_5`, `SENSE_4`, `SENSE_3`,
  `SENSE_2`, `SENSE_1`, `SENSE_9`, and `SENSE_10` as Gray bits 9 through 0,
  respectively. All ten channels need direct RC readout: charge each channel,
  then time and threshold its decay before decoding.
- USB supplies power and supports native USB MIDI. The Type A TRS MIDI OUT
  circuit switches the receiver current loop through Q1, a 2N7002 on the
  5 V side. R19 holds its gate low during reset. The circuit inverts, so
  firmware must invert the UART TX polarity.

Routing is complete. Before fabrication, refill the zones and rerun DRC with
schematic parity. The 5 V pad stays intentionally unrouted. The stock QRE1113GR
symbol's grounded emitter is a known schematic ERC issue.

The QRE1113GRs are reverse-mounted on `B.Cu`, with lenses pointing through the
cutouts toward the wheel. The local footprint mirrors the lead pattern for
hand soldering and has no stencil paste apertures. The pin-1 mark identifies
the anode. Dry-fit a sensor and the TRS jack on a routed coupon before
fabrication: check lead overlap, solder access, lens height, cutout corner
radius, and locating-peg clearance. Each 3.75 × 3.5 mm cutout is part of its
sensor footprint and moves with it. The 0.79 × 1.13 mm pads have a nominal
0.235 mm pad-to-cutout clearance against the 0.220 mm board rule. Confirm
lead overlap and solderability on the routed coupon. Fit the MF63ZZ
into the center bore on a coupon first. Confirm the bottom flange seats flat
and the wheel spins freely with the M3 screw tightened. Then test stripe
contrast and RC timing.

References: [Waveshare ESP32-S3-Zero resources][waveshare],
[MIDI electrical specification][midi], and the
[QRE1113GR datasheet](QR_QRE1113.GR.pdf).

[waveshare]: https://docs.waveshare.com/ESP32-S3-Zero/Resources-And-Documents
[midi]: https://midi.org/5-pin-din-electrical-specification
