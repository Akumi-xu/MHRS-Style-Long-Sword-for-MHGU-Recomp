/* Long Sword source graph. Only one command or automatic exit may win
 * a sample. The carrier continues to calculate hits and movement. */
#define LS_GRAPH_ACTIONS
#include "flow_graph.h"
static unsigned flow_stride(unsigned n)
{
    return n==RISE_DRAWN_RUN_NODE||n==RISE_DRAWN_STOP_NODE;
}
static unsigned flow_walk_key(const WState *s,const MLObservation *b)
{
    return flow_stride(s->flow_state)&&(s->keys.waiting||s->keys.ready||s->rise_pending)&&
        b->sample_sequence-s->rise_chord_sample<=8;
}
static unsigned flow_read(WState *s,unsigned state,unsigned pressed)
{
    WKeys *k=&s->keys;
    unsigned fresh=pressed&~s->consumed;
    unsigned direct=(state>=RISE_DRAWN_RUN_NODE&&state<=RISE_LEDGE_NODE_LAST)||
                    state==RISE_DRAWN_STOP_NODE;
    if((fresh&ML_R)&&k->held==(ML_R|ML_B)&&!(s->consumed&ML_B)){
        k->waiting=k->ready=0;
        return ML_R|ML_B;
    }
    if(fresh&ML_B){
        unsigned key=ML_B|((k->held|k->waiting|k->ready)&ML_R);
        k->waiting=k->ready=0;
        return key;
    }
    if(fresh&ML_Y){k->waiting=k->ready=0;return k->held;}
    if(k->held&~(ML_X|ML_A|ML_R))return 0;
    if(direct&&mix_rx(k,fresh)){
        k->waiting=k->ready=0;
        return ML_R|ML_X;
    }
    if(direct&&(fresh&ML_R)&&!flow_pair(k->ready))return ML_R;
    unsigned keys=k->ready;
    k->ready=0;
    if(direct&&keys==ML_R)return 0;
    return keys;
}

static WDecision flow_execute(WState *s,const WObservation *o,const RiseCommand *r)
{
    WObservation aim=*o;
    MLObservation *b=&aim.base;
    /* 104 -> 307 and 104 -> 151 reserve the command, not a stale yaw.
     * Sample ordinary combo aim on the actual exit. Keep latched directional
     * evades/fades separate, since the lever also selected their route. */
    if(r->keys==ML_X||r->keys==ML_A||r->keys==ML_R||r->dest==RISE_SHEATHE){
        s->silk_follow_heading=b->input_heading;
        s->silk_follow_magnitude=b->magnitude;
    }else if(b->magnitude<50&&s->silk_follow_magnitude>=50){
        b->input_heading=s->silk_follow_heading;b->magnitude=s->silk_follow_magnitude;
    }
    /* rise_follow leaves the private action. Read the outcome first.
     * 4168 has no X/A redirect. Only 4169 and 4174 have type 5. */
    unsigned saved_foresight=r->state==147&&s->counter_success;
    WDecision d=rise_follow(s,&aim,r);
    if(!d.kind)return d;
    for(unsigned i=0;!saved_foresight&&i<sizeof(ls_aim_edges)/sizeof(*ls_aim_edges);i++){
        const LsAim *e=ls_aim_edges+i;
        if(e->state!=r->state||e->keys!=r->keys)continue;
        unsigned yaw=w_rise_aim(b,e->cap?e->cap:180);
        if(d.kind==W_NATIVE){
            /* Direct native combo rows otherwise use the GU attack's
             * unrelated entry pose and a second turn toward the lever. */
            if(!d.motion_contract){
                unsigned slot=d.native_action==0?33:d.native_action==5?34:
                    d.native_action==4||d.native_action==22?36:d.native_action==25?37:
                    d.native_action==16||d.native_action==17?38:d.native_action==23?39:
                    d.native_action==48?44:0;
                if(slot){d.motion_contract=1;d.slot=slot;d.start=e->entry;d.blend=e->blend;}
            }
            if(!d.motion_contract&&d.native_action==WORLD_DIVIDING_REQUEST)d.heading=yaw;
            if(d.motion_contract){
                d.preserve_heading=1;d.heading=yaw;
                if((e->mode<=2||e->mode==5)&&yaw!=b->heading){
                    d.flow_steer=1;d.turn_heading=yaw;d.heading=b->heading;
                }
            }
        }else if((d.kind==W_ENTER||d.kind==W_MOTION)&&d.move==W_SILK){
            d.heading=s->heading=yaw;
            if((e->mode==1||e->mode==5)&&yaw!=b->heading){
                s->turn_origin=b->heading;s->turn_delta=ml_heading_delta(yaw,b->heading);
                s->turn_age=d.start;s->turn_duration=16.f;s->turn_seen=1;
                d.heading=b->heading;
            }
        }
        break;
    }
    s->consumed|=r->keys&b->held;
    /* Keep just the immediate opener's upgrade to R+X alive. */
    if(!(flow_stride(r->state)&&r->keys==ML_R))s->keys.waiting=0;
    s->keys.ready=0;
    return d;
}

/* The five-tick chord memory is a ceiling. Slashes whose gates are
 * already open wait at most two ticks for X+A or a trigger. An early
 * reservation can keep its partner until the actual opening. */
static void flow_disambiguate(WState *s,const MLObservation *b,unsigned state,float frame)
{
    WKeys *k=&s->keys;
    unsigned button=k->waiting;
    if(button!=ML_X&&button!=ML_A&&button!=ML_R)return;
    if(flow_stride(state)&&button==ML_R)return;
    /* resolve, hit: Cmd51 stays available to a partner through tick 5
     * even if the spirit follow-up is already open. */
    if(button==ML_R&&(state==106||state==107||state==111||state==147||
       state==154||state==155)){
        k->spirit_pair=state==106||state==107||state==111||state==154;
        return;
    }
    float first=frame;
    if(k->bind==b->bind_generation&&k->motion==b->motion&&b->animation_frame>=k->origin)
        first-=b->animation_frame-k->origin;
    unsigned solo=0,partner=0;
    for(unsigned i=0;i<sizeof(rise_commands)/sizeof(*rise_commands);++i){
        const RiseCommand *r=rise_commands+i;
        if(state!=r->state||!(r->keys&button)||b->gauge<r->gauge||
           (r->success&&!s->counter_success)||(r->end&&first>r->end))continue;
        if(r->keys==button){
            if(first+r->pre>=r->start&&frame>=r->start)solo=1;
        }else if(frame+r->pre+5.f>=r->start)partner=1;
    }
    if(solo&&(!partner||k->elapsed>=(button==ML_R?3.9999f:1.9999f))){
        k->ready=button;k->waiting=0;
    }
}
static WDecision flow_input(WState *s,const WObservation *o,unsigned state,
                           unsigned pressed,float frame,unsigned climbing)
{
    const MLObservation *b=&o->base;
    WKeys *k=&s->keys;
    unsigned changed=s->rise_window_bind!=b->bind_generation||s->rise_window_motion!=b->motion;
    unsigned carry=flow_stride(state)&&flow_walk_key(s,b);
    if(changed||state!=s->flow_state){
        if(!carry){
            s->rise_pending=0;
            unsigned upgrade=k->opening&&k->waiting==ML_R&&state==106&&
                (b->native_action==16||b->native_action==17)&&frame<18;
            if(!upgrade&&(k->bind!=b->bind_generation||k->motion!=b->motion))k->waiting=k->ready=0;
        }
        s->rise_window_bind=b->bind_generation;s->rise_window_motion=b->motion;
    }
    s->flow_state=state;
    s->rise_chord_sample=b->sample_sequence;
    if(o->flow_blocked)return (WDecision){0};
    flow_disambiguate(s,b,state,frame);
    unsigned keys=flow_read(s,state,pressed);
    /* splitai: B was released before R. The earlier Cmd24 wins over
     * Cmd51. An overlapping B+R already became Cmd155 in flow_read. */
    if(keys==ML_R&&s->rise_pending&&o->stamina>=150.f&&
       rise_commands[s->rise_pending-1].dest==RISE_ROLL)keys=0;
    if(keys){
        unsigned delayed=!(keys&(ML_B|ML_Y))&&k->bind==b->bind_generation&&k->motion==b->motion;
        unsigned mag=delayed?k->magnitude:b->magnitude;
        unsigned yaw=delayed?k->heading:b->input_heading;
        if(mag<50&&b->magnitude>=50){mag=b->magnitude;yaw=b->input_heading;}
        unsigned fade=w_rise_fade_action(b->heading,yaw,mag);
        float sampled=frame;
        /* The OldButton -> DelayButton interval is visible in the TDB71
         * trace. A single tap may mature inside PreFrame. Measure actual
         * pose progress (including hitstop), never add five free frames. */
        float delivery=frame;
        if(delayed&&!flow_pair(keys)&&b->animation_frame>=k->origin){
            sampled-=b->animation_frame-k->origin;
            if(delivery>sampled+5.f)delivery=sampled+5.f;
        }
        /* A late partner replaces its solo reservation, even if the
         * requested chord is illegal. Never leak R into the next move. */
        if(keys&(keys-1))s->rise_pending=0;
        for(unsigned i=0;i<sizeof(rise_commands)/sizeof(*rise_commands);++i){
            const RiseCommand *r=rise_commands+i;
            if(r->state!=state||r->keys!=keys||b->gauge<r->gauge)continue;
            if(r->success&&!s->counter_success)continue;
            if(state==RISE_BACK_EVADE_NODE&&keys==ML_A){
                if(r->dest==RISE_UPPER&&mag>=50)continue;
                if(r->dest==RISE_POKE&&mag<50&&frame<r->start)continue;
            }
            unsigned open=rise_follow_start(r,fade);
            /* Saturating pre-window. The compiler must not wrap 0 - PreFrame.
             * EndFrame applies to the actual press, not delivery latency. */
            float begin=open>r->pre?(float)(open-r->pre):0.f;
            /* Cmd5 can reach PreFrame during OldButton -> DelayButton
             * (see, 104 F21). Retry only on this motion, bounded by both
             * simulation time and actual pose progress during hitstop. */
            if(delayed&&keys==(ML_R|ML_A)){
                float age=b->animation_frame-k->origin;
                if(age<0||age>5.0001f)continue;
                if(delivery+.0001f<begin&&delivery-age+5.0001f>=begin&&k->elapsed<4.9999f)
                    k->waiting=keys;
            }
            if(delivery+.0001f<begin||(r->end&&sampled>r->end+.0001f))continue;
            s->rise_pending=i+1;s->rise_fade_action=fade;
            s->silk_follow_heading=yaw;s->silk_follow_magnitude=mag;
            break;
        }
    }
    if(s->rise_pending){
        const RiseCommand *r=rise_commands+s->rise_pending-1;
        unsigned open=rise_follow_start(r,s->rise_fade_action);
        if((r->state!=state&&!(flow_stride(r->state)&&flow_stride(state)))||
           b->gauge<r->gauge||(r->success&&!s->counter_success)){
            s->rise_pending=0;
        }else if(frame>=open&&(!climbing||o->grounded)){
            s->rise_pending=0;
            if(r->dest==RISE_ROLL&&o->stamina<150.f)return (WDecision){0};
            return flow_execute(s,o,r);
        }
    }
    return (WDecision){0};
}

/* The GU carrier stitches 151 A+B (or Lv3 156 A+B) and 152 together.
 * Cmd8 is live in A. Cmd2 needs the five-sample DelayButton handoff
 * observed in small and earlysp. spreal's delay expires before A ends.
 * Keep the timer private to the current bind, separate from attack chords. */
static WDecision flow_iai_step(WState *s,const WObservation *o,unsigned fresh)
{
    const MLObservation *b=&o->base;
    unsigned fast=s->slot==WORLD_IAI_SHEATHE_FAST_SLOT;
    unsigned a_end=fast?LS_FAST_A_END:LS_IAI_A_END,second=fast?LS_FAST_B:LS_IAI_B;
    unsigned r_open=fast?LS_FAST_BIG:LS_IAI_BIG,r_pre=fast?LS_FAST_BIG_PRE:LS_IAI_BIG_PRE;
    unsigned x_open=fast?LS_FAST_SMALL:LS_IAI_SMALL,x_pre=fast?LS_FAST_SMALL_PRE:LS_IAI_SMALL_PRE;
    unsigned hold=fast?63:129;
    float frame=b->animation_frame;
    WKeys *k=&s->keys;
    if(s->queued&&s->iai_bind!=b->bind_generation)s->queued=0;
    if(s->queued==W_SMALL&&s->iai_sample!=b->sample_sequence){
        s->iai_sample=b->sample_sequence;
        if(b->simulation_delta>0.f&&b->simulation_delta<30.f)s->iai_age+=b->simulation_delta;
        if(s->iai_age>=4.9999f&&frame<a_end){
            /* A later tap may still be live when the first one expires.
             * Don't keep resetting a valid opener on repeated X. */
            if(k->waiting==ML_X&&k->motion==b->motion&&k->bind==b->bind_generation&&
               k->origin>=x_open-x_pre){
                s->iai_age=k->elapsed;
                s->queued_heading=k->magnitude>=50?k->heading:b->heading;
            }else s->queued=0;
        }
    }
    if(fresh==ML_B&&b->held==ML_B&&frame>=hold&&o->stamina>=150.f){
        k->waiting=k->ready=0;
        WDecision roll=world_recovery_roll(s,b);
        roll.slot=RISE_ROLL_FRONT_SLOT;roll.source=W_ROUTE_COMMON_ROLL;
        roll.heading=b->magnitude>=50?b->input_heading:b->heading;
        roll.blend=LS_IAI_B_BLEND;
        return roll;
    }
    if(fresh==ML_R&&b->held==ML_R&&frame>=r_open-r_pre){
        s->queued=W_BIG;s->iai_bind=b->bind_generation;
        s->queued_heading=b->magnitude>=50?b->input_heading:b->heading;
    }else if(fresh==ML_X&&b->held==ML_X&&frame>=x_open-x_pre&&!s->queued){
        s->queued=W_SMALL;s->iai_bind=b->bind_generation;
        s->queued_heading=b->magnitude>=50?b->input_heading:b->heading;
        s->iai_sample=b->sample_sequence;s->iai_age=0;
    }
    if(s->queued!=W_SMALL)k->waiting=k->ready=0;
    if(frame>=hold+142||b->motion_finished){
        k->waiting=k->ready=0;
        return enter(s,o,W_SHEATHE_END,0);
    }
    unsigned big=s->queued==W_BIG;
    if((big&&frame>=r_open)||(s->queued==W_SMALL&&s->iai_age>=4.9999f&&
                            frame>=second&&frame>=x_open)){
        MLObservation aim=*b;
        if(aim.magnitude<50){aim.input_heading=s->queued_heading;aim.magnitude=50;}
        k->waiting=k->ready=0;
        WDecision d=enter(s,o,big?W_BIG:W_SMALL,big?ML_R:ML_X);
        d.heading=s->heading=w_rise_aim(&aim,LS_IAI_TURN);
        d.blend=frame<second?LS_IAI_A_BLEND:LS_IAI_B_BLEND;
        if(big)s->turn_seen=1;
        return d;
    }
    return (WDecision){0};
}
