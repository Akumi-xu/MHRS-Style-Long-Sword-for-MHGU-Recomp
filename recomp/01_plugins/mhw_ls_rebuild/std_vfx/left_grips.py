"""Select the main sword socket in the standard edition without changing shared animations."""
from pathlib import Path
import re

TRACKS = {159: 53, 134: 31, 135: 27}
LINKS = {338: (219, 21), 339: (220, 17), 352: (222, 20), 353: (223, 20)}
DATA = Path(__file__).with_suffix(".inc")


def stage_grips(source, dest):
    header, table = source.read_text(encoding="ascii").split("static const float rise_silk_grip[][7]={\n")
    rows = table.splitlines()
    clips = {int(s): (int(n), int(offset)) for s, n, offset in re.findall(
        r"\{(\d+),(\d+),(\d+)\}", header.split("rise_silk_hands[]={")[1].split("};")[0])}
    blocks = re.split(r"/\* MOT(\d+) slot (\d+) \*/\n", DATA.read_text(encoding="ascii"))
    links = []
    seen = set()
    assert rows.pop() == "};"
    for mid, slot, track in zip(blocks[1::3], blocks[2::3], blocks[3::3]):
        slot = int(slot)
        if int(mid) in LINKS:
            assert LINKS[int(mid)] == (slot, len(track.splitlines())) and slot not in seen
            links.append(f" {{{slot},{len(track.splitlines())},{len(rows)}}},")
            rows.extend(track.splitlines())
            seen.add(slot)
            continue
        count, start = clips[slot]
        assert TRACKS[int(mid)] == slot and len(track.splitlines()) == count and slot not in seen
        rows[start:start+count] = track.splitlines()
        seen.add(slot)
    assert seen == set(TRACKS.values()) | {slot for slot, _ in LINKS.values()}
    rows.append("};")
    marker = "static const MLAttachmentClip rise_link_hands[]={"
    assert header.count(marker) == 1
    header = header.replace(marker, marker + "\n" + "\n".join(links))
    test = " || ".join(f"slot=={slot}" for slot in sorted(TRACKS.values()))
    dest.write_text(header + "static const float rise_silk_grip[][7]={\n" + "\n".join(rows)
                    + f"\nstatic int std_left_grip(unsigned slot){{return {test};}}\n", encoding="ascii")


if __name__ == "__main__":
    # Rebuild the small local cache from the source motion bank.
    import sys
    sys.path.insert(0, str(DATA.parents[1] / "tools"))
    from build_rise_item_data import SILK_CLIPS, RISE_PAK, attachment_rows, read_silk_motions
    bank = read_silk_motions(RISE_PAK)
    with DATA.open("w", encoding="ascii") as output:
        extra = [(mid, slot, frames) for mid, (slot, frames) in LINKS.items()]
        for mid, slot, count in (*SILK_CLIPS, *extra):
            if mid in TRACKS or mid in LINKS:
                assert TRACKS.get(mid, slot) == slot
                print(f"/* MOT{mid} slot {slot} */", file=output)
                for row in attachment_rows(bank, mid, count):
                    print(" {" + ",".join(f"{x:.9e}f" for x in row[7:]) + "},", file=output)
