"""Import the Sunbreak Long Sword's Silkbind actions into an enhanced w07 ARC."""
import argparse
from copy import deepcopy
from math import cos, pi, sin
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import zlib

from import_rise_sacred import BODY_ENTRY, Pak, SACRED_DIVIDING_LINK
from import_rise_sheathe330 import ROOT, MotionList, convert, encode_bank, gu_lmt, read_member
from build_runtime_bank import native_root, sample
from rise_motion import qslerp
from extract_sources import arc_members
from rise_ls_field_motions import DRAWN_LEDGE_CLIPS

sys.path.insert(0, str(ROOT / "01_plugins/rise_charge_blade"))
from build_motions import expand_motion_table, root_turn_angles, split_root_rotation

# LongSword.motfsm2.43, patch_015 #43: WireXReplaceE_MR and atk_126.
HELM_GLIDE = (134, 31, 43)
# The four Water Moon links have no attacks of their own. MOT111 belongs
# to the standing link's continuation; the moving link reuses slot 217.
SERENE_FOLLOW_CLIPS = ((333, 5, 36), (334, 6, 36), (335, 7, 44), (336, 14, 41),
                       (111, 113, 147))
TEMPERED_THRUST_CLIPS = ((307, 11, 23), (308, 15, 19), (309, 254, 23))
DRAWN_RUN_CLIPS = ((5, 256, 61), (6, 257, 71), (7, 258, 71), (8, 259, 58),
                   (320, 260, 49), (321, 261, 45))
SMALL_IAI_FADE = (305, 262, 23)
IAI_FOLLOW_CLIPS = ((317, 263, 17), (302, 264, 33))
SPIRIT_TWO_FADE = (310, 265, 11)
UPPER_FIRST = (314, 288, 29)
OVERHEAD_FADE = (300, 291, 25)
SPIRIT_UPPER_CLIPS = ((311, 266, 21), (312, 267, 21), (313, 268, 29), (328, 269, 20))
DRAW_DOUBLE_FOLLOW_CLIPS = ((329, 270, 42), (337, 271, 21))
SPIRIT_ONE_THRUST = (306, 272, 15)
EVADE_FOLLOW_CLIPS = ((318, 273, 30), (319, 274, 50))
EVADE_GAIT_CLIPS = ((14, 275, 64), (15, 276, 58))
DRAWN_SMALL_STEP = (71, 277, 37)
MOVING_SHEATHE = (9, 278, 103)
DRAWN_MID_STEP = (72, 279, 73)
DRAWN_HIGH_STEP = (73, 280, 97)
DRAWN_MID_COMMON_STEP = (72, 281, 73)
DRAWN_WIND_RECOVERY = (454, 355, 71)
EVADE_STEP_SPEC = (ROOT / "01_plugins/mhw_ls_rebuild/research/source_v12_20261123"
                   / "01_plugins/mhw_ls_rebuild/c/rise_ls_evade_steps.inc")
EVADE_STEP_RECOVERY_FRAMES = 58
DEFAULT_GU_ROMFS = ROOT / "Windows-MHGUXX-Relink/data/romfs"
DRAWN_RUN_TURNS = DRAWN_RUN_CLIPS[1:3] + (EVADE_GAIT_CLIPS[1],)
SILK_CLIPS = (
    (159, 53, 146), (126, 54, 254), (127, 55, 111),
    (139, 56, 78), (140, 57, 58), (109, 58, 159), (160, 16, 167),
    (128, 17, 36), (130, 18, 82), (131, 19, 2), (132, 20, 123),
    (136, 21, 125), (137, 22, 2), (138, 23, 89),
    (133, 24, 156), (157, 25, 75), (158, 26, 41), (135, 27, 108),
    HELM_GLIDE,
)


def replace(arc, entry, flags, data):
    packed = zlib.compress(data, 9)
    arc.extend(bytes(-len(arc) % 16))
    struct.pack_into("<III", arc, entry + 68, len(packed), flags | len(data), len(arc))
    arc.extend(packed)


def vertical_curves(motions, output):
    # The active hit/rebound and strong Helm Breaker phases use their animated
    # Root Y. Their AccelSet entries in MOTFSM are explicitly disabled.
    lines = ["/* Switch Bank 100. Root heights in GU centimetres at 60 Hz. */"]
    for motion in (136, 133):
        clip = convert(motions, motion, fps=60)
        track = next(t for t in clip["tracks"] if t["usage"] == 4)
        origin = track["values"][0][1]
        values = [str(round((sample[1]-origin)*4)) for sample in track["values"]]
        lines.append(f"static const short rise_silk_y_{motion}[]={{")
        for start in range(0, len(values), 16):
            lines.append("    " + ",".join(values[start:start+16]) + ",")
        lines.append("};")
    output.write_text("\n".join(lines)+"\n", encoding="ascii")


def silk_hit_requests(blade, shell):
    root = Path(__file__).resolve().parents[3]
    reasy = root / ".tools/reasy-8c35b7c"
    sys.path[:0] = [str(reasy / "source"), str(reasy / "python")]
    from tools.cli.formats.rcol.query import run

    def read(scratch, name, data):
        path = Path(scratch) / (name + ".rcol.20")
        path.write_bytes(data)
        records = run(SimpleNamespace(source=path, registry=reasy / "source/resources/data/dumps/rszmhrise.json",
                                      request_id=None, field0=None, index=None))["requests"]
        return records

    with TemporaryDirectory() as scratch:
        blade_requests = read(scratch, "LongSword", blade)
        b = {r["id"]: r["fields"] for r in blade_requests}
        sh = {r["id"]: r["fields"] for r in read(scratch, "LongSwordShell", shell)}
    # HDP 125..136. Request ID and MOTFSM field0 are distinct RCOL columns.
    records = (b[65], b[39], b[45], b[46], b[36], b[37], b[38],
               sh[1], sh[2], sh[6], sh[0], b[64], b[4])
    by_fsm = {r["field0"]: r["fields"] for r in blade_requests if r["group_index"] == 4}
    air_records = tuple(by_fsm[i] for i in (44, 45, 46, 47, 56, 57, 58, 55,
                                             15, 43, 16, 52, 53, 54, 14, 49))
    attacks = [{key: field["value"] for key, field in row.items()} for row in records + air_records]
    for attack in attacks:
        if attack["_SubRate"] != attack["_DebuffRate"]:
            raise ValueError("Element and status no longer share the same GU multiplier")
    return attacks[:12], attacks[12], attacks[13:-2], attacks[-2:]


def add_combo_thrust_hit(rows, attack):
    # Row 139 is selected only for the atk_104_1 bind. Retain GU's native
    # thrust flags and use RCOL request 4 for the window, damage and gauge.
    if len(rows) != 16 + 139 * 56:
        raise ValueError("Expected free combo thrust hit row 139")
    row = rows[16 + 4 * 56:16 + 5 * 56]
    struct.pack_into("<HHI", row, 0, attack["_HitStartDelay"], attack["_HitEndDelay"], attack["_BaseDamage"])
    struct.pack_into("<ffI", row, 40, attack["_SubRate"], attack["_BreakRate"], attack["_BaseDamage"])
    row[0x26] = attack["_SpecialPoint"]
    rows.extend(row)
    struct.pack_into("<I", rows, 8, (len(rows) - 16) // 56)


def add_air_spirit_hits(rows, attacks):
    # HDP 140–147 hold the red branch. Low air/landing use 148–151.
    # Middle reuses the matching red rows except for low-gauge air (152–153).
    if len(rows) != 16 + 140 * 56 or struct.unpack_from("<I", rows, 8)[0] != 140:
        raise ValueError("Expected free air Spirit hit rows 140–153")
    windows = [(a["_HitStartDelay"], a["_HitEndDelay"]) for a in attacks]
    if windows != [(8, 10), (26, 12), (54, 999), (0, 10)] * 2 + [(22, 9999), (0, 10)] * 2 + [(8, 10), (26, 12)]:
        raise ValueError("Incompatible Sunbreak air Spirit hit windows")
    template = rows[16 + 124 * 56:16 + 125 * 56]
    for attack in attacks:
        row = bytearray(template)
        damage = attack["_BaseDamage"]
        # The controller issues each native request on its source frame.
        struct.pack_into("<HHI", row, 0, 0, attack["_HitEndDelay"], damage)
        struct.pack_into("<ffI", row, 40, attack["_SubRate"], attack["_BreakRate"], damage)
        row[0x26] = attack["_SpecialPoint"]
        rows.extend(row)
    struct.pack_into("<I", rows, 8, (len(rows) - 16) // 56)


def add_jump_slash_hit(rows, attacks):
    if len(rows) != 16 + 154 * 56 or struct.unpack_from("<I", rows, 8)[0] != 154:
        raise ValueError("Expected free jump slash hit row 154")
    keys = ("_HitStartDelay", "_HitEndDelay", "_BaseDamage", "_SubRate", "_BreakRate", "_SpecialPoint")
    values = [tuple(attack[key] for key in keys) for attack in attacks]
    if len(values) != 2 or values[0] != values[1] or values[0][:2] != (10, 999):
        raise ValueError("Unexpected normal and Wirebug jump slash rows")
    _, duration, damage, element, part_break, gauge = values[0]
    row = rows[16 + 124 * 56:16 + 125 * 56]
    struct.pack_into("<HHI", row, 0, 0, duration, damage)
    struct.pack_into("<ffI", row, 40, element, part_break, damage)
    row[0x26] = gauge
    rows.extend(row)
    struct.pack_into("<I", rows, 8, 155)


def append_silk_motions(arc, motions, slots, *, field_common=None, reaction_common=None):
    entry, flags, bank = read_member(arc)
    clips = []
    for motion, slot, frames in slots:
        clip = convert(motions, motion, fps=60)
        if clip["frames"] != frames or gu_lmt.anims(bank)[slot]:
            raise ValueError(f"Unexpected MOT {motion} or occupied GU slot {slot}")
        if (motion, slot, frames) in DRAWN_RUN_TURNS:
            split_root_rotation(clip, root_turn_angles(motions, motion))
        clip.update(index=len(clips), native_index=101)
        root = next(track for track in clip["tracks"] if track["usage"] == 4)
        origin = root["values"][0]
        root["values"] = [tuple(p - q for p, q in zip(v[:3], origin)) + (v[3],) for v in root["values"]]
        clips.append(clip)
    encoded = bytearray(encode_bank(bank, clips))
    for (motion, _, _), clip, header in zip(slots, clips, gu_lmt.anims(encoded)):
        root = next(track for track in clip["tracks"] if track["usage"] == 4)
        # Keep source fall cycles active until GU confirms ground contact.
        loop = 0 if motion in (131, 134, 137, 158) and clip["loop"] else 0xffffffff
        struct.pack_into("<II4f", encoded, header + 8, clip["frames"], loop, *root["values"][-1][:3], 0)
        # Runtime owns the counter windows and the real blade requests.
        struct.pack_into("<II", encoded, header + 0x30, 0x00800000, 0)
    bank = gu_lmt.splice(bank, encoded, [(i, row[1]) for i, row in enumerate(slots)])
    if field_common is not None:
        bank = add_moving_sheathe(add_drawn_small_step(bank, motions), motions)
        bank = add_drawn_upper_steps(bank, motions, field_common)
        bank = add_drawn_evade_steps(bank, motions, field_common)
        bank = add_drawn_ledge(bank, motions)
    if reaction_common is not None:
        bank = add_drawn_wind_recovery(bank, motions, reaction_common)
    replace(arc, entry, flags, bank)


def add_drawn_small_step(bank, motions):
    motion, slot, frames = DRAWN_SMALL_STEP
    headers = gu_lmt.anims(bank)
    carrier = 61
    root = native_root(bank, carrier)
    clip = convert(motions, motion, fps=60)
    if headers[slot] or len(root) != frames or clip["frames"] != 53:
        raise ValueError("Unexpected MOT71 or native small-step carrier")
    # GU performs the physical climb outside this LMT. Retain its advance
    # and clock so the source pose cannot apply a second lift or cross the lip early.
    for track in clip["tracks"]:
        track["values"] = root if track["usage"] == 4 else track["values"][:frames]
    clip.update(index=0, frames=frames, native_index=carrier)
    encoded = encode_bank(bank, [clip])
    return gu_lmt.splice(bank, encoded, [(0, slot)])


def add_moving_sheathe(bank, motions):
    motion, slot, frames = MOVING_SHEATHE
    headers = gu_lmt.anims(bank)
    clip = convert(motions, motion, fps=60)
    if headers[slot] or not headers[9] or clip["frames"] != frames:
        raise ValueError("Unexpected MOT9 or native moving-sheathe carrier")
    root = next(track for track in clip["tracks"] if track["usage"] == 4)
    origin = root["values"][0]
    root["values"] = [tuple(p-q for p,q in zip(key[:3],origin[:3]))+(key[3],) for key in root["values"]]
    clip.update(index=0, native_index=9)
    encoded = bytearray(encode_bank(bank, [clip]))
    header = gu_lmt.anims(encoded)[0]
    struct.pack_into("<II4f", encoded, header+8, frames, 0xffffffff, *root["values"][-1][:3], 0)
    return gu_lmt.splice(bank, encoded, [(0, slot)])


def read_common_locomotion(romfs, bank=0):
    archive = (romfs / "nativeNX/arc/player/quest/com.arc").read_bytes()
    return next(data for entry, data in arc_members(archive) if entry["name"] == f"player/mot/co/co_{bank}")


def add_drawn_wind_recovery(bank, motions, common):
    motion, slot, frames = DRAWN_WIND_RECOVERY
    clip = convert(motions, motion, fps=60)
    if gu_lmt.anims(bank)[slot] or clip["frames"] != 81:
        raise ValueError("Unexpected MOT454 or occupied wind recovery slot")
    # The Switch states enter MOT454 at F15 and leave at F70.
    for track in clip["tracks"]:
        track["values"] = track["values"][:frames]
    root = next(track for track in clip["tracks"] if track["usage"] == 4)
    origin = root["values"][15]
    root["values"] = [
        tuple(value - base for value, base in zip(key[:3], origin[:3])) + (key[3],)
        for key in root["values"]
    ]
    clip.update(index=0, frames=frames, native_index=26)
    encoded = bytearray(encode_bank(common, [clip]))
    header = gu_lmt.anims(encoded)[0]
    struct.pack_into("<II4f", encoded, header + 8, frames, 0xffffffff, *root["values"][-1][:3], 0.)
    events, = struct.unpack_from("<I", encoded, header + 0x34)
    for group in range(4):
        count, rows = struct.unpack_from("<II", encoded, events + 72 * group + 64)
        if group == 0:
            if count != 2 or struct.unpack_from("<4I", encoded, rows) != (1, 74, 0, 1):
                raise ValueError("Unexpected native wind recovery event channel")
            struct.pack_into("<I", encoded, rows + 4, frames - 1)
        else:
            if count != 1 or struct.unpack_from("<2I", encoded, rows) != (0, 75):
                raise ValueError("Unexpected native wind recovery empty channel")
            struct.pack_into("<I", encoded, rows + 4, frames)
    return gu_lmt.splice(bank, encoded, [(0, slot)])


def add_drawn_upper_steps(bank, motions, common):
    placements = gu_lmt.anims(bank)
    medium = convert(motions, DRAWN_MID_STEP[0], fps=60)
    high = convert(motions, DRAWN_HIGH_STEP[0], fps=60)
    for first, tail in zip(high["tracks"], medium["tracks"], strict=True):
        if (first["usage"], first["bone"]) != (tail["usage"], tail["bone"]):
            raise ValueError("MOT73 and its MOT72 continuation use different joints")
        first["values"].extend(tail["values"][19:])
    for row, clip, native, carrier, native_lift, source_lift in (
        (DRAWN_MID_STEP, medium, bank, 61, 12, 18),
        (DRAWN_HIGH_STEP, high, common, 121, 18, 42),
        (DRAWN_MID_COMMON_STEP, deepcopy(medium), common, 121, 18, 18),
    ):
        _, slot, frames = row
        if placements[slot] or any(len(t["values"]) != frames for t in clip["tracks"]):
            raise ValueError(f"Unexpected drawn step frames or occupied GU slot {slot}")
        root = native_root(native, carrier)
        # Lift height comes from GU scene collision. Map its advance to the
        # source clip with the same zero-travel ascent and total distance.
        travel = [sample(root, frame * native_lift / source_lift) for frame in range(source_lift)]
        travel.extend(sample(root, native_lift + (frame-source_lift) *
                             (len(root)-1-native_lift) / (frames-1-source_lift))
                      for frame in range(source_lift, frames))
        next(t for t in clip["tracks"] if t["usage"] == 4)["values"] = travel
        clip.update(index=0, frames=frames, native_index=carrier)
        encoded = bytearray(encode_bank(native, [clip]))
        struct.pack_into("<II", encoded, gu_lmt.anims(encoded)[0]+8, frames, 0xffffffff)
        bank = gu_lmt.splice(bank, encoded, [(0, slot)])
    return bank


def evade_step_rows():
    rows = []
    for line in EVADE_STEP_SPEC.read_text(encoding="ascii").splitlines():
        if not line.startswith("RISE_EVADE_STEP("):
            continue
        match = re.fullmatch(r"RISE_EVADE_STEP\([A-Z_]+, ([\d, ]+)\)", line)
        if match is None:
            raise ValueError(f"Invalid evade step row {line}")
        rows.append(tuple(map(int, match[1].split(","))))
    if len(rows) != 4:
        raise ValueError("Expected four evade step carriers")
    return rows


def evade_step_back_turn(motions):
    angles = root_turn_angles(motions, 462, starts_reversed=None)
    # The same ten-frame entrance mix as the rest of the recovery.
    return [angle * min(frame / 10, 1.) for frame, angle in enumerate(angles)]


def add_drawn_evade_steps(bank, motions, common):
    rows = evade_step_rows()
    headers = gu_lmt.anims(bank)
    last_slot = max(max(row[-3:]) for row in rows)
    if len(headers) <= last_slot:
        bank = expand_motion_table(bank, last_slot + 1)
        headers = gu_lmt.anims(bank)
    back_turn = evade_step_back_turn(motions)
    for motion, rise_frames, rise_end, carrier, native_end, left, right, back in rows:
        native = bank if carrier == 61 else common
        root = native_root(native, carrier)
        for recovery, slot in ((463, left), (463, right), (462, back)):
            main = convert(motions, motion, fps=60)
            tail = convert(motions, recovery, fps=60)
            if headers[slot] or main["frames"] != rise_frames or tail["frames"] != EVADE_STEP_RECOVERY_FRAMES:
                raise ValueError(f"Unexpected evade step layout for {motion}/{recovery} at {slot}")
            frames = rise_frames + EVADE_STEP_RECOVERY_FRAMES
            travel = [sample(root, frame * native_end / rise_end) for frame in range(rise_end)]
            travel.extend(sample(root, native_end + (frame-rise_end) *
                                 (len(root)-1-native_end) / (frames-1-rise_end))
                          for frame in range(rise_end, frames))
            for exit_track, track in zip(tail["tracks"], main["tracks"], strict=True):
                if (track["usage"], track["bone"]) != (exit_track["usage"], exit_track["bone"]):
                    raise ValueError("Evade step and recovery joints must match")
                if track["usage"] == 4:
                    # The native carrier owns the actual climb and terrain displacement.
                    track["values"] = travel
                    continue
                last = track["values"][-1]
                # The source blends from the climb into the recovery for ten frames.
                for frame, value in enumerate(exit_track["values"][:10]):
                    weight = frame / 10
                    if track["usage"] in (0, 3):
                        track["values"].append(qslerp(last, value, weight))
                    else:
                        track["values"].append(tuple(a + (b-a)*weight for a,b in zip(last, value)))
                track["values"].extend(exit_track["values"][10:])
            main.update(index=0, frames=frames, native_index=carrier)
            if slot == back:
                split_root_rotation(main, [0.] * rise_frames + back_turn)
            else:
                # MOT463 itself has zero root yaw. AngleCtrl turns the body
                # while the GU root solver needs the original climb lane.
                sign = -1 if slot == left else 1
                turns = [0.] * rise_frames + [
                    sign * min(max(frame - 16, 0) * .2, pi / 2)
                    for frame in range(EVADE_STEP_RECOVERY_FRAMES)
                ]
                main["tracks"].insert(0, dict(bone=255, usage=3, values=[
                    (0., sin(angle / 2), 0., cos(angle / 2)) for angle in turns
                ]))
            encoded = bytearray(encode_bank(native, [main]))
            header = gu_lmt.anims(encoded)[0]
            struct.pack_into("<II4f", encoded, header+8, frames, 0xffffffff, *travel[-1][:3], 0)
            bank = gu_lmt.splice(bank, encoded, [(0, slot)])
    return bank


def add_drawn_ledge(bank, motions):
    placements = gu_lmt.anims(bank)
    native_landing = native_root(bank, 52)
    clips = []
    for index, (motion, slot, frames) in enumerate(DRAWN_LEDGE_CLIPS):
        clip = convert(motions, motion, fps=60)
        if placements[slot] or clip["frames"] != frames:
            raise ValueError(f"Unexpected drawn ledge clip {motion} or occupied slot {slot}")
        # The native airborne action supplies translation. Keep the native
        # landing advance on the retargeted pose to stay within the tread.
        root = next(t for t in clip["tracks"] if t["usage"] == 4)
        if motion < 77:
            root["values"] = [(0.0, 0.0, 0.0, 1.0)] * frames
        else:
            root["values"] = [sample(native_landing, i*(len(native_landing)-1)/(frames-1))
                              for i in range(frames)]
        clip.update(index=index, native_index=51 if motion < 77 else 52)
        clips.append(clip)
    encoded = bytearray(encode_bank(bank, clips))
    for (motion, _, frames), at in zip(DRAWN_LEDGE_CLIPS, gu_lmt.anims(encoded), strict=True):
        loop = 0 if motion == 76 else 0xffffffff
        struct.pack_into("<II", encoded, at+8, frames, loop)
    return gu_lmt.splice(bank, encoded, [(i,row[1]) for i,row in enumerate(DRAWN_LEDGE_CLIPS)])


def read_silk_motions(patch):
    pak = Pak(patch)
    try:
        return MotionList(pak.data(BODY_ENTRY))
    finally:
        pak.f.close()


def import_silk(patch, source, vertical_header=None, *, gu_romfs=DEFAULT_GU_ROMFS):
    arc = bytearray(source)
    motions = read_silk_motions(patch)
    if vertical_header is not None:
        vertical_curves(motions, vertical_header)
    append_silk_motions(arc, motions, SILK_CLIPS + SERENE_FOLLOW_CLIPS + TEMPERED_THRUST_CLIPS
                        + DRAWN_RUN_CLIPS + (SMALL_IAI_FADE,) + IAI_FOLLOW_CLIPS
                        + (SPIRIT_TWO_FADE, UPPER_FIRST, OVERHEAD_FADE, SACRED_DIVIDING_LINK)
                        + SPIRIT_UPPER_CLIPS + DRAW_DOUBLE_FOLLOW_CLIPS
                        + (SPIRIT_ONE_THRUST,) + EVADE_FOLLOW_CLIPS + EVADE_GAIT_CLIPS,
                        field_common=read_common_locomotion(gu_romfs),
                        reaction_common=read_common_locomotion(gu_romfs, 1))
    # GU attachment 255 is the actor root. RCOL groups 5/6 use Root
    # capsules with one radius and two endpoints in metres.
    donor = Pak(patch.with_name("re_chunk_000.pak.patch_012.pak"))
    try:
        rcol = donor.data(16069)
        shell_rcol = donor.data(7208)
    finally:
        donor.f.close()
    hit_shape = False
    hit_data = False
    for index in range(struct.unpack_from("<H", arc, 6)[0]):
        entry = 12 + 80 * index
        name, _, size, flags, offset = struct.unpack_from("<64sIIII", arc, entry)
        name = name.rstrip(b"\0").replace(b"\\", b"/")
        if name == b"player/hit/pl_we07_hitsize":
            old = zlib.decompress(arc[offset:offset + size])
            count, = struct.unpack_from("<I", old, 8)
            if old[:4] != b"HTS\0" or count != 14:
                raise ValueError("Expected the enhanced HTS after dedicated thrust capsules")
            end = 16 + 8 * count
            result = bytearray(old[:end] + bytes(16) + old[end:])
            struct.pack_into("<I", result, 8, count + 2)
            for i in range(count):
                at = 20 + 8 * i
                struct.pack_into("<I", result, at, 16 + struct.unpack_from("<I", old, at)[0])
            table, = struct.unpack_from("<Q", rcol, 48)
            for i, group in enumerate((5, 6)):
                n, _, shapes = struct.unpack_from("<IIQ", rcol, table + 80*group + 32)
                if n != i + 1:
                    raise ValueError("Unexpected Sunbreak aerial collider")
                struct.pack_into("<II", result, end + 8*i, n, len(result))
                for j in range(n):
                    shape = shapes + 160*j
                    bone, = struct.unpack_from("<Q", rcol, shape + 48)
                    if rcol[bone:bone+10] != "Root\0".encode("utf-16le"):
                        raise ValueError("Airborne shape is no longer rooted on the actor")
                    a = struct.unpack_from("<4f", rcol, shape + 80)
                    b = struct.unpack_from("<4f", rcol, shape + 96)
                    radius, = struct.unpack_from("<f", rcol, shape + 112)
                    result.extend(struct.pack("<4H10f", 255, 255, 1, int(j == 0), 0, radius*100,
                                              *(v*100 for v in a+b)))
            replace(arc, entry, flags & 0xc0000000, result)
            hit_shape = True
            continue
        if name != b"player/hit/pl_we07_hitdata":
            continue
        rows = bytearray(zlib.decompress(arc[offset:offset + size]))
        if rows[:4] != b"HDP\0" or len(rows) != 16 + 125 * 56 or struct.unpack_from("<I", rows, 8)[0] != 125:
            raise ValueError("Expected the enhanced w07 hit bank ending in Dividing Slash")
        attacks, combo_thrust, air_spirit, jump_slash = silk_hit_requests(rcol, shell_rcol)
        for index, attack in enumerate(attacks):
            power, element, part, gauge = (attack[key] for key in ("_BaseDamage", "_SubRate", "_BreakRate", "_SpecialPoint"))
            template = 110 if index in (7, 8, 9, 10) else 124
            row = rows[16 + template * 56:16 + (template + 1) * 56]
            struct.pack_into("<I", row, 4, power)
            struct.pack_into("<ffI", row, 40, element, part, power)
            row[0x26] = gauge
            rows.extend(row)
        # PlayerUserDataLongSword.KabutowariParamLv2/Lv3. Give each tier a
        # separate immutable row so overlapping hits cannot alter each other.
        white = rows[16 + 135 * 56:16 + 136 * 56]
        shell_element, = struct.unpack_from("<f", white, 40)
        for element_rate in (1.1, 1.3):
            row = bytearray(white)
            struct.pack_into("<f", row, 40, shell_element * element_rate)
            rows.extend(row)
        add_combo_thrust_hit(rows, combo_thrust)
        add_air_spirit_hits(rows, air_spirit)
        add_jump_slash_hit(rows, jump_slash)
        replace(arc, entry, flags & 0xc0000000, rows)
        hit_data = True
    if not (hit_data and hit_shape):
        raise ValueError("Missing enhanced w07 hit or shape bank")
    return arc


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("patch_001", "enhanced_w07", "output"):
        cli.add_argument(name, type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--glide-only", action="store_true", help="Add MOT134 to an already built Rise w07")
    mode.add_argument("--serene-follow-only", action="store_true", help="Add Water Moon follow-ups to a built Rise w07")
    mode.add_argument("--tempered-thrust-only", action="store_true", help="Add Tempered thrust follow-ups to a built Rise w07")
    mode.add_argument("--drawn-run-only", action="store_true", help="Add drawn running starts and stop to a built Rise w07")
    mode.add_argument("--small-iai-fade-only", action="store_true", help="Add MOT305 to a built Rise w07")
    mode.add_argument("--iai-follow-only", action="store_true", help="Add MOT317 and MOT302 to a built Rise w07")
    mode.add_argument("--spirit-two-fade-only", action="store_true", help="Add MOT310 to a built Rise w07")
    mode.add_argument("--sacred-dividing-only", action="store_true", help="Add the Sacred Sheathe transition MOT344")
    mode.add_argument("--upper-first-only", action="store_true", help="Add the atk_105 spirit transition MOT314")
    mode.add_argument("--overhead-fade-only", action="store_true", help="Add the atk_101 fade transition MOT300")
    mode.add_argument("--spirit-upper-only", action="store_true", help="Add the atk_105_1 follow-up clips")
    mode.add_argument("--draw-double-follow-only", action="store_true", help="Add the atk_125 follow-up clips")
    mode.add_argument("--spirit-one-thrust-only", action="store_true", help="Add MOT306 to a built Rise w07")
    mode.add_argument("--evade-follow-only", action="store_true", help="Add MOT318 and MOT319 to a built Rise w07")
    mode.add_argument("--evade-gait-only", action="store_true", help="Add MOT14 and MOT15 to a built Rise w07")
    mode.add_argument("--drawn-small-step-only", action="store_true", help="Add the native terrain binding for MOT71")
    mode.add_argument("--moving-sheathe-only", action="store_true", help="Add Bank 100 MOT9 to a built Rise w07")
    mode.add_argument("--drawn-upper-steps-only", action="store_true", help="Add Bank 100 MOT72/73 to a built Rise w07")
    mode.add_argument("--drawn-evade-steps-only", action="store_true", help="Add Bank 100 MOT459–463 to a built Rise w07")
    mode.add_argument("--drawn-wind-recovery-only", action="store_true", help="Add Bank 100 MOT454 to a built Rise w07")
    mode.add_argument("--drawn-ledge-only", action="store_true", help="Add Bank 100 MOT74–79 to a built Rise w07")
    cli.add_argument("--gu-romfs", type=Path, default=DEFAULT_GU_ROMFS)
    args = cli.parse_args()
    if (args.drawn_small_step_only or args.moving_sheathe_only or args.drawn_upper_steps_only
        or args.drawn_evade_steps_only or args.drawn_wind_recovery_only or args.drawn_ledge_only):
        archive = bytearray(args.enhanced_w07.read_bytes())
        motions = read_silk_motions(args.patch_001)
        entry, flags, bank = read_member(archive)
        if args.drawn_upper_steps_only:
            bank = add_drawn_upper_steps(bank, motions, read_common_locomotion(args.gu_romfs))
        elif args.drawn_evade_steps_only:
            bank = add_drawn_evade_steps(bank, motions, read_common_locomotion(args.gu_romfs))
        elif args.drawn_wind_recovery_only:
            bank = add_drawn_wind_recovery(bank, motions, read_common_locomotion(args.gu_romfs, 1))
        elif args.drawn_ledge_only:
            bank = add_drawn_ledge(bank, motions)
        else:
            add_clip = add_drawn_small_step if args.drawn_small_step_only else add_moving_sheathe
            bank = add_clip(bank, motions)
        replace(archive, entry, flags, bank)
        args.output.write_bytes(archive)
    elif (args.glide_only or args.serene_follow_only or args.tempered_thrust_only
            or args.drawn_run_only or args.small_iai_fade_only or args.iai_follow_only
            or args.spirit_two_fade_only or args.spirit_upper_only or args.upper_first_only or args.overhead_fade_only
            or args.sacred_dividing_only or args.draw_double_follow_only
            or args.spirit_one_thrust_only or args.evade_follow_only or args.evade_gait_only):
        archive = bytearray(args.enhanced_w07.read_bytes())
        if args.glide_only:
            slots = (HELM_GLIDE,)
        elif args.tempered_thrust_only:
            slots = TEMPERED_THRUST_CLIPS
        elif args.drawn_run_only:
            slots = DRAWN_RUN_CLIPS
        elif args.small_iai_fade_only:
            slots = (SMALL_IAI_FADE,)
        elif args.iai_follow_only:
            slots = IAI_FOLLOW_CLIPS
        elif args.spirit_two_fade_only:
            slots = (SPIRIT_TWO_FADE,)
        elif args.spirit_upper_only:
            slots = SPIRIT_UPPER_CLIPS
        elif args.upper_first_only:
            slots = (UPPER_FIRST,)
        elif args.overhead_fade_only:
            slots = (OVERHEAD_FADE,)
        elif args.sacred_dividing_only:
            slots = (SACRED_DIVIDING_LINK,)
        elif args.draw_double_follow_only:
            slots = DRAW_DOUBLE_FOLLOW_CLIPS
        elif args.spirit_one_thrust_only:
            slots = (SPIRIT_ONE_THRUST,)
        elif args.evade_follow_only:
            slots = EVADE_FOLLOW_CLIPS
        elif args.evade_gait_only:
            slots = EVADE_GAIT_CLIPS
        else:
            slots = SERENE_FOLLOW_CLIPS
        append_silk_motions(archive, read_silk_motions(args.patch_001), slots)
        args.output.write_bytes(archive)
    else:
        args.output.write_bytes(import_silk(args.patch_001, args.enhanced_w07.read_bytes(), gu_romfs=args.gu_romfs))
