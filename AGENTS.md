# Turntable PCB

## Work on the right revision

- The current base board is `hardware/absolute_turntable/absolute_turntable.kicad_pro`. Open the project (not a detached PCB) to pick up `fp-lib-table` and the local `Turntable.pretty` footprints. Use `hardware/wheel_quadrature_100mm_diagonal.svg` as the matching wheel artwork.
- Use local KiCad 10 tools, not Konnect. On this Windows setup, `kicad-cli.exe` and the `python.exe` that imports `pcbnew` are in `C:\Program Files\KiCad\10.0\bin`. Close the PCB editor before scripted writes so it cannot overwrite them.
- Keep the base within 100 × 100 mm and the wheel at 100 mm diameter. Preserve the ten Gray-code tracks and ten sensor centers across the two diagonal rows. Route bends with native KiCad arcs, not imported copper graphics.
- `F.Cu` faces the wheel and must stay free of components and exposed pads. The QRE1113GRs are **reverse-mounted on `B.Cu`**, lenses facing through the routed cutouts. Their pad pattern is mirrored for hand soldering and intentionally has no paste apertures. See `hardware/absolute_turntable/DIAGONAL.md` for the mechanical checks a clean DRC cannot replace.
- Use Solid outlines for imported filled `F.SilkS` polygons. Keep their zero stroke width and fill when reimporting artwork; dashed zero-width outlines make KiCad 10.0.8 generate oversized Gerbers.

## Check layout changes

From the repo root in PowerShell, refill, save, and check schematic parity in one pass:

```powershell
& 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe' pcb drc --refill-zones --save-board --schematic-parity --exit-code-violations -o "$env:TEMP/turntable-drc.txt" hardware/absolute_turntable/absolute_turntable.kicad_pcb
```

- Schematic ERC has a known pin-type error for each stock QRE1113GR emitter tied to ground; investigate new findings separately. Use KiCad 10 for fabrication exports once routing and validation are complete.

## Fabrication bundle

`make fab` writes `build/fab/base-<hash>[-dirty].zip` and `build/fab/wheel-<hash>[-dirty].zip` (gitignored) with Gerbers, drill files, the base position CSV and BOM, and a manifest. The hash is the current commit; `-dirty` appears when that board's own sources have uncommitted changes. Run `make doctor` first to check `kicad-cli` and `zip`. On Windows, run make from Git Bash and pass `KICAD_CLI='C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'`.

The base position file uses KiCad's auxiliary origin, so Y is negative; convert it before handing a CPL to an assembly house. The wheel board has no BOM.

## Interactive viewer

`make viewer` exports both boards with `kicad-cli pcb export glb`, rebuilds the two assembly GLBs and `viewer.json` under `hardware/absolute_turntable/render/`, and needs `python3`. The brass risers and the wheel animation live in the tracked `viewer-extras.glb`; board geometry, masks and silkscreen come from the fresh exports. `make viewer-preview` additionally regenerates `preview.png` and needs Blender.

## Firmware boundary

- This revision has no matching firmware in the repository. All ten sensor inputs use direct RC readout: charge each channel, then time and threshold its decay before decoding. Use the diagonal schematic for the GPIO map; a comparator-output PCNT sketch cannot read these inputs directly.
