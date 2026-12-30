"""Generate the common hunter motion samples and item-wheel atlas for the LS runtime."""
import argparse
import math
from pathlib import Path
from itertools import islice
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "01_plugins/rise_charge_blade"))
from build_draw_mounts import MHR_MOTION_FORMAT_CODEC, weapon_hold_properties, write_draw_mounts
from build_medicine_pose import write_medicine_pose
from build_motions import RISE_PAK, root_turn_angles, write_field_slope_data, write_root_turns, write_wire_wait_data
from build_scroll_hud import write_scroll_hud
from import_rise_sacred import attachment_rows
from import_rise_scroll import DIVIDING_BODY, DIVIDING_JOIN, DIVIDING_STARTS, FIRST_SLOT as DIVIDING_SLOT
from import_rise_silk import DRAWN_RUN_CLIPS, DRAWN_RUN_TURNS, EVADE_GAIT_CLIPS, SILK_CLIPS
from import_rise_silk import (
    DRAW_DOUBLE_FOLLOW_CLIPS, EVADE_FOLLOW_CLIPS, IAI_FOLLOW_CLIPS, OVERHEAD_FADE,
    SERENE_FOLLOW_CLIPS, SMALL_IAI_FADE, SPIRIT_ONE_THRUST, SPIRIT_TWO_FADE,
    SPIRIT_UPPER_CLIPS, TEMPERED_THRUST_CLIPS, UPPER_FIRST,
)
from import_rise_silk import evade_step_back_turn, read_silk_motions


# MOT317 follows a drawn Iai slash. Its separate re-draw peer MOT302 switches
# the main weapon from body to right F6 and left F26.
DRAWN_ATTACK_LINKS = (
    (OVERHEAD_FADE, SMALL_IAI_FADE, SPIRIT_TWO_FADE, SPIRIT_ONE_THRUST, UPPER_FIRST, IAI_FOLLOW_CLIPS[0])
    + TEMPERED_THRUST_CLIPS + SPIRIT_UPPER_CLIPS + DRAW_DOUBLE_FOLLOW_CLIPS
    + EVADE_FOLLOW_CLIPS + SERENE_FOLLOW_CLIPS
)


def drawn_grip_segments(motions):
    """Return (GU slot, [(source motion, first frame, frame count), ...])."""
    result = [(slot, [(mid, 0, frames)]) for mid, slot, frames in DRAWN_ATTACK_LINKS]
    # The two socket transforms diverge throughout Spirit Blade II and Spirit
    # Reckoning. Their right-hand sockets do not describe the equipped blade.
    for mid, slot in ((107, 39), (112, 46)):
        result.append((slot, [(mid, 0, int(motions.motions[mid]["frames"]) + 1)]))
    # Dividing Slash stitches the entire opener to MOT111 at F23, matching
    # import_rise_scroll.merge_attack. Stationary and stepping openers differ.
    tail = int(motions.motions[DIVIDING_BODY]["frames"]) - DIVIDING_JOIN
    for i, mid in enumerate(DIVIDING_STARTS):
        opener = int(motions.motions[mid]["frames"]) + 1
        result.append((DIVIDING_SLOT + i, [(mid, 0, opener), (DIVIDING_BODY, DIVIDING_JOIN + 1, tail)]))
    return result


def write_ls_root_turns(output):
    motions = read_silk_motions(RISE_PAK)
    turns = [(slot, root_turn_angles(motions, motion)) for motion, slot, _ in DRAWN_RUN_TURNS]
    # Key the rear recovery by Bank 100 motion so it can serve all four
    # carriers without colliding with Shield Axe slots in the shared table.
    turns.append((5462, evade_step_back_turn(motions)))
    write_root_turns(output, turns)

GENERATORS = {
    "medicine_pose_data.h": write_medicine_pose,
    "ls_scroll_hud_data.h": write_scroll_hud,
    "draw_mount_data.h": write_draw_mounts,
    "ls_drawn_root_turn_data.h": write_ls_root_turns,
    "field_slope_data.h": write_field_slope_data,
    "wire_wait_data.h": write_wire_wait_data,
}

def write_silk_hands(output):
    motions = read_silk_motions(RISE_PAK)
    # Helm Breaker branches from the toe hit at F30. Both clips use the
    # right wrist, so interpolate their local grips during the body blend.
    outgoing = list(attachment_rows(motions, 136, 31))[-1][:7]
    clips, poses = [], []
    for mid, slot, frames in SILK_CLIPS:
        if mid not in (109, 126, 127, 139, 140, 159, 160, 128, 130, 131, 132, 133, 134, 135, 136, 137, 138, 157, 158):
            continue
        clips.append(f" {{{slot},{frames},{len(poses)}}},")
        for frame, row in enumerate(attachment_rows(motions, mid, frames)):
            grip = row[:7]
            if mid == 133 and frame < 8:
                t = frame / 8
                sign = -1 if sum(a*b for a,b in zip(outgoing[3:], grip[3:])) < 0 else 1
                position = [a + t*(b-a) for a,b in zip(outgoing[:3], grip[:3])]
                rotation = [a + t*(sign*b-a) for a,b in zip(outgoing[3:], grip[3:])]
                norm = math.hypot(*rotation)
                grip = position + [value / norm for value in rotation]
            poses.append(" {" + ",".join(f"{v:.9e}f" for v in grip) + "},")
    sakura_left = []
    for mid, slot, frames in SILK_CLIPS:
        if mid not in (139, 140):
            continue
        sakura_left.append(f" {{{slot},{frames},{len(poses)}}},")
        for row in attachment_rows(motions, mid, frames):
            poses.append(" {" + ",".join(f"{v:.9e}f" for v in row[7:]) + "},")
    gait = []
    for mid, slot, frames in DRAWN_RUN_CLIPS + EVADE_GAIT_CLIPS:
        gait.append(f" {{{slot},{frames},{len(poses)}}},")
        for row in attachment_rows(motions, mid, frames):
            poses.append(" {" + ",".join(f"{v:.9e}f" for v in row[:7]) + "},")
    # Drawn attack links include entire animated hand tracks even when the
    # body clip contains no attack row. GU has no weapon mount for their slots.
    links = []
    document = MHR_MOTION_FORMAT_CODEC.parse(motions.data, label="plw_LongSword_100.motlist.528")
    holds = {slot.motion_id: weapon_hold_properties(slot.payload.value) for slot in document.slots if slot.payload}
    for slot, segments in drawn_grip_segments(motions):
        frames = sum(count for _, _, count in segments)
        links.append(f" {{{slot},{frames},{len(poses)}}},")
        for mid, start, count in segments:
            hold = holds[mid]
            if {int(k.value) for k in hold["left"].keys} != {2} or {int(k.value) for k in hold["right"].keys} != {1}:
                raise ValueError(f"MOT{mid} changes its main weapon hand inside a drawn attack")
            for row in islice(attachment_rows(motions, mid, start + count), start, None):
                poses.append(" {" + ",".join(f"{v:.9e}f" for v in row[7:]) + "},")
    # MOT155 turns the hunter inside the clip. GU idle and holster start in actor space.
    turn = root_turn_angles(motions, 155, starts_reversed=None)
    yaw = [str(round((v - turn[0]) * 65536 / math.tau)) for v in turn]
    output.write_text("\n".join(["static const int rise_iai_yaw[]={" + ",".join(yaw) + "};",
                                "static const MLAttachmentClip rise_silk_hands[]={", *clips,
                                "};", "static const MLAttachmentClip rise_gait_hands[]={", *gait,
                                "};", "static const MLAttachmentClip rise_link_hands[]={", *links,
                                "};", "static const MLAttachmentClip rise_sakura_left_hands[]={", *sakura_left,
                                "};", "static const float rise_silk_grip[][7]={", *poses, "};", ""]), encoding="ascii")

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dest", type=Path)
    cli.add_argument("--root-turns-only", action="store_true")
    cli.add_argument("--silk-hands-only", action="store_true")
    args = cli.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    if args.silk_hands_only:
        write_silk_hands(args.dest / "rise_silk_hands.h")
    elif args.root_turns_only:
        write_ls_root_turns(args.dest / "ls_drawn_root_turn_data.h")
    else:
        for name, generate in GENERATORS.items():
            generate(args.dest / name)
