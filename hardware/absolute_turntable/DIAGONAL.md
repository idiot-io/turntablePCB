# Diagonal direct RC + MIDI revision

Open `absolute_turntable.kicad_pro` to load the schematic, PCB, and
local footprints. The matching wheel is
[`wheel_quadrature_100mm_diagonal.svg`](../wheel_quadrature_100mm_diagonal.svg).

- The 100 × 100 mm base carries a press-fit flanged ball bearing at the
  center: MF63ZZ, 3 mm bore × 6 mm OD × 2.5 mm wide, flange Ø7.2 mm × 0.6 mm.
  H3 is that bearing: a 6 mm press bore on the board center, with the flange
  seating against the board face. `F.Cu` stays free of copper in the flange
  zone. The Gray-code wheel screws through the 3 mm bore into a boss on the
  wheel hub; the hub needs a clearance pocket for the flange so only the
  bearing's inner ring turns with the wheel. The 6 mm bore leaves 2.07 mm of
  FR-4 to the innermost cutout, so the press-fit interference does not bear on
  the thin wall beside the sensor slot.
- The ten 3.5 × 3.1 mm sensor cutouts have 0.5 mm internal corner radii. The
  two rows are 90° apart, each on a board diagonal, with 5.51 mm of FR-4
  between cutouts in each row. Track radii run from 6.46 mm to 47.00 mm in
  4.50 mm steps. The innermost cutout corner sits 5.07 mm from center,
  clearing the Ø7.2 mm flange by 1.47 mm.
- In KiCad's top view, the northwest row carries U9, U7, U5, U3, U11
  (`SENSE_8`, `SENSE_6`, `SENSE_4`, `SENSE_2`, `SENSE_9`). The northeast row
  carries U8, U6, U4, U2, U12 (`SENSE_7`, `SENSE_5`, `SENSE_3`, `SENSE_1`,
  `SENSE_10`). Both lists run from the spindle outward, at radii 6.46, 15.47,
  24.48, 33.49, and 42.50 mm (northwest) and 10.96, 19.97, 28.98, 37.99, and
  47.00 mm (northeast).
- The wheel's `B.Silk - 10-bit Gray wheel` artwork is registered in the same
  top-view coordinates as the PCB. Gray bits 9 through 0 run from the spindle
  outward, at the same 6.46 – 47.00 mm track radii. Odd bits are rotated −45°
  for the northwest sensor row; even bits are rotated +45° for the northeast
  row. Check mirroring if printing from the opposite side. Hide the non-wheel
  reference layers when exporting.
- The ESP32 module and TRS jack are on `B.Cu`, with both ports facing the
  bottom edge in KiCad's top view. The old USB power and MIDI TX traces
  still need reconnecting after the module was moved.
- The passives follow the northeast placement pattern, mirrored for the
  northwest row. The ten series resistor outputs are routed on `B.Cu`
  without vias; local sensor circuits and power still need routing.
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

Before fabrication, route and refill, then rerun DRC with schematic parity.
The moved sensor cells leave local sensor↔capacitor↔resistor traces to
reconnect, and the 5 V pad stays intentionally unrouted. The stock QRE1113GR
symbol's grounded emitter is a known schematic ERC issue.

The QRE1113GRs are reverse-mounted on `B.Cu`, with lenses pointing through the
cutouts toward the wheel. The local footprint mirrors the lead pattern for
hand soldering and has no stencil paste apertures. The pin-1 mark identifies
the anode. Dry-fit a sensor and the TRS jack on a routed coupon before
fabrication: check lead overlap, solder access, lens height, cutout corner
radius, and locating-peg clearance. Each 3.5 × 3.1 mm cutout is registered to
its sensor footprint; keep them coaxial when moving either. Press-fit the
MF63ZZ into the center bore on a coupon first: confirm the 6 mm interference
does not crack the FR-4 beside the innermost cutout, the flange seats flat,
and the wheel hub pocket clears the flange through a full turn. Then test
stripe contrast and RC timing.

References: [Waveshare ESP32-S3-Zero resources][waveshare],
[MIDI electrical specification][midi], and the
[QRE1113GR datasheet](../../QR_QRE1113.GR.pdf).

[waveshare]: https://docs.waveshare.com/ESP32-S3-Zero/Resources-And-Documents
[midi]: https://midi.org/5-pin-din-electrical-specification
