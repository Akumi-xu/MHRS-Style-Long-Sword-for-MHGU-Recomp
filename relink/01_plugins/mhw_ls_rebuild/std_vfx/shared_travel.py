"""Use the same recovery windows and flight controls in the ordinary LS build and CB."""
import shutil


def install(here, c, patch):
    common = c.parents[1] / "shared-items"
    shared = here.parents[1] / "rise_shared_wire"
    for name in ("wire_rules.h", "wirefall_start.inc", "wirefall_flight.inc"):
        shutil.copy2(shared / name, common / name)

    def span(filename, first, after):
        text = (c / filename).read_text(encoding="utf8")
        start = text.index(first)
        return text[start:text.index(after, start)]

    dash = "../../shared-items/wiredash.inc"
    patch(dash, [
        ("wirefall_spirit_yaw;", "wirefall_weapon_yaw;"),
        (span(dash, "static bool start_wirefall(Word actor, bool ground, bool front_hit);",
              "static bool wire_landing_wire_window(Word actor)\n{"),
         '#include "wire_rules.h"\n#include "wirefall_start.inc"\n\n'),
        (span(dash, "static void update_wirefall_flight(", "static void leave_wire_landing("),
         '#include "wirefall_flight.inc"\n\n'),
        (span(dash, "#ifdef RISE_LS_ITEMS\n        /* ZL+B is read", "        /* MOT 130 has no command"),
         "        wirefall_cast_steer(actor, frame);\n"),
    ])
    chords = "rise_ls_chords.inc"
    patch(chords, [
        ("enum { LS_PAD_ZL=", '#include "../../shared-items/wire_rules.h"\nenum { LS_PAD_ZL='),
        ("    unsigned recovery_action, solo_zl;\n    float recovery_grace;",
         "    unsigned solo_zl;\n    struct RiseWireRequest recovery;"),
        ("    const unsigned recover=wire&&(raw&SCROLL_PAD_B)&&(new_buttons&(LS_PAD_ZL|SCROLL_PAD_B));",
         "    const unsigned recover=rise_recovery_edge(raw,new_buttons,LS_PAD_ZL|SCROLL_PAD_B);"),
        (span(chords, "        if(recover){", "        if(recover&&rise_ledge_wirefall_input"),
         """        if(rise_request_ready(&rise_chord.recovery,action,recover,real(actor,0x1c))){
            rise_ls_blocked_faces|=raw&SCROLL_PAD_B;
            rise_chord.single=0;
            claimed=rise_travel_start(actor,3,real(actor,FRAME));
            if(claimed)rise_chord.recovery.remaining=0.f;
        }
    }else{
        rise_chord.recovery.remaining=0.f;
"""),
        ("rise_chord.recovery_grace=0.f;", "rise_chord.recovery.remaining=0.f;"),
    ])
    patch("rise_item_runtime.inc", [
        ("unsigned ml_ls_common_travel_tick(Word actor)", """unsigned ml_ls_common_hanging(Word actor)
{
    return wiredash.phase == DASH_HANG && actor && dash_bound(actor);
}

unsigned ml_ls_common_travel_tick(Word actor)"""),
    ])
