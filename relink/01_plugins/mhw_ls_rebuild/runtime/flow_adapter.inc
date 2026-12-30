#include "flow_graph.h"
#include "flow_motion.h"
#include "flow_recovery.h"
/* GU 1.4.0 owns the actual timers, skill checks, flags and blast event.
 * The wire caller is in the private LS copy of wiredash.inc. */
void ml_ls_native_cleanse(u32 actor,unsigned step)
{
    void *a=(void *)(uptr)actor;
    if(!main_base || !local_guild(a) || (int16_t)u16(a,HP)<=0)return;
    const u32 *entry=(const u32 *)(main_base+0x2a645c);
    if(entry[0]!=0xe92d4830u || entry[1]!=0xed2d8b02u)return;
    ((void (*)(void *,unsigned))(main_base+0x2a645c))(a,step);
}

static u32 ls_water_query(void *a,u32 query,u32 c,u32 d)
{
    if(ls_wet_roll(a,query))return 1;
    return ((NativeCall)(main_base+0x2697c8))(a,query,c,d);
}

/* Patch only W07, leaving foreign slots and GU's common functions alone. */
static unsigned ls_install_water_query(volatile uptr *vt)
{
    volatile uptr *slot=vt+0x5b0/4;
    if(*slot!=main_base+0x2697c8){
        log_event("ls_wet_slot_skipped",*slot,0,0,0);
        return 1;
    }
    if(patch_count>=sizeof(patches)/sizeof(*patches))return 0;
    uptr target=(uptr)ls_water_query;
    PublicPatch *patch=patches+patch_count++;
    *patch=forge_patch_create((void *)slot,&target,4,0);
    if(patch->address)forge_patch_enable(patch);
    return patch->enabled && *slot==target;
}

/* Stow and scroll requests run before the regular command VM. */
static unsigned ls_input_blocked(void)
{
    if(!pad_valid||world_scroll_menu_open()||forge_graphics_isMenuOpen())return 1;
    const void *slot=rise_ls_control_mode?rise_ls_pad_slot():0;
    return slot&&(word(slot,0x1d0)&SCROLL_PAD_L);
}
static unsigned flow_idle(void *a);
static void flow_reaction_poll(void *a,unsigned raw)
{
    static LsRecovery r;
    unsigned owner=(u32)(uptr)a;
    if(!a||!pad_valid||!rise_ls_control_mode||world.actor!=owner||world.epoch!=byte(a,AREA)||
       (int16_t)u16(a,HP)<=0){r.actor=0;return;}
    unsigned group=u16(a,STATE),n=u16(a,ACTION),area=byte(a,AREA);
    if(group!=64&&!r.actor)return;
    unsigned drawn=byte(a,DRAWN)&1;
    unsigned same=r.actor==owner&&r.area==area&&r.drawn==drawn;
    float dt=real(a,0x1c);
    unsigned valid=dt>0&&dt<=6.f&&!(raw&(LS_PAD_ZL|SCROLL_PAD_MENU|SCROLL_PAD_L))&&
        !world_scroll_menu_open()&&!forge_graphics_isMenuOpen()&&!byte(a,0x31e0);
    if(group==64){
        /* Damage handlers aren't guaranteed to tick the weapon VM. Consume
         * old input here, including a held R that predated the impact. */
        world.keys=(WKeys){.actor=owner,.epoch=area,.sample=sample_sequence,.held=held};
        world.previous_held=world.consumed=held;
        world.rise_pending=world.rise_chord_first=world.sacred_follow_keys=0;
        world.queued=world.queued_mask=world.sacred_step_queued=0;
        unsigned motion=*(const uint16_t *)((uptr)a+MOTION),phase=byte(a,5);
        if((motion>>8)==5)motion=0x500+ml_ls_motion_source_slot(owner,motion);
        float frame=real(a,FRAME);
        if(!valid||!ls_flow_tail(n,motion,phase,byte(a,0x2505))||
           !ls_flow_history(n,u16(a,0x2508),u16(a,0x250c))){
            r.actor=0;return;
        }
        if(!same||r.action!=n||r.motion!=motion||r.phase!=phase||frame<.01f||
           frame<r.frame||sample_sequence-r.sample>1u)
            r=(LsRecovery){.actor=owner,.area=area,.drawn=drawn,.action=n,.motion=motion,
                           .phase=phase,.held=held,.sample=sample_sequence};
        else ls_flow_sample_tail(&r,held,dt,sample_sequence);
        r.frame=frame;
        return;
    }
    /* Never reissue a tail after an intervening stun, wirefall, forced
     * sheathe or another hit. GU must already have returned control. */
    ls_flow_handoff(&world,&r,held,sample_sequence,same&&valid&&flow_idle(a),u16(a,0x2508),u16(a,0x250c));
}
/* The GU command list may run before world_update on a carrier. Only mask
 * requests that the mapped node will decide, and only for a known hunter. */
extern unsigned ml_ls_roll_ready(u32);
extern void ml_ls_roll_walk(u32);
static unsigned flow_free(void *a)
{
    return pad_valid && rise_ls_control_mode && !byte(a,0x2505) &&
        !(word(a,AIR)&0x400) && (int16_t)u16(a,HP)>0 &&
        !world_scroll_menu_open()&&!forge_graphics_isMenuOpen()&&
        !ml_ls_wire_chord_pending(a);
}
static unsigned flow_idle(void *a)
{
    return !world.move&&u16(a,STATE)==1&&!u16(a,ACTION)&&u16(a,MOTION)==0x501&&
        (byte(a,DRAWN)&1)&&flow_free(a);
}
static struct {
    void *actor;
    unsigned epoch,action,slot,goal,sample;
    float entry;
} ls_steer;
static void ls_steer_step(void *a)
{
    if(ls_steer.actor!=a)return;
    if(world.move||ls_steer.epoch!=byte(a,AREA)||u16(a,STATE)!=16||
       u16(a,ACTION)!=ls_steer.action||!flow_free(a)){
        ls_steer.actor=0;return;
    }
    if(ls_steer.sample==sample_sequence)return;
    ls_steer.sample=sample_sequence;
    /* GU publishes the new action one update before the incoming
     * animation. Never steer against the outgoing pose or discard its
     * pending target until the exact native bind has been consumed. */
    if(world_silk_native.actor==a&&world_silk_native.area==ls_steer.epoch&&
       world_silk_native.slot==ls_steer.slot&&world_silk_native.from==u16(a,MOTION))return;
    unsigned physical=*(const uint16_t *)((uptr)a+MOTION);
    if(physical!=0x500+ls_steer.slot||real(a,FRAME)>ls_steer.entry+18.f){
        ls_steer.actor=0;return;
    }
    float dt=real(a,0x1c);
    if(!(dt>0.f&&dt<=4.f))return;
    int error=ml_heading_delta(ls_steer.goal,u16(a,HEADING));
    int cap=(int)(2086.f*dt);
    if(error>cap)error=cap;
    else if(error< -cap)error= -cap;
    else ls_steer.actor=0;
    unsigned next=(u16(a,HEADING)+error)&65535;
    put(a,HEADING,next);put(a,TARGET,next);
    if(world_loop_actor==(u32)(uptr)a)world_loop_facing=next;
}

/* Sheathed esc_front_cmn (5). Draw on its own X gate, not on
 * the later walk exit. GU still owns terrain, item and forced actions. */
static unsigned flow_roll(void *a,const MLObservation *b)
{
    static struct {void *actor;unsigned bind,epoch,held,pending,sample,yaw;} r;
    if(world.move||u16(a,STATE)!=1||u16(a,ACTION)!=6||!flow_free(a)||
       !ml_ls_roll_ready(b->actor)){
        r.actor=0;return 0;
    }
    if(r.actor!=a||r.bind!=b->bind_generation||r.epoch!=b->epoch)
        r=(typeof(r)){a,b->bind_generation,b->epoch,b->held,0,b->sample_sequence,b->heading};
    float f=b->animation_frame;
    unsigned edge=b->held&~r.held;
    if(r.sample!=b->sample_sequence){
        r.held=b->held;r.sample=b->sample_sequence;
        if(edge){
            unsigned draw=b->held==ML_X;
            unsigned spirit=(rise_ls_control_mode==1&&b->held==ML_R)||
                            (rise_ls_control_mode==2&&b->held==(ML_R|ML_X|ML_A));
            r.pending=0;
            if(draw&&f>=LS_ROLL_DRAW-LS_ROLL_DRAW_PRE)r.pending=ML_X;
            if(spirit&&f>=LS_ROLL_SPIRIT-LS_ROLL_SPIRIT_PRE)r.pending=ML_R;
            if(b->held==ML_B&&f>=40.f)r.pending=ML_B;
            r.yaw=b->magnitude>=50?b->input_heading:b->heading;
        }
    }
    unsigned key=r.pending;
    unsigned yaw=b->magnitude>=50?b->input_heading:r.yaw;
    if(key&&(key==ML_B?f>=52.f:f>=(key==ML_X?LS_ROLL_DRAW:LS_ROLL_SPIRIT))){
        r.pending=0;
        if(key==ML_B){
            if(real(a,0x13e0)<150.f)return 0;
            put(a,HEADING,yaw);put(a,TARGET,yaw);
            ++submitting;virtual_request(a,1,6,12);--submitting;
            return 1;
        }
        /* In 0:18 -> 100:302 the roll retains its final heading. The
         * new clip acquires the live lever over the next motion ticks. */
        unsigned from=b->heading;
        if(key==ML_X)yaw=b->magnitude>=50?b->input_heading:from;
        if(ml_ls_common_landing_draw(a,key==ML_R,key==ML_X?from:yaw)){
            if(key==ML_X&&yaw!=from&&(world.move==W_DRAW_DOUBLE||
               (world.move==W_SILK&&world.source==W_IAI_REDRAW))){
                world.turn_origin=from;world.heading=yaw;
                world.turn_delta=ml_heading_delta(yaw,from);
                world.turn_age=0;world.turn_duration=16.f;
            }
            r.actor=0;return 1;
        }
    }
    if(!r.pending&&!b->held&&b->magnitude>=50&&f>=(b->magnitude>=110?LS_ROLL_RUN:LS_ROLL_WALK)){
        ml_ls_roll_walk(b->actor);
        if(u16(a,STATE)==2){r.actor=0;return 1;}
    }
    return 0;
}
