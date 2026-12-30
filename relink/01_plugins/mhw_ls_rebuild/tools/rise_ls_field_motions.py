"""Fit confirmed Sunbreak field and airborne leaves onto the existing GU carriers."""
import re
import struct
from pathlib import Path

from import_rise_sheathe330 import convert


DRAWN_LEDGE_CLIPS = ((74, 282, 57), (75, 283, 101), (76, 284, 53),
                     (77, 285, 31), (78, 286, 47), (79, 287, 47))
# GU action 20 uses a native carrier with an existing equipped-weapon event track.
SPIRIT_DRAW = (126, 301, 0, 289, 43)


def field_rows(project):
    path = project / "research/source_v12_20261123/01_plugins/mhw_ls_rebuild/c/rise_ls_field_slots.inc"
    return [tuple(map(int, row)) for row in re.findall(
        r"^RISE_FIELD\(\w+,\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\)", path.read_text(), re.M)]


def low_landing_tail(keys):
    # GU no-gauge Spirit landing switches from the 33-frame short carrier
    # into Spirit I at F82. Both carriers sample the same Sunbreak pose at
    # that boundary. The existing GU starts at F4/F8 are preserved.
    if len(keys) != 91:
        raise ValueError("Expected 91 source samples for MOT119")
    return [keys[min(90, max(32, frame - 50))] for frame in range(143)]


def add_field_clips(motions, native, headers, clips, pairs, rows):
    for original, source, successor, slot, native_frames in rows:
        if headers[slot] or not headers[original] or struct.unpack_from("<I", native, headers[original]+8)[0] != native_frames:
            raise ValueError(f"Incompatible GU field carrier {original} -> {slot}")
        clip = convert(motions, source, fps=60)
        frames = native_frames
        if successor:
            tail = convert(motions, successor, fps=60)
            if (source, successor) == (123, 116):
                # GU's red carrier ends inside the tail. Bank 100 starts the
                # shared falling loop on the last pose of the opening clip.
                clip["loop"] = clip["frames"] - 1
                frames = clip["loop"] + tail["frames"]
            for start, end in zip(clip["tracks"], tail["tracks"], strict=True):
                if (start["bone"], start["usage"]) != (end["bone"], end["usage"]):
                    raise ValueError(f"Different layouts in air chain {source}/{successor}")
                extra = end["values"][1:]
                if start["usage"] == 4:
                    shift = [a-b for a,b in zip(start["values"][-1], end["values"][0])]
                    extra = [tuple(value+delta for value,delta in zip(key,shift)) for key in extra]
                start["values"].extend(extra)
        for track in clip["tracks"]:
            values = track["values"]
            if source == 119 and original == 104:
                values = low_landing_tail(values)
            if len(values) < frames:
                raise ValueError(f"Missing source frames for {source}/{successor}")
            values = values[:frames]
            if track["usage"] == 4:
                origin = values[0]
                values = [tuple(a-b for a,b in zip(key[:3],origin[:3]))+(key[3],) for key in values]
            track["values"] = values
        clip.update(index=len(clips), frames=frames, native_index=original)
        pairs.append((clip["index"],slot))
        clips.append(clip)


def field_hand_rows(motions, mid, frames, successor, sample):
    if mid == 119 and frames == 143:
        return low_landing_tail(list(sample(motions, mid, 91)))
    first = int(motions.motions[mid]["frames"]) + 1
    keys = list(sample(motions, mid, min(frames, first)))
    if frames > first:
        if not successor:
            raise ValueError(f"Unknown hand continuation for {mid}")
        keys.extend(list(sample(motions, successor, frames - first + 1))[1:])
    return keys
