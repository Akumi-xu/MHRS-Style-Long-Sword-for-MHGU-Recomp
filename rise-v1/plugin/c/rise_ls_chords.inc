/* The gameplay pad is sampled before cJoyData is consumed by the hunter.
 * Delay a single X/A by the existing four-update chord grace, so the second
 * face can commit a scroll swap without first spending a Wirebug. */
enum { LS_PAD_ZL=0x400 };
static unsigned rise_natural_cast_ready(void *actor);
static unsigned rise_travel_start(void *actor,unsigned kind,float input_frame);
static unsigned rise_ledge_wirefall_input(void *actor);
extern void ml_ls_common_buffer_swap(void *actor);
static unsigned rise_travel_airborne(void *actor);
static unsigned rise_travel_attack_owned(void *actor);
static unsigned travel_air_input(void *actor,unsigned pressed,unsigned held);
static unsigned world_silk_request(void *actor,unsigned blue,unsigned face,float frame);
static struct {
    void *actor;
    unsigned area, mode, previous, single, binding;
    float elapsed,frame;
} rise_chord;

static unsigned rise_ls_wire_chords(void *actor,void *map,void *slot,unsigned raw)
{
    unsigned mode=rise_ls_control_mode;
    unsigned area=actor?byte(actor,AREA):0;
    unsigned ready=mode&&actor&&(int16_t)u16(actor,HP)>0&&!world_scroll_menu_open()&&
        !(raw&SCROLL_PAD_MENU);
    if(mode==1&&ml_ls_item_weapon_sample(0))raw|=LS_PAD_VIRTUAL_WEAPON;
    if(!ready||rise_chord.actor!=actor||rise_chord.area!=area||rise_chord.mode!=mode){
        rise_chord.actor=ready?actor:0;
        rise_chord.area=area;
        rise_chord.mode=mode;
        rise_chord.single=0;
        rise_chord.previous=raw;
        rise_ls_blocked_faces=0;
        if(!ready)return 0;
    }
    unsigned faces=raw&SCROLL_PAD_FACE;
    unsigned fresh=faces&~rise_chord.previous;
    unsigned available=faces&~rise_ls_blocked_faces;
    rise_ls_blocked_faces&=raw;
    unsigned wire=(raw&LS_PAD_ZL)!=0;
    unsigned new_buttons=raw&~rise_chord.previous;
    if(!wire && new_buttons)rise_ls_blocked_faces|=travel_air_input(actor,new_buttons,raw);
    if(wire&&(new_buttons&SCROLL_PAD_B)){
        if(u16(actor,STATE)==64){
            rise_ls_blocked_faces|=SCROLL_PAD_B;
            rise_travel_start(actor,3,real(actor,FRAME));
        }else if(rise_ledge_wirefall_input(actor))rise_ls_blocked_faces|=SCROLL_PAD_B;
    }
    const unsigned aim_key=mode==1?0x800u|LS_PAD_VIRTUAL_WEAPON:0x800u;
    if(wire&&(new_buttons&aim_key)&&!(byte(actor,DRAWN)&1)){
        rise_ls_blocked_faces|=raw&aim_key;
        rise_travel_start(actor,2,real(actor,FRAME));
    }
    if(wire&&fresh&&available)
        rise_ls_blocked_faces|=faces;
    if(rise_chord.single){
        float step=real(actor,0x1c);
        rise_chord.elapsed+=step>0&&step<60?step:1;
    }
    if(wire&&fresh&&available&&faces!=SCROLL_PAD_FACE&&rise_natural_cast_ready(actor)){
        /* These commands open at F0, and natural fall has no scroll swap. */
        rise_chord.single=0;
        rise_travel_start(actor,faces==SCROLL_PAD_X?0:1,real(actor,FRAME));
    }else if(wire&&fresh&&faces==SCROLL_PAD_FACE&&
       (fresh==SCROLL_PAD_FACE || (rise_chord.single && rise_chord.elapsed<=WORLD_CHORD_GRACE+.01f))){
        unsigned context=world_scroll_chord_window(actor);
        if(context)world_scroll_accept_chord(actor,context);
        else ml_ls_common_buffer_swap(actor);
        rise_chord.single=0;
    }else if(wire&&fresh&&!rise_chord.single&&available&&faces!=SCROLL_PAD_FACE){
        rise_chord.single=fresh;
        rise_chord.binding=bind_generation;
        rise_chord.elapsed=0;
        rise_chord.frame=real(actor,FRAME);
    }
    if(rise_chord.single&&(!wire||!(faces&rise_chord.single)||rise_chord.elapsed>=WORLD_CHORD_GRACE-.01f)){
        if(rise_chord.binding==bind_generation){
            unsigned face=rise_chord.single==SCROLL_PAD_X?ML_X:ML_A;
            if(byte(actor,DRAWN)&1)world_silk_request(actor,world_scroll.blue,face,rise_chord.frame);
            else rise_travel_start(actor,face==ML_X?0:1,rise_chord.frame);
        }
        rise_chord.single=0;
    }
    rise_chord.previous=raw;
    /* Keep L and the d-pad available to GU's item selector. */
    world_scroll.previous=raw;
    world_scroll.owned=world_scroll.chord_owned=world_scroll.chord.face=0;
    world_scroll.replay_face=world_scroll.replay_l=0;
    world_scroll.chord_mask=(rise_ls_blocked_faces&SCROLL_PAD_X?0x20u:0u)|
        (rise_ls_blocked_faces&SCROLL_PAD_A?0x100u:0u)|(rise_ls_blocked_faces&SCROLL_PAD_B?0x80u:0u)|
        (rise_ls_blocked_faces&0x800u?0x800u:0u);
    if(rise_ls_blocked_faces){
        world_scroll_consume_faces(map,slot,rise_ls_blocked_faces);
        world_scroll_filter_buttons((void *)((uptr)map+0x58),world_scroll.chord_mask);
    }
    return 1;
}

