"""Convert the main Sunbreak longsword meshes and charge texture into GU effects."""

import argparse
from pathlib import Path
import struct
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "01_plugins/arena_training/tools"))
sys.path.insert(0, str(ROOT / "05_reference/fx_test23/source_reference"))
sys.path.insert(0, str(ROOT / "05_reference/经验包/MHGU_TEX_SKILL/code"))
from rise_toadversary import astc_decoder, read_dump, read_texture
from build_effect_assets import entries, pack, pel_groups
from prepare_world_effect_textures import native_ean
import mtgu_tex

MTU = "vfx/mtu/"
FLASH = MTU + "tex_0004_cm_04_0001_alpg.tex.28"
TRAIL = MTU + "tex_0004_cm_10_0091_alba.tex.28"
DIVIDING = MTU + "tex_0004_cm_10_0093_alba.tex.28"
TRAIL_MESH = MTU + "mesh_0004_cm_10_1010.mesh.2008058288"
DIVIDING_MESH = MTU + "mesh_0004_cm_10_1020.mesh.2008058288"
EFX, PEL = 0x6D5AE854, 0x5A525C16


def texture(data, decode):
    offset, stored, padded = struct.unpack_from("<QII", data, 40)
    # NSW strips the zero tail in the swizzled surface of these small mips.
    if not 0 < stored <= padded or offset + stored > len(data):
        raise ValueError("Invalid Switch effect mip")
    mip = bytearray(data[:offset + stored]) + bytes(padded - stored)
    struct.pack_into("<I", mip, 48, padded)
    return np.asarray(read_texture(mip, decode))


def project_mesh(data, pixels, axes, *, ring=False, repeat=False):
    """Rasterize original mesh UVs and vertex opacity into a GU ribbon atlas."""
    if data[:8] != b"MESH\x0d\xd0\xa2\x77":
        raise ValueError("Unexpected Sunbreak effect mesh revision")
    lod, = struct.unpack_from("<Q", data, 24)
    head, = struct.unpack_from("<Q", data, lod + 64)
    group, = struct.unpack_from("<Q", data, head + 16)
    _, index_count, index_start, vertex_start = struct.unpack_from("<4I", data, group + 16)
    if vertex_start or index_start or data[group + 1] != 1:
        raise ValueError("Expected a single effect mesh")
    count, = struct.unpack_from("<I", data, group + 8)
    buffers, = struct.unpack_from("<Q", data, 80)
    layout, vertices, faces, _, _, streams = struct.unpack_from("<QQQIIH", data, buffers)
    offsets = {kind: offset for kind, _, offset in
               (struct.unpack_from("<HHI", data, layout + 8 * i) for i in range(streams))}
    xyz = np.frombuffer(data, "<f4", count * 3, vertices + offsets[0]).reshape(-1, 3)
    uv = np.frombuffer(data, "<f2", count * 2, vertices + offsets[2]).reshape(-1, 2).astype(float)
    opacity = np.frombuffer(data, "u1", count * 4, vertices + offsets[5]).reshape(-1, 4)[:, 3] / 255
    indices = np.frombuffer(data, "<u2", index_count, faces).reshape(-1, 3)
    size = 256
    points = xyz[:, axes].astype(float)
    if ring:
        # The 0061 material uses a four-column PatternAnimParam. Unfold the
        # ring's thickness into the bake so its bright edge survives minification.
        uv[:, 0] /= 4
        points *= 1 + xyz[:, :1] / np.linalg.norm(points, axis=1, keepdims=True)
    points = 2 + (points - points.min(0)) / np.ptp(points, axis=0) * (size - 5)
    points[:, 1] = size - 1 - points[:, 1]
    mask = np.zeros((size, size), dtype=float)
    for ids in indices:
        a, b, c = points[ids]
        m = np.column_stack((b - a, c - a))
        if abs(np.linalg.det(m)) < 1e-6:
            continue
        x, y = np.floor(np.min((a, b, c), axis=0)).astype(int)
        right, bottom = np.ceil(np.max((a, b, c), axis=0)).astype(int)
        yy, xx = np.mgrid[y:bottom + 1, x:right + 1]
        rates = (np.stack((xx, yy), axis=-1) - a) @ np.linalg.inv(m).T
        weights = np.stack((1 - rates.sum(-1), rates[..., 0], rates[..., 1]), axis=-1)
        tex_uv = weights @ uv[ids]
        tex_uv = tex_uv % 1 if repeat else np.clip(tex_uv, 0, 1)
        h, w = pixels.shape[:2]
        color = pixels[np.rint(tex_uv[..., 1] * (h - 1)).astype(int),
                       np.rint(tex_uv[..., 0] * (w - 1)).astype(int)]
        alpha = np.minimum(color[..., 0], color[..., 3]) * (weights @ opacity[ids])
        alpha[weights.min(-1) < -1e-6] = 0
        tile = mask[y:bottom + 1, x:right + 1]
        np.maximum(tile, alpha, out=tile)
    if mask.max() < 40:
        raise ValueError("Source mesh projection has no usable slash")
    alpha = Image.fromarray(np.rint(mask).astype(np.uint8))
    if ring:
        expanded = alpha.filter(ImageFilter.MaxFilter(5))
        halo = np.asarray(expanded.filter(ImageFilter.GaussianBlur(1.5)), dtype=float)
        mask = np.maximum(mask, np.asarray(expanded, dtype=float) * .55) + halo * .34
    rgba = np.full((size, size, 4), 255, dtype=np.uint8)
    rgba[..., 3] = np.rint(mask).clip(0, 255).astype(np.uint8)
    return rgba


def build(dump, original, output, work):
    work.mkdir(parents=True, exist_ok=True)
    src = read_dump(dump, (FLASH, TRAIL, DIVIDING, TRAIL_MESH, DIVIDING_MESH))
    decode = astc_decoder(work)
    catalog = entries(original.read_bytes())
    if len(catalog) != 68 or any(name.startswith("effect/rise_ls/") for name, _ in catalog):
        raise ValueError("Expected the 68-member World Style effect ARC")
    # Get the native texture/EAN type IDs from the paired working template.
    flash = catalog["effect/world/flash_3f60", EFX][1]
    line = catalog["effect/world/iai_line", EFX][1]
    unit = 48 + (struct.unpack_from("<I", flash, 52)[0] >> 8)
    tex_name = flash[unit + 0x70:unit + 0xB0].split(b"\0")[0].decode()
    ean_name = flash[unit + 0x130:unit + 0x170].split(b"\0")[0].decode()
    tex_kind = next(k for (name, k), (_, d) in catalog.items() if name == tex_name and d[:4] == b"TEX\0")
    ean_kind = next(k for (name, k), (_, d) in catalog.items() if name == ean_name and d[:4] == b"EAN\0")

    def add(name, kind, data):
        catalog[name, kind] = (0x40000000 | len(data), bytes(data))

    def atlas(name, pixels):
        h, w = pixels.shape[:2]
        raw = mtgu_tex.swizzle_mip(np.ascontiguousarray(pixels), w, h, 1, 1, 4)
        add(name, tex_kind, mtgu_tex._pack_tex(w, h, 1, 7, [0], raw, 8, 0, 2, 1, 1))
        add(name, ean_kind, native_ean([SimpleNamespace(uv0=(0, 0), uv1=(1, 1))], w, h))
        return name, w, h

    glow = texture(src[FLASH], decode).copy()
    glow[:, :, :3] = glow[:, :, 3:4]
    flash_tex = atlas("effect/rise_ls/charge", glow)
    slash_tex = atlas("effect/rise_ls/trail", project_mesh(src[TRAIL_MESH], texture(src[TRAIL], decode), (2, 1), ring=True))
    divide = project_mesh(src[DIVIDING_MESH], texture(src[DIVIDING], decode), (0, 1))
    # The source EPV rotates this tall mesh nearly 90 degrees around Z.
    divide_tex = atlas("effect/rise_ls/divide", np.rot90(divide))
    key = "effect/pel/pl/world_simple", PEL
    pel = catalog[key][1]
    groups = pel_groups(pel)
    assert not groups[0] and not groups[1]
    rows = [r["raw"] for r in groups[2]]
    record = next(r for r in groups[2] if r["uid"] == 0x3F64)

    def piece(uid, template, image, color, gain, scale, life):
        data = bytearray(template)
        _, unit, lifetime, _ = [48 + (v >> 8) for v in struct.unpack_from("<4I", data, 48)]
        name, w, h = image
        struct.pack_into("<f", data, unit + 32, gain)
        struct.pack_into("<2I", data, unit + 72, color, color)
        struct.pack_into("<2I", data, unit + 96, w // 2, h // 2)
        for offset in (0x70, 0x130):
            data[unit + offset:unit + offset + 64] = name.encode().ljust(64, b"\0")
        struct.pack_into("<4I", data, lifetime, *life, 0)
        if template is flash:
            struct.pack_into("<f", data, unit + 40, scale / w)
        else:
            struct.pack_into("<2I", data, unit + 0x178, color, color)
            width, height = scale
            struct.pack_into("<f", data, unit + 0x180, height * 0.5)
            struct.pack_into("<4f", data, unit + 544, -width * 0.5, 0, 0, 0)
            struct.pack_into("<4f", data, unit + 560, width * 0.5, 0, 0, 0)
        path = f"effect/rise_ls/fx_{uid:x}"
        add(path, EFX, data)
        raw = bytearray(record["raw"][record["payload"]:])
        struct.pack_into("<H", raw, 48, uid)
        rows.append(bytes([len(path)]) + path.encode() + b"\x01\0" + raw)

    # EPV 2000–2002's Color extern parameters and the 0060 light layer.
    for n, (color, gain, extent) in enumerate(((0xFFAA986D, 2., 130.),
                                               (0xFF5EC5E5, 2.3, 175.),
                                               (0xFF4665F0, 2.65, 220.))):
        piece(0x3FE0 + n, flash, flash_tex, color, gain, extent, (2, 5, 16))
    # 553, 552, 551 and 550 use separate groups of the 0061 mesh.
    for n, (size, life) in enumerate((((490., 195.), (0, 10, 5)), ((545., 235.), (0, 10, 5)),
                                       ((605., 260.), (0, 8, 30)), ((490., 465.), (0, 0, 16)))):
        piece(0x3FE3 + n, line, slash_tex, 0xFFFFF899, 4.6, size, life)
    # 17 uses its own original narrow mesh and atlas.
    piece(0x3FE7, line, divide_tex, 0xFFFFF899, 1.1, (420., 53.), (0, 4, 12))
    new_pel = pel[:8] + struct.pack("<3I", 0, 0, len(rows)) + b"".join(rows)
    assert len(pel_groups(new_pel)[2]) == len(rows)
    add(key[0], key[1], new_pel)
    assert len(catalog) == 82
    output.write_bytes(pack(catalog))
    print(len(catalog), "native effect members")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("dump", "original", "output", "work"):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    build(args.dump, args.original, args.output, args.work)
