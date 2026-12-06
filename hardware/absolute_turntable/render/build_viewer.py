#!/usr/bin/env python3
"""Rebuild the interactive turntable viewer GLBs from KiCad sources.

The assembly rig (brass risers and the wheel animation) lives in a small
tracked extras GLB.  The base PCB and the wheel PCB are imported whole from
fresh ``kicad-cli pcb export glb`` output, so board shape, cutouts, component
models, soldermask and silkscreen all match the current design.
"""
import argparse
import copy
import json
import struct
from math import cos, pi, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent
WHEEL_Y_OFFSET = 0.002845      # board centre at the old disc centre (3.6 mm)
COPPER_INNER_RADIUS = 0.0026   # Ø5.2 mm centre clearance in the copper planes
COPPER_OUTER_RADIUS = 0.0495   # Ø99 mm copper zone, 0.5 mm inside the edge
COPPER_Y = 0.001545            # just under the 1.56 mm mask surface
GOLD = [0.83, 0.63, 0.30, 1.0]
BLACK = [0.015, 0.017, 0.020, 1.0]
WHITE = [1.0, 1.0, 1.0, 1.0]
INK = [0.025, 0.028, 0.030, 1.0]
UNFLIPPED = "white-wheel-updated-b-silk.glb"
FLIPPED = "white-wheel-flipped-b-silk.glb"
VIEWER_MATERIALS = ("White encoder disc", "Wheel guide metal", "Black B.Silk ink")


def read_glb(path):
    data = Path(path).read_bytes()
    magic, version, size = struct.unpack_from("<4sII", data)
    assert magic == b"glTF" and version == 2 and size == len(data), path
    n, kind = struct.unpack_from("<I4s", data, 12)
    assert kind == b"JSON"
    doc = json.loads(data[20:20 + n])
    off = 20 + n
    n, kind = struct.unpack_from("<I4s", data, off)
    assert kind == b"BIN\0"
    return doc, data[off + 8:off + 8 + n]


def write_glb(path, doc, binary):
    doc["buffers"][0]["byteLength"] = len(binary)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    binary += b"\0" * (-len(binary) % 4)
    Path(path).write_bytes(
        struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(binary))
        + struct.pack("<I4s", len(js), b"JSON") + js
        + struct.pack("<I4s", len(binary), b"BIN\0") + binary
    )


class Copier:
    """Copy accessors, meshes and nodes from a source GLB into the output."""

    def __init__(self, dst, dstbin, src, srcbin):
        self.dst, self.dstbin, self.src, self.srcbin = dst, dstbin, src, srcbin
        self.views = {}

    def buffer_view(self, index):
        if index not in self.views:
            view = copy.deepcopy(self.src["bufferViews"][index])
            start = view.get("byteOffset", 0)
            while len(self.dstbin) % 4:
                self.dstbin.append(0)
            view["buffer"] = 0
            view["byteOffset"] = len(self.dstbin)
            self.dstbin.extend(self.srcbin[start:start + view["byteLength"]])
            self.dst["bufferViews"].append(view)
            self.views[index] = len(self.dst["bufferViews"]) - 1
        return self.views[index]

    def accessor(self, index):
        acc = copy.deepcopy(self.src["accessors"][index])
        assert "sparse" not in acc and "bufferView" in acc
        acc["bufferView"] = self.buffer_view(acc["bufferView"])
        self.dst["accessors"].append(acc)
        return len(self.dst["accessors"]) - 1

    def primitive(self, primitive, material):
        out = copy.deepcopy(primitive)
        out["attributes"] = {
            name: self.accessor(index) for name, index in primitive["attributes"].items()
        }
        if "indices" in primitive:
            out["indices"] = self.accessor(primitive["indices"])
        if material is None:
            out.pop("material", None)
        else:
            out["material"] = material
        return out

    def material(self, index, map_by_name):
        src = self.src["materials"][index]
        name = src.get("name")
        if name in map_by_name:
            return map_by_name[name]
        mat = copy.deepcopy(src)
        self.dst["materials"].append(mat)
        map_by_name[name] = len(self.dst["materials"]) - 1
        return map_by_name[name]

    def mesh(self, name, sources, map_by_name):
        """sources: [(source mesh index, material override or None)]"""
        mesh = {"name": name, "primitives": []}
        for source_index, override in sources:
            for primitive in self.src["meshes"][source_index]["primitives"]:
                mat = override
                if mat is None and "material" in primitive:
                    mat = self.material(primitive["material"], map_by_name)
                mesh["primitives"].append(self.primitive(primitive, mat))
        self.dst["meshes"].append(mesh)
        return len(self.dst["meshes"]) - 1

    def node(self, index, map_by_name):
        src = self.src["nodes"][index]
        node = {}
        for key in ("name", "translation", "rotation", "scale", "matrix", "weights"):
            if key in src:
                node[key] = copy.deepcopy(src[key])
        if "mesh" in src:
            node["mesh"] = self.mesh(
                self.src["meshes"][src["mesh"]].get("name", ""),
                [(src["mesh"], None)], map_by_name)
        children = [self.node(child, map_by_name) for child in src.get("children", [])]
        if children:
            node["children"] = children
        self.dst["nodes"].append(node)
        return len(self.dst["nodes"]) - 1


def mesh_bounds(doc, name):
    mesh = next(m for m in doc["meshes"] if m.get("name") == name)
    lo = [1e9, 1e9, 1e9]
    hi = [-1e9, -1e9, -1e9]
    for primitive in mesh["primitives"]:
        accessor = doc["accessors"][primitive["attributes"]["POSITION"]]
        for axis in range(3):
            lo[axis] = min(lo[axis], accessor["min"][axis])
            hi[axis] = max(hi[axis], accessor["max"][axis])
    return lo, hi


def add_copper_plate(doc, binary, material):
    count = 256
    positions = []
    for i in range(count):
        angle = 2 * pi * i / count
        for radius in (COPPER_INNER_RADIUS, COPPER_OUTER_RADIUS):
            positions += [radius * cos(angle), COPPER_Y, radius * sin(angle)]
    indices = []
    for i in range(count):
        j = (i + 1) % count
        inner_i, outer_i = 2 * i, 2 * i + 1
        inner_j, outer_j = 2 * j, 2 * j + 1
        indices += [inner_i, inner_j, outer_i, inner_j, outer_j, outer_i]

    while len(binary) % 4:
        binary.append(0)
    position_offset = len(binary)
    binary.extend(struct.pack(f"<{len(positions)}f", *positions))
    index_offset = len(binary)
    binary.extend(struct.pack(f"<{len(indices)}H", *indices))

    doc["bufferViews"].append({"buffer": 0, "byteOffset": position_offset,
                               "byteLength": len(positions) * 4, "target": 34962})
    doc["bufferViews"].append({"buffer": 0, "byteOffset": index_offset,
                               "byteLength": len(indices) * 2, "target": 34963})
    doc["accessors"].append({
        "bufferView": len(doc["bufferViews"]) - 2,
        "componentType": 5126,
        "count": count * 2,
        "type": "VEC3",
        "min": [-COPPER_OUTER_RADIUS, COPPER_Y, -COPPER_OUTER_RADIUS],
        "max": [COPPER_OUTER_RADIUS, COPPER_Y, COPPER_OUTER_RADIUS],
    })
    doc["accessors"].append({
        "bufferView": len(doc["bufferViews"]) - 1,
        "componentType": 5123,
        "count": len(indices),
        "type": "SCALAR",
    })
    doc["meshes"].append({
        "name": "Wheel guide metal",
        "primitives": [{
            "attributes": {"POSITION": len(doc["accessors"]) - 2},
            "indices": len(doc["accessors"]) - 1,
            "material": material,
        }],
    })
    return len(doc["meshes"]) - 1


def theme_base_materials(doc):
    """Keep the viewer's black board and opaque white silk."""
    for material in doc["materials"]:
        name = material.get("name", "")
        color = material.get("pbrMetallicRoughness", {}).get("baseColorFactor")
        if name in ("mat_24", "mat_25", "mat_26"):
            material["pbrMetallicRoughness"]["baseColorFactor"] = BLACK
            material["alphaMode"] = "OPAQUE"
        elif name in ("mat_22", "mat_23") and color is not None:
            material["pbrMetallicRoughness"]["baseColorFactor"] = WHITE
            material["alphaMode"] = "OPAQUE"


def add_wheel(doc, binary, export, exportbin, map_by_name):
    copier = Copier(doc, binary, export, exportbin)
    lo, hi = mesh_bounds(export, "wheel_graycode_pcb_PCB")
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    translation = [-cx, WHEEL_Y_OFFSET, -cz]

    white = len(doc["materials"])
    doc["materials"].append({
        "name": "White encoder disc",
        "pbrMetallicRoughness": {"baseColorFactor": [0.98, 0.98, 0.96, 1.0],
                                 "metallicFactor": 0.0, "roughnessFactor": 0.64},
    })
    ink = len(doc["materials"])
    doc["materials"].append({
        "name": "Black B.Silk ink",
        "pbrMetallicRoughness": {"baseColorFactor": INK, "metallicFactor": 0.0,
                                 "roughnessFactor": 0.88},
    })
    metal = len(doc["materials"])
    doc["materials"].append({
        "name": "Wheel guide metal",
        "pbrMetallicRoughness": {
            "baseColorFactor": GOLD, "metallicFactor": 0.9, "roughnessFactor": 0.3,
        },
    })

    # export meshes: 0 = B.SilkS code, 1 = F.Mask, 2 = B.Mask, 3 = board
    board = copier.mesh("Wheel PCB", [(3, white), (1, white), (2, white)], map_by_name)
    code = copier.mesh("Wheel B.Silk code", [(0, ink)], map_by_name)
    plate = add_copper_plate(doc, binary, metal)

    group = next(i for i, n in enumerate(doc["nodes"]) if n.get("name") == "Encoder wheel")
    children = []
    for mesh in (board, code, plate):
        # The copper plate is generated around the wheel pivot, while the
        # exported board meshes keep their absolute board coordinates.
        offset = [0.0, WHEEL_Y_OFFSET, 0.0] if mesh == plate else translation
        doc["nodes"].append({
            "name": doc["meshes"][mesh]["name"],
            "mesh": mesh,
            "translation": offset,
        })
        children.append(len(doc["nodes"]) - 1)
    doc["nodes"][group]["children"] = children
    print(f"  wheel: {len(doc['meshes'][board]['primitives'])} board/mask primitives, "
          f"{len(export['meshes'][0]['primitives'])} code primitives")


def add_base(doc, binary, export, exportbin, map_by_name):
    copier = Copier(doc, binary, export, exportbin)
    lo, hi = mesh_bounds(export, "absolute_turntable_PCB")
    root = copier.node(0, map_by_name)
    # Centre the board on the riser/wheel axis, keeping its vertical offset.
    node = doc["nodes"][root]
    node["translation"] = [
        -(lo[0] + hi[0]) / 2,
        node.get("translation", [0, 0, 0])[1],
        -(lo[2] + hi[2]) / 2,
    ]
    doc["scenes"][doc.get("scene", 0)]["nodes"].append(root)
    print(f"  base: {len(export['meshes'])} meshes, {len(export['nodes'])} nodes")


def validate(doc):
    names = {material.get("name") for material in doc["materials"]}
    missing = set(VIEWER_MATERIALS) - names
    assert not missing, f"viewer materials missing: {sorted(missing)}"
    assert len(doc.get("animations", [])) == 1, "expected one wheel animation"


def build(extras, base, wheel, out_dir):
    doc, binary = read_glb(extras)
    binary = bytearray(binary)
    map_by_name = {m.get("name"): i for i, m in enumerate(doc["materials"])}

    base_doc, base_bin = read_glb(base)
    add_base(doc, binary, base_doc, base_bin, map_by_name)
    wheel_doc, wheel_bin = read_glb(wheel)
    add_wheel(doc, binary, wheel_doc, wheel_bin, map_by_name)
    theme_base_materials(doc)
    validate(doc)

    out_dir = Path(out_dir)
    write_glb(out_dir / UNFLIPPED, doc, binary)
    print(f"  {UNFLIPPED}: {len(doc['meshes'])} meshes, "
          f"{len(doc.get('animations', []))} animation(s)")

    doc, binary = read_glb(out_dir / UNFLIPPED)
    group = next(i for i, n in enumerate(doc["nodes"]) if n.get("name") == "Encoder wheel")
    doc["nodes"].append({
        "name": "Wheel flipped",
        "children": [group],
        "rotation": [1, 0, 0, 0],
        "translation": [0.0, 0.0072, 0.0],
    })
    nodes = doc["scenes"][doc.get("scene", 0)]["nodes"]
    nodes[nodes.index(group)] = len(doc["nodes"]) - 1
    write_glb(out_dir / FLIPPED, doc, binary)
    print(f"  {FLIPPED}: {len(doc['meshes'])} meshes, "
          f"{len(doc.get('animations', []))} animation(s)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extras", type=Path, default=HERE / "viewer-extras.glb")
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, default=HERE)
    args = parser.parse_args()
    build(args.extras, args.base, args.wheel, args.out_dir)


if __name__ == "__main__":
    main()
