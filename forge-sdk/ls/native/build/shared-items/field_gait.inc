/* ls-flow-v2 */
/* CommonTree 50:1–7. GU still reads commands, steers and settles stamina
 * and collision. Its motion-bind inputs select the equivalent Rise clips. */
enum {
    FIELD_WALK_ACTION, FIELD_RUN_ACTION, FIELD_DASH_ACTION, FIELD_STOP_ACTION,
    FIELD_BACKWARD_ACTION = 4, FIELD_LIGHT_WALK_ACTION = 9, FIELD_TIRED_ACTION = 11, FIELD_GU_ESCAPE_ACTION = 13,
    FIELD_STICK_MIN = 50, FIELD_STICK_RUN = 110,
    FIELD_RUN_START = 362, FIELD_RUN_START_RIGHT, FIELD_RUN_LOOP, FIELD_DASH_LOOP, FIELD_WALK_LOOP,
    FIELD_RUN_STOP, FIELD_DASH_STOP_RIGHT, FIELD_DASH_STOP_LEFT, FIELD_WALK_STOP_LEFT, FIELD_WALK_STOP_RIGHT,
    FIELD_WALK_START, FIELD_WALK_START_RIGHT, FIELD_BRAKE_RIGHT, FIELD_BRAKE_LEFT,
    FIELD_DIRECTION_START, FIELD_DIRECTION_END = FIELD_DIRECTION_START + 16,
    FIELD_TIRED_LOOP = 394, FIELD_ESCAPE_LOOP = 395, RISE_RUN_STAMINA_LIMIT = 150,
};

static struct {
    Word actor, entering;
    unsigned source, alias, entry_action, entry_blend;
    bool sheathe_entry,reversing;
    LsPivot pivot;
    LsDashPivot dash;
    bool idle_start;
    float idle_first;
    const struct RootTurnTrack *turn;
    uint16_t origin;
    float entry_frame, stride_frame, turn_remainder;
    int start_angle;
    bool continuous_start;
    float start_root_frame, start_first;
    Word carry_step_actor;
    float carry_step[2];
    uint16_t carry_heading;
} field_gait;
static bool field_escape_ready;

static const unsigned field_forward_starts[] = {
    FIELD_RUN_START, FIELD_RUN_START_RIGHT, FIELD_WALK_START, FIELD_WALK_START_RIGHT,
};
static bool field_start_blend_ready(Word actor, unsigned family);
static bool capture_field_gait_step(Word actor, float end, float rate);

static bool field_walking_action(unsigned action)
{
    return action == FIELD_WALK_ACTION || action == FIELD_LIGHT_WALK_ACTION;
}

static void request_scroll_field_gait(Word actor)
{
    /* Sunbreak nodes 2933/2941 select a run or walk start directly at F70. */
    unsigned stick = FIELD(uint16_t, actor, STICK_MAGNITUDE);
    unsigned action = stick >= FIELD_STICK_RUN ? FIELD_RUN_ACTION : FIELD_WALK_ACTION;
    request_action(actor, 2, action);
}

static bool field_clip_matches(Word actor)
{
    return actor && actor == field_gait.actor &&
        FIELD(uint16_t, actor, MAIN_MOTION) == 0x500 + field_gait.alias &&
        extended_source[field_gait.alias] == field_gait.source;
}

static bool field_gait_bound(Word actor)
{
    if (!field_clip_matches(actor) || FIELD(uint16_t, actor, ACTION_GROUP) != 2) return false;
    unsigned action = FIELD(uint16_t, actor, ACTION_NO);
    return action <= FIELD_STOP_ACTION || action == FIELD_LIGHT_WALK_ACTION || action == FIELD_TIRED_ACTION;
}

static bool field_tired_bound(Word actor)
{
    return field_gait_bound(actor) && field_gait.source == FIELD_TIRED_LOOP;
}

static bool field_dash_loop(unsigned source)
{
    return source == FIELD_DASH_LOOP || source == FIELD_ESCAPE_LOOP;
}

static bool field_has_escape_motion(Word actor)
{
    const unsigned source = FIELD_ESCAPE_LOOP;
    return field_escape_ready && contains_motion_set(actor, &source, 1);
}

static unsigned field_start_family(unsigned source)
{
    if (source >= FIELD_DIRECTION_START && source < FIELD_DIRECTION_END)
        return (source - FIELD_DIRECTION_START) / 4;
    for (unsigned i = 0; i < sizeof(field_forward_starts) / sizeof(*field_forward_starts); ++i)
        if (field_forward_starts[i] == source) return i;
    return 4;
}

static unsigned field_input_family(uint16_t angle, bool walking)
{
    /* The source checks walk-right first, and tests run-left before
       run-right and backward. The bounds of each check are inclusive. */
    if (walking) return angle == 0 || angle >= 32768 ? 3 : 2;
    return angle > 32768 && angle <= 57344 ? 1 : 0;
}

static int field_leaf_angle(uint16_t angle, unsigned family)
{
    if (family & 1) return angle ? (int)angle - 65536 : 0;
    return angle <= 32768 ? angle : 0;
}

static unsigned field_direction_start(Word actor, bool walking)
{
    int angle = (int16_t)(input_heading(actor) - FIELD(uint16_t, actor, HEADING));
    unsigned distance = angle < 0 ? -angle : angle;
    unsigned family = field_input_family((uint16_t)angle, walking);
    if (field_start_blend_ready(actor, family)) return field_forward_starts[family];
    unsigned direction = (distance + 4096) / 8192;
    family = (walking ? 2u : 0u) + (angle < 0 && (walking || direction));
    return direction ? FIELD_DIRECTION_START + 4 * family + direction - 1 : field_forward_starts[family];
}

static bool field_stopping(unsigned source)
{
    return source>=FIELD_RUN_STOP && source<=FIELD_WALK_STOP_RIGHT;
}

static bool field_braking(unsigned source)
{
    return source == FIELD_BRAKE_LEFT || source == FIELD_BRAKE_RIGHT;
}

static bool field_gait_loop(unsigned source)
{
    return source == FIELD_RUN_LOOP || field_dash_loop(source) || source == FIELD_WALK_LOOP;
}

static bool field_run_loop_bound(Word actor)
{
    return field_gait_bound(actor) && (is_action(actor, 2, FIELD_RUN_ACTION) || is_action(actor, 2, FIELD_DASH_ACTION)) &&
        (field_gait.source == FIELD_RUN_LOOP || field_dash_loop(field_gait.source));
}

static bool field_allow_light_walk(Word actor)
{
    if (!field_run_loop_bound(actor) || FIELD(uint8_t, actor, PHYSICS_MODE) || !combat_active(actor))
        return true;
    unsigned stick = FIELD(uint16_t, actor, STICK_MAGNITUDE);
    if (stick < FIELD_STICK_MIN || stick >= FIELD_STICK_RUN) return false;
    float frame = FIELD(float, actor, MAIN_FRAME), previous = field_gait.stride_frame;
    return frame == 0.f || frame < previous || (previous < 26.f && frame >= 26.f);
}

static void enter_field_gait(Word actor, unsigned action, float first, unsigned blend)
{
    field_gait.carry_step_actor = 0;
    field_gait.sheathe_entry = false;
    request_action(actor, 2, action);
    if (is_action(actor, 2, action)) {
        field_gait.entering = actor;
        field_gait.entry_action = action;
        field_gait.entry_blend = blend;
        field_gait.entry_frame = first;
    }
}

static void bind_field_gait(Word actor, Word *motion, Word *flags, float *blend, float *start, float *rate)
{
    unsigned group = FIELD(uint16_t, actor, ACTION_GROUP), action = FIELD(uint16_t, actor, ACTION_NO);
    if (field_gait.entering == actor && (group != 2 || action != field_gait.entry_action)) {
        field_gait.entering = 0;
        field_gait.carry_step_actor = 0;
    }
    if (group != 2 || (action > FIELD_STOP_ACTION && action != FIELD_LIGHT_WALK_ACTION &&
            action != FIELD_TIRED_ACTION) ||
        FIELD(uint8_t, actor, PHYSICS_MODE) ||
        (FIELD(uint8_t, actor, DRAWN) & 1) || !combat_active(actor))
        return;

    unsigned previous = field_clip_matches(actor) ? field_gait.source : 0;
    unsigned previous_family = field_start_family(previous);
    unsigned source = 0, mix = 10;
    float first = 0.f, frame = FIELD(float, actor, MAIN_FRAME);
    bool skip_start = false, sheathe_stride = false;
    if (action == FIELD_TIRED_ACTION && *motion == 39 &&
        (field_dash_loop(previous) || field_start_family(previous) < 2)) {
        source = FIELD_TIRED_LOOP;
        first = field_dash_loop(previous) ? 2.f * frame : 0.f;
        mix = 10;
    } else if ((action == FIELD_WALK_ACTION && *motion == 3002) ||
        (action == FIELD_LIGHT_WALK_ACTION && *motion == 49)) {
        if (field_gait.entering == actor && field_gait.entry_action == action) {
            field_gait.entering = 0;
            source = FIELD_WALK_LOOP;
            first = field_gait.entry_frame;
            mix = field_gait.entry_blend;
        } else if (previous == FIELD_RUN_LOOP || field_dash_loop(previous)) {
            source = frame >= 26.f ? FIELD_BRAKE_RIGHT : FIELD_BRAKE_LEFT;
            mix = 20;
        } else if (previous == FIELD_WALK_LOOP) {
            source = FIELD_WALK_LOOP;
            first = frame;
        } else source = field_direction_start(actor, true);
    } else if ((action == FIELD_RUN_ACTION || action == FIELD_DASH_ACTION) && (*motion == 3 || *motion == 4)) {
        source = action == FIELD_DASH_ACTION ? FIELD_DASH_LOOP : FIELD_RUN_LOOP;
        if (field_gait.entering == actor && field_gait.entry_action == action) {
            field_gait.entering = 0;
            first = field_gait.entry_frame;
            mix = field_gait.entry_blend;
            sheathe_stride = field_gait.sheathe_entry;
            skip_start = true;
        } else if (field_gait_loop(previous)) {
            first = previous == FIELD_WALK_LOOP ? frame * (51.f / 71.f) : frame;
            skip_start = true;
        } else if (field_braking(previous)) {
            /* The Run and Dash exits on Field 82/83 both enter the loop at F0. */
            skip_start = true;
#ifdef RISE_LS_ITEMS
        } else if (action == FIELD_DASH_ACTION && previous_family >= 4 &&
                   FIELD(uint16_t, actor, STICK_MAGNITUDE) >= FIELD_STICK_RUN) {
            int angle = (int16_t)(input_heading(actor) - FIELD(uint16_t, actor, HEADING));
            if (angle > -8192 && angle < 8192) {
                mix = 8;
                skip_start = true;
            } else if (*motion == 3) {
                source = field_direction_start(actor, false);
            }
#endif
        } else if (*motion == 4) {
            bool right_start = previous_family < 4 && (previous_family & 1);
            bool walk_to_dash = previous_family >= 2 && action == FIELD_DASH_ACTION;
            first = right_start && !walk_to_dash ? 0.f : 26.f;
            mix = 20;
        } else {
            bool light_dash_start = action == FIELD_DASH_ACTION &&
                FIELD(uint16_t, actor, STICK_MAGNITUDE) < FIELD_STICK_RUN;
            source = field_direction_start(actor, light_dash_start);
#ifdef RISE_LS_ITEMS
            if (action == FIELD_DASH_ACTION && previous_family < 4 && frame >= 8.f) {
                source = FIELD_DASH_LOOP;
                first = previous_family & 1 ? 26.f : 0.f;
                mix = 8;
                skip_start = true;
            } else
#endif
            if (previous_family < 4) {
                source = previous;
                first = frame;
                mix = 0;
            }
        }
    } else if (action == FIELD_STOP_ACTION && *motion == 30) {
        if (field_gait.entering == actor && field_gait.entry_action == action) {
            field_gait.entering = 0;
            source = FIELD_RUN_STOP;
            first = field_gait.entry_frame;
            mix = field_gait.entry_blend;
        } else if (field_dash_loop(previous)) source = frame >= 26.f ? FIELD_DASH_STOP_RIGHT : FIELD_DASH_STOP_LEFT;
        else if (previous == FIELD_TIRED_LOOP) source = FIELD_RUN_STOP;
        else if (previous == FIELD_WALK_LOOP || (previous_family >= 2 && previous_family < 4))
            source = frame >= 36.f ? FIELD_WALK_STOP_RIGHT : FIELD_WALK_STOP_LEFT;
        else if (field_braking(previous))
            source = previous == FIELD_BRAKE_RIGHT ? FIELD_WALK_STOP_RIGHT : FIELD_WALK_STOP_LEFT;
        else if (previous) source = FIELD_RUN_STOP;
    }
    if (!source || !contains_motion_set(actor, &source, 1)) return;
    unsigned alias = private_motion_slot(actor, source);
    unsigned old_clip = FIELD(uint16_t, actor, MAIN_MOTION);
    field_gait.idle_start = (field_stopping(previous) ||
        (!previous && (old_clip==1 || old_clip==63 || old_clip==65))) &&
        (action<=FIELD_DASH_ACTION || action==FIELD_LIGHT_WALK_ACTION) &&
        (field_start_family(source)<4 || field_gait_loop(source));
    if (field_gait.idle_start) {
        /* Skip the near-stationary lead-in only for fresh directional starts. */
        if (first==0.f && field_start_family(source)<4) first=5.f;
        /* Native weapon-off cleanup can briefly publish idle. A moving
           sheathe already supplied its own stride phase and blend. */
        if (mix>6 && !sheathe_stride) mix=6;
    }
    field_gait.idle_first=first;
    field_gait.dash=(LsDashPivot){0};
    field_gait.pivot.age=0.f;
    field_gait.actor = actor;
    field_gait.source = source;
    field_gait.alias = alias;
    field_gait.turn = find_root_turn(source);
    if (source != previous) {
        field_gait.reversing=false;
        uint16_t origin = FIELD(uint16_t, actor, HEADING);
        field_gait.origin = origin;
        field_gait.start_angle = (int16_t)(input_heading(actor) - origin);
        unsigned family = field_start_family(source);
        field_gait.continuous_start = false;
        if (family < 4 && source == field_forward_starts[family] && field_start_blend_ready(actor, family)) {
            field_gait.start_angle = field_leaf_angle((uint16_t)field_gait.start_angle, family);
            field_gait.continuous_start = field_gait.start_angle != 0;
            field_gait.start_root_frame = field_gait.start_first = first;
        }
        if (field_gait.turn)
            field_gait.turn_remainder = field_gait.start_angle -
                root_turn_at(field_gait.turn, field_gait.turn->last);
    }
    field_gait.stride_frame = first;
    if (skip_start) FIELD(uint8_t, actor, 5) = 2;
    *motion = 5000 + alias;
    *flags = (*flags & ~0x81u) | (mix ? 0x81u : 0u);
    *blend = mix ? (float)(mix - 2) : 0.f;
    *start = first;
    *rate = 1.f;
}

static void play_field_walk_loop(Word actor, float first, unsigned blend)
{
    unsigned source = FIELD_WALK_LOOP;
    if (!contains_motion_set(actor, &source, 1)) return;
    unsigned alias = private_motion_slot(actor, source);
    if (play_blade_motion_blended(actor, alias, first, 1.f, blend)) {
        field_gait.alias = alias;
        field_gait.source = source;
        field_gait.turn = 0;
        field_gait.continuous_start = false;
        field_gait.stride_frame = first;
    }
}

static float field_loop_rate(Word actor);
static bool field_can_escape_dash(Word actor);

static void select_field_dash_clip(Word actor)
{
    if (!is_action(actor, 2, FIELD_DASH_ACTION) || !field_dash_loop(field_gait.source) ||
        !field_has_escape_motion(actor)) return;
    if (field_gait.source == FIELD_DASH_LOOP && !field_sprint_held()) return;
    unsigned source = field_can_escape_dash(actor) ? FIELD_ESCAPE_LOOP : FIELD_DASH_LOOP;
    if (source == field_gait.source) return;
    float frame = FIELD(float, actor, MAIN_FRAME);
    bool carry = capture_field_gait_step(actor, 51.f, FIELD(float, actor, 0x14b4));
    unsigned alias = private_motion_slot(actor, source);
    if (play_blade_motion_blended(actor, alias, frame, 1.f, 10)) {
        field_gait.alias = alias;
        field_gait.source = source;
        field_gait.continuous_start = false;
        if (carry) field_gait.carry_step_actor = actor;
    }
}

static void set_field_gait_rate(Word actor, float pace)
{
    float speed = field_loop_rate(actor)*pace;
#ifdef RISE_LS_ITEMS
    if (field_start_family(field_gait.source) < 4) {
        bool run = !field_walking_action(FIELD(uint16_t,actor,ACTION_NO)) &&
            FIELD(uint16_t,actor,STICK_MAGNITUDE) >= FIELD_STICK_RUN;
        speed *= run ? 1.5f : 1.25f;
    }
#endif
    set_main_motion_rate(actor, speed);
    FIELD(float, actor, 0x14b4) = speed;
}

extern unsigned ml_ls_wire_chord_pending(Word actor);

static Word update_ground_movement(Word actor, Word b, Word c, Word d)
{
    if (FIELD(uint8_t, actor, DRAWN) & 1) return update_drawn_walk(actor, b, c, d);
    if (FIELD(uint8_t, actor, PHYSICS_MODE) || !combat_active(actor))
        return original_movement(actor, b, c, d);

    /* The first native tick initializes the command table and can drop
       a fresh B between the last landing update and the first loop. */
    if (field_gait.entering==actor && leaving_wire_landing_for_gait(actor) &&
        ls_gait_input(actor) && FIELD(float,actor,ROLL_STAMINA)>=RISE_RUN_STAMINA_LIMIT &&
        (FIELD(uint16_t,actor,HUNTER_PRESSED)&BUTTON_B)) {
        request_rise_roll(actor,input_heading(actor));
        if (is_action(actor,1,6)) return 0;
    }

    /* The native dash delay can outlast a short tap. Switch only bound
       clips before GU updates its command table, without clearing timers. */
    bool guide=false;
    if (field_gait_bound(actor) && FIELD(uint8_t,actor,5) && ls_gait_free(actor) &&
        !ml_ls_wire_chord_pending(actor)) {
        unsigned stick = FIELD(uint16_t,actor,STICK_MAGNITUDE);
        unsigned source = field_gait.source;
        if (is_action(actor,2,FIELD_STOP_ACTION)) {
            if (field_stopping(source) && stick >= FIELD_STICK_MIN) {
                bool sprint = field_sprint_held() && FIELD(float,actor,ROLL_STAMINA)>RISE_RUN_STAMINA_LIMIT;
                request_action(actor,2,sprint ? FIELD_DASH_ACTION :
                    stick >= FIELD_STICK_RUN ? FIELD_RUN_ACTION : FIELD_LIGHT_WALK_ACTION);
            }
        } else if (field_start_family(source)<4 || field_gait_loop(source)) {
            if (stick < FIELD_STICK_MIN) request_action(actor,2,FIELD_STOP_ACTION);
            else if (field_gait_loop(source) || (!field_gait.continuous_start && !field_gait.turn))
                guide=ls_gait_input(actor);
        }
    }

    if (field_tired_bound(actor)) {
        if (FIELD(uint16_t, actor, STICK_MAGNITUDE) < FIELD_STICK_MIN)
            request_action(actor, 2, FIELD_STOP_ACTION);
        else if (!field_sprint_held() || FIELD(float, actor, ROLL_STAMINA) > RISE_RUN_STAMINA_LIMIT)
            enter_field_gait(actor, FIELD_RUN_ACTION, FIELD(float, actor, MAIN_FRAME) * .5f, 10);
    }

    if (field_gait_bound(actor) && field_walking_action(FIELD(uint16_t, actor, ACTION_NO)) &&
        (field_gait.source == FIELD_WALK_LOOP || field_braking(field_gait.source)) &&
        FIELD(uint16_t, actor, STICK_MAGNITUDE) < FIELD_STICK_MIN)
        request_action(actor, 2, FIELD_STOP_ACTION);

    /* The native full-speed walk updater only has a neutral exit.
       Wait for the source step boundary before changing to the native light carrier. */
    if (field_run_loop_bound(actor) && FIELD(float, actor, 0x24e4) <= 0.f && field_allow_light_walk(actor)) {
        if (!field_sprint_held())
            request_action(actor, 2, FIELD_LIGHT_WALK_ACTION);
    }

    unsigned previous_source=field_gait.source;
    uint16_t old=FIELD(uint16_t,actor,HEADING);
    uint16_t aim=guide?input_heading(actor):old;
    Word result = original_movement(actor, b, c, d);
    if (!field_gait_bound(actor)) return result;
    if(guide&&field_gait.source==previous_source&&!FIELD(uint8_t,actor,PHYSICS_MODE)&&
       !(FIELD(uint8_t,actor,DRAWN)&1)&&!field_gait.turn&&!field_gait.continuous_start){
        bool loop=field_gait_loop(previous_source);
        int remaining=(int16_t)(aim-old);
        if(loop&&ls_flow_reverse(old,aim))field_gait.reversing=true;
        if(remaining>=-2086&&remaining<=2086)field_gait.reversing=false;
        /* Cmd15 goes through a pivot in the field graph. The current LS
           resource bank shares the running clip. Use the quicker pivot
           turn until the forward sector, then return to AngleSpeed 0. */
        float rate=loop?(field_gait.reversing?.20f:.09f):.20f;
        face_heading(actor,old+ls_flow_turn(old,aim,FIELD(float,actor,0x1c),rate));
    }
    /* GU may have queued another action while the outgoing clip is still
       visible. Never advance that clip or write its phase into the new action. */
    unsigned phase=FIELD(uint8_t,actor,5);
    if (!phase || (FIELD(uint8_t,actor,DRAWN)&1) || FIELD(uint8_t,actor,PHYSICS_MODE))
        return result;
    unsigned action=FIELD(uint16_t,actor,ACTION_NO);
    if (action==FIELD_STOP_ACTION) {
        /* The native stop waits for a non-looping clip to finish. A stale
           running loop cannot signal completion. Rebuild the idle command table. */
        if (!field_stopping(field_gait.source) || phase!=1) {
            request_action(actor,1,0);
            return result;
        }
    } else if (field_run_loop_bound(actor) &&
               FIELD(uint16_t,actor,STICK_MAGNITUDE)<FIELD_STICK_MIN &&
               ls_gait_input(actor) && FIELD(float,actor,0x2798)<=0.f && FIELD(float,actor,0x24e4)<=0.f) {
        /* The native start delay expired and GU left the loop active on
           neutral. Use its normal stop instead of carrying stale root motion. */
        request_action(actor,2,FIELD_STOP_ACTION);
        return result;
    }
    select_field_dash_clip(actor);
    unsigned source = field_gait.source;
    unsigned family = field_start_family(source);
    float frame = FIELD(float, actor, MAIN_FRAME);
    field_gait.stride_frame = frame;
    bool walking = field_walking_action(FIELD(uint16_t, actor, ACTION_NO));
    if ((field_gait.continuous_start || field_gait.turn) && frame >= 0.f) {
        float duration = family >= 2 ? 34.f : 26.f;
        float weight = frame < duration ? frame / duration : 1.f;
        if (field_gait.continuous_start) {
            float first = field_gait.start_first;
            if (first == 5.f && frame < duration)
                weight = frame > first ? (frame-first)/(duration-first) : 0.f;
            if (FIELD(uint16_t,actor,STICK_MAGNITUDE)>=FIELD_STICK_MIN && ls_gait_input(actor))
                field_gait.origin += ls_turn_step(actor,field_gait.origin+field_gait.start_angle);
        }
        float angle = field_gait.continuous_start ? field_gait.start_angle * weight :
            root_turn_at(field_gait.turn, frame) + field_gait.turn_remainder * weight;
        face_heading(actor, field_gait.origin + (int)(angle < 0.f ? angle - .5f : angle + .5f));
    }
    if (walking && field_braking(source) && frame >= 93.f) {
        play_field_walk_loop(actor, source == FIELD_BRAKE_RIGHT ? 0.f : 36.f, 10);
    } else if (family >= 2 && family < 4 && frame >= (walking ? 40.f : 30.f)) {
        if (walking) {
            play_field_walk_loop(actor, family & 1 ? 0.f : 36.f, 20);
        } else {
            PlayMotion play = (PlayMotion)(uintptr_t)FIELD(Word, FIELD(Word, actor, 0), 0xc4);
            play(actor, 0, 4, 0, 0.f, 0.f, 1.f);
            FIELD(uint8_t, actor, 5) = 2;
        }
    }
    bool pivot_ok=guide && previous_source==FIELD_RUN_LOOP && source==FIELD_RUN_LOOP &&
        action==FIELD_RUN_ACTION && field_gait_bound(actor) && !field_gait.turn &&
        !field_gait.continuous_start && !field_gait.idle_start && !field_sprint_held() &&
        FIELD(uint16_t,actor,STICK_MAGNITUDE)>=FIELD_STICK_RUN &&
        FIELD(float,actor,0x1084)>=.999f && FIELD(float,actor,0x1084)<=1.001f;
    float pace=ls_pivot_rate(&field_gait.pivot,old,aim,FIELD(float,actor,0x1c),pivot_ok);
    bool dash_ok=guide && previous_source==FIELD_DASH_LOOP && source==FIELD_DASH_LOOP &&
        action==FIELD_DASH_ACTION && field_gait_bound(actor) && !field_gait.turn &&
        !field_gait.continuous_start && !field_gait.idle_start && field_sprint_held() &&
        FIELD(uint16_t,actor,STICK_MAGNITUDE)>=FIELD_STICK_RUN &&
        ls_dash_level(FIELD(float,actor,0x1084));
    ls_dash_tick(&field_gait.dash,old,aim,FIELD(float,actor,0x1c),dash_ok);
    set_field_gait_rate(actor,pace);
    return result;
}
