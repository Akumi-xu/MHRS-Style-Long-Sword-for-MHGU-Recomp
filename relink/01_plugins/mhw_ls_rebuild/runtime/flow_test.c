/* Compile against the exact generated Runtime core, outside the game. */
#include <stdio.h>
#include <stdlib.h>
#include "world_core.c"
#include "flow_hit.h"
#include "flow_recovery.h"
#include "flow_dash.h"
static unsigned checks;
#define CHECK(expr) do { ++checks; if(!(expr)){fprintf(stderr,"line %d: %s\n",__LINE__,#expr); exit(1);} }while(0)
static WState s;
static WObservation o;
static WDecision tick(float f,unsigned keys,int yaw){
    o.base.animation_frame=f;o.base.held=keys;o.base.sample_sequence++;
    o.base.input_heading=yaw<0?0:yaw;o.base.magnitude=yaw<0?0:127;
    return w_step(&s,&o);
}
static void reset(unsigned action,unsigned slot){
    w_reset(&s);
    o=(WObservation){.base={.actor=1,.epoch=1,.native_action=action,.motion=1280+slot,
        .simulation_delta=1,.bind_generation=1,.gauge=100,.eligible=1},
        .alive=1,.drawn=1,.grounded=1,.resources_ready=1,.state=16,.stamina=600};
    tick(0,0,-1);
}
static void active(unsigned move,unsigned slot,unsigned source){
    reset(w_action(move),slot);
    s.move=move;s.slot=slot;s.source=source;s.bound=1;
}
static void poke(void){reset(4,105);}
static WDecision tap(unsigned f,unsigned key,unsigned dir){
    WDecision d=tick(f,key,dir);
    for(int t=1;t<=5&&!d.kind;t++)d=tick(f+t,0,-1);
    return d;
}
static void stow(unsigned fast){
    active(W_SHEATHE,fast?WORLD_IAI_SHEATHE_FAST_SLOT:w_clip(306)->slot,306);
}
static void iai_links(void){
    WDecision d;
    for(unsigned fast=0;fast<=1;fast++){
        unsigned R=fast?38:76,B=fast?41:77;
        stow(fast);tick(R-5,ML_R,16384);d=tick(R,0,-1);CHECK(!d.kind);
        stow(fast);tick(R-4,ML_R,16384);d=tick(R,0,-1);
        CHECK(d.move==W_BIG&&d.heading==10922&&d.blend==0);
        stow(fast);tick(R-4,ML_R,16384);tick(R-3,0,-1);tick(R-2,ML_X,-1);
        d=tick(R,0,49152);CHECK(d.move==W_BIG&&d.heading==65536-10922);
        stow(fast);d=tick(B,ML_R,16384);
        CHECK(d.move==W_BIG&&d.heading==10922&&d.blend==10);
        stow(fast);o.setting_changes=1u<<26;d=tick(B,ML_R,16384);
        CHECK(d.move==W_BIG&&d.heading==10922&&d.blend==10);
        stow(fast);unsigned X=fast?35:72;tick(X,ML_X,49152);
        for(int f=X+1;f<B;f++){d=tick(f,0,-1);CHECK(!d.kind);}
        d=tick(B,0,-1);CHECK(d.move==W_SMALL&&d.heading==65536-10922&&d.blend==10);
        stow(fast);d=tap(fast?34:70,ML_X,-1);
        CHECK(!d.kind&&!s.queued);d=tick(B,0,-1);CHECK(!d.kind);
        /* Tap X after the B handoff. R can preempt on the fifth sample. */
        stow(fast);d=tick(101,ML_X,49152);CHECK(!d.kind);
        for(int i=102;i<=105;i++){d=tick(i,0,-1);CHECK(!d.kind);}
        d=tick(106,ML_R,16384);CHECK(d.move==W_BIG&&d.heading==10922);
        stow(fast);tick(101,ML_X,49152);
        for(int i=102;i<=105;i++){d=tick(i,i==103?ML_X:0,-1);CHECK(!d.kind);}
        d=tick(106,0,16384);CHECK(d.move==W_SMALL&&d.heading==10922);
        stow(fast);tick(101,ML_R|ML_X,16384);d=tick(107,0,-1);
        CHECK(!d.kind&&!s.queued);
        stow(fast);tick(101,ML_X,-1);o.base.bind_generation++;
        for(int i=102;i<=107;i++)d=tick(i,0,-1);
        CHECK(!d.kind&&!s.queued);
        stow(fast);tick(101,ML_X,-1);o.flow_blocked=1;tick(102,ML_X,-1);
        o.flow_blocked=0;d=tick(107,ML_X,-1);CHECK(!d.kind&&!s.queued);
        stow(fast);tick(101,ML_X,-1);o.base.native_action=0;o.state=64;
        d=tick(102,0,-1);CHECK(d.kind==W_ABORT&&!s.queued);
        stow(fast);tick(131,ML_X,-1);d=tick(132,ML_B,16384);
        CHECK(d.kind==W_ROLL&&d.heading==16384&&d.blend==10);
        stow(fast);o.stamina=149;d=tick(131,ML_B,-1);CHECK(!d.kind);
        stow(fast);d=tick(fast?204:270,ML_X,-1);CHECK(!d.kind);
        d=tick(fast?205:271,0,-1);CHECK(d.move==W_SHEATHE_END&&!s.keys.waiting);
    }
    /* A has its own rate while the input clock counts simulation time. */
    for(unsigned lv=0;lv<3;lv++){
        stow(0);s.sheathe_level=lv;
        float rate=world_quick_rate(lv);
        tick(72,ML_X,16384);
        for(int i=1;i<5;i++){d=tick(72+i*rate,0,-1);CHECK(!d.kind);}
        d=tick(72+5*rate,0,49152);CHECK(d.move==W_SMALL&&d.heading==65536-10922);
    }
    stow(0);tick(83,ML_X,-1);o.resources_ready=0;
    d=tick(84,ML_X,-1);CHECK(d.kind==W_ABORT&&!s.queued);
    stow(1);tick(35,ML_X,16384);d=tick(37,ML_R,-1);CHECK(!d.kind);
    d=tick(38,0,-1);CHECK(d.move==W_BIG&&d.blend==0);
    stow(1);tick(35,ML_X,16384);o.base.held=0;
    for(int i=0;i<6;i++){d=w_step(&s,&o);CHECK(!d.kind);}
    CHECK(s.queued==W_SMALL);
    stow(1);d=tick(62,ML_B,16384);CHECK(!d.kind);
    d=tick(63,ML_B,16384);CHECK(!d.kind);
    tick(64,0,-1);d=tick(65,ML_B,16384);CHECK(d.kind==W_ROLL);
    /* Do not infer a skill-level cutoff from a frame number. */
    stow(0);tick(70,ML_X,-1);tick(71,0,-1);tick(72,ML_X,16384);
    for(int f=73;f<=76;f++){d=tick(f,0,-1);CHECK(!d.kind);}
    d=tick(77,0,-1);CHECK(d.move==W_SMALL&&d.heading==10922);
    stow(0);tick(72,ML_X,-1);
    for(int i=1;i<=5;i++)tick(72,0,-1);
    d=tick(77,0,-1);CHECK(!d.kind&&!s.queued);
    stow(0);tick(101,ML_X,-1);o.base.simulation_delta=.5f;
    for(int i=1;i<10;i++){d=tick(101+i*.5f,0,-1);CHECK(!d.kind);}
    d=tick(106,0,-1);CHECK(d.move==W_SMALL);
    for(unsigned blue=0;blue<2;blue++){
        for(unsigned level=0;level<4;level++){
            poke();o.blue_scroll=blue;
            o.setting_changes=((3u^level)<<19)|(blue?(1u<<WORLD_SETTING_BLUE_SACRED):0);
            d=tick(32,ML_R|ML_B,-1);
            CHECK(d.move==W_SHEATHE&&s.sheathe_level==level);
            CHECK(d.slot==(level==3?WORLD_IAI_SHEATHE_FAST_SLOT:w_clip(306)->slot));
        }
        poke();o.blue_scroll=blue;o.setting_changes=blue?0:1u<<WORLD_SETTING_RED_SACRED;
        d=tick(32,ML_R|ML_B,-1);CHECK(d.move==W_SACRED);
    }
}
static void iai_rank(void){
    /* Replay a stale mode bit even if an old provider passed it directly.
     * The incoming hit alone never earns a level. A blade confirmation is
     * paid exactly once, including when a native interrupt wins the tick. */
    for(unsigned rank=0;rank<=3;rank++)for(unsigned old=0;old<=1;old++){
        for(unsigned result=0;result<4;result++){
            stow(1);o.setting_changes=old<<26;o.rank=rank;
            WDecision d=tick(41,ML_R,16384);
            CHECK(d.move==W_BIG&&d.heading==10922&&s.source==308+rank);
            o.base.motion=1280+s.slot;o.base.native_action=w_action(W_BIG);
            o.base.bind_generation++;s.bound=1;
            o.counter=result!=0;
            d=tick(8,0,-1);CHECK(!d.rank_delta);
            o.counter=0;
            if(result>=2)s.iai_counter_hit=1;
            if(result==3){o.state=64;o.base.native_action=0;}
            d=tick(20,0,-1);
            CHECK(d.rank_delta==(result>=2&&rank<3));
            if(result==3)CHECK(d.kind==W_ABORT);
            else{
                d=tick(37,0,-1);CHECK(!d.rank_delta);
                d=tick(70,0,-1);CHECK(!d.rank_delta);
            }
            CHECK(!w_leave(&s).rank_delta);
        }
        stow(1);o.setting_changes=old<<26;o.rank=rank;
        tick(41,ML_R,-1);
        CHECK(!w_leave(&s).rank_delta);
    }
}
static void iai_spirit(void){
    WDecision d;
    for(unsigned i=0;i<3;i++){
        unsigned move=i==0?W_SMALL:i==1?W_BIG:W_FORESIGHT;
        unsigned source=i==0?307:i==1?308:140;
        unsigned partner=i==0?ML_A:ML_B;
        unsigned need=i==0?15:i==1?20:25;
        unsigned f=i==0?60:90;
        active(move,w_clip(source)->slot,source);s.counter_success=i>0;o.base.gauge=need;
        d=tick(f,ML_R,-1);CHECK(!d.kind);
        for(int j=1;j<5;j++){d=tick(f+j,0,-1);CHECK(!d.kind);}
        d=tick(f+5,partner,-1);CHECK(d.move==(i==0?W_FORESIGHT:W_SHEATHE));
        active(move,w_clip(source)->slot,source);s.counter_success=i>0;o.base.gauge=need-1;
        d=tap(f,ML_R,-1);CHECK(!d.kind);
        active(move,w_clip(source)->slot,source);s.counter_success=i>0;o.base.gauge=need;
        d=tick(f,ML_R,-1);
        for(int j=1;j<5;j++){d=tick(f+j,0,-1);CHECK(!d.kind);}
        d=tick(f+5,0,16384);CHECK(d.kind==W_NATIVE);
        if(i==0)CHECK(d.native_action==23&&d.start==10&&d.flow_steer&&d.turn_heading==7281);
        if(i==1)CHECK(d.native_action==WORLD_DIVIDING_REQUEST&&d.heading==10922);
        if(i==2)CHECK(d.slot==46&&d.heading==5461);
        active(move,w_clip(source)->slot,source);s.counter_success=i>0;
        tick(f,ML_R,-1);o.flow_blocked=1;tick(f+1,0,-1);o.flow_blocked=0;
        for(int j=2;j<=6;j++)d=tick(f+j,0,-1);
        CHECK(!d.kind&&!s.rise_pending);
    }
    /* Preserve the raw EndFrame, even when the discriminator ends later. */
    for(unsigned f=150;f<=151;f++){
        active(W_FORESIGHT,w_clip(140)->slot,140);
        d=tap(f,ML_X,-1);CHECK((d.kind==W_NATIVE)==(f==150));
        active(W_FORESIGHT,w_clip(140)->slot,140);s.counter_success=1;
        d=tap(f,ML_R,-1);CHECK((d.kind==W_NATIVE)==(f==150));
    }
    active(W_FORESIGHT,w_clip(140)->slot,140);s.counter_success=1;
    d=tap(78,ML_R,-1);CHECK(!d.kind&&s.rise_pending);
    o.base.gauge=24;d=tick(88,0,-1);CHECK(!d.kind&&!s.rise_pending);
    active(W_BIG,w_clip(308)->slot,308);s.counter_success=1;
    d=tap(66,ML_R,-1);CHECK(!d.kind&&s.rise_pending);
    o.base.gauge=19;d=tick(76,0,-1);CHECK(!d.kind&&!s.rise_pending);
    active(W_SMALL,w_clip(307)->slot,307);o.base.gauge=14;
    tick(60,ML_R,-1);for(int j=61;j<65;j++)tick(j,0,-1);
    d=tick(65,ML_A,-1);CHECK(d.move==W_FORESIGHT);
    active(W_FORESIGHT,w_clip(140)->slot,140);o.contact=1;
    d=tap(90,ML_R,-1);CHECK(!d.kind&&!d.gauge_fill);
    active(W_FORESIGHT,w_clip(140)->slot,140);o.counter=1;o.contact=1;
    d=tick(86,0,-1);CHECK(d.gauge_fill);
    d=tick(87,0,-1);CHECK(!d.gauge_fill);
    active(W_BIG,w_clip(308)->slot,308);s.counter_success=s.iai_counter_hit=1;
    tick(81,ML_R,-1);for(int j=82;j<86;j++)tick(j,0,-1);
    d=tick(86,ML_B,-1);CHECK(d.move==W_SHEATHE&&!d.rank_delta);
    active(W_BIG,w_clip(308)->slot,308);s.counter_success=1;o.setting_changes=1u<<26;
    tick(90,ML_R,-1);for(int j=91;j<=94;j++){d=tick(j,0,-1);CHECK(!d.kind);}
    d=tick(95,ML_B,-1);CHECK(d.move==W_SHEATHE);
    active(W_BIG,w_clip(308)->slot,308);s.counter_success=1;o.setting_changes=1u<<26;
    d=tap(70,ML_X,16384);d=tick(76,0,16384);
    CHECK(d.kind==W_NATIVE&&d.native_action==0&&d.flow_steer&&d.turn_heading==16384);
    active(W_BIG,w_clip(308)->slot,308);d=tap(90,ML_R,-1);CHECK(!d.kind);
    active(W_FORESIGHT,w_clip(140)->slot,140);s.counter_success=1;o.blue_scroll=1;
    d=tap(90,ML_R,16384);CHECK(d.kind==W_NATIVE&&d.slot==41);
    for(unsigned key=0;key<2;key++)for(unsigned result=0;result<3;result++){
        active(W_FORESIGHT,w_clip(140)->slot,140);
        s.foresight_gauge=result!=0;s.counter_success=result==2;
        tick(78,key?ML_A:ML_X,16384);
        for(int i=79;i<88;i++)d=tick(i,0,-1);
        d=tick(88,0,49152);
        CHECK(d.kind==W_NATIVE&&d.native_action==(key?4:0)&&d.start==10&&d.blend==10);
        CHECK(d.heading==0&&d.flow_steer==(result!=2));
        if(result!=2)CHECK(d.turn_heading==65536-3640);
    }
    active(W_FORESIGHT,w_clip(140)->slot,140);tick(78,ML_X,16384);
    for(int i=79;i<=88;i++)d=tick(i,0,-1);
    CHECK(d.kind==W_NATIVE&&d.heading==0&&!d.flow_steer);
}
static void iai_fractional_partner(void){
    /* live23 external samples. A fractional pose step is independent of
     * the input clock: exercise both the nominal and jittered clocks. */
    const float poses[]={61.20f,62.20f,63.21f,64.21f,65.21f,66.21f,67.21f};
    WDecision d;
    for(unsigned route=0;route<4;route++)for(unsigned variant=0;variant<3;variant++){
        if(route==0)active(W_SMALL,w_clip(307)->slot,307);
        else if(route==1)reset(16,104);
        else if(route==2)reset(23,106);
        else reset(WORLD_DIVIDING_ACTION,WORLD_DIVIDING_STILL_SLOT);
        for(unsigned n=0;n<=5;n++){
            o.base.gauge=n<3?55:56;
            o.base.simulation_delta=variant&&n?poses[n]-poses[n-1]:1.f;
            d=tick(poses[n],n<2?ML_R:n==5&&variant!=2?ML_A:0,16384);
            if(n<5)CHECK(!d.kind);
        }
        if(variant==2){
            CHECK(d.kind==W_NATIVE);
            if(route==0)CHECK(d.native_action==23);
            /* Sixth sample cannot replace the already submitted single R. */
            o.base.simulation_delta=1;
            o.base.bind_generation++;o.base.motion=1280+d.slot;
            o.base.native_action=d.native_action;
            d=tick(poses[6],ML_A,16384);CHECK(d.move!=W_FORESIGHT);
        }else CHECK(d.move==W_FORESIGHT);
    }
    /* Diagnostic run, samples 1766..1771. Same motion and bind, no
     * synthetic 0.01 step needed to reproduce the missed Foresight. */
    const float frames[]={57.2046f,58.2046f,59.2046f,60.2046f,61.2061f,62.2061f};
    const float dt[]={1,1.000009f,1.001493f,1.000003f,1.000003f,1};
    active(W_SMALL,w_clip(307)->slot,307);
    for(unsigned n=0;n<=5;n++){
        o.base.simulation_delta=dt[n];
        d=tick(frames[n],n<2?ML_R:n==5?ML_A:0,16384);
        if(n<5)CHECK(!d.kind);
    }
    CHECK(d.move==W_FORESIGHT);
    /* The chord cannot outlive its fifth sample even on an early tap
     * which would not have enough gauge for a solo R. */
    active(W_SMALL,w_clip(307)->slot,307);o.base.gauge=12;
    tick(61.2f,ML_R,-1);
    for(unsigned n=1;n<=5;n++)tick(poses[n],0,-1);
    d=tick(67.21f,ML_A,-1);CHECK(d.move!=W_FORESIGHT);
    d=tick(68.21f,0,-1);d=tick(69.21f,0,-1);CHECK(d.kind==W_NATIVE&&d.native_action==4);
    /* A late key after a long update is not the fifth 60 Hz sample. */
    active(W_SMALL,w_clip(307)->slot,307);tick(61.2f,ML_R,-1);
    for(unsigned n=1;n<=4;n++)tick(61.2f+n,0,-1);
    o.base.simulation_delta=2.f;
    d=tick(67.2f,ML_A,-1);CHECK(d.move!=W_FORESIGHT);
    active(W_SMALL,w_clip(307)->slot,307);tick(61.2f,ML_R,-1);
    for(unsigned n=1;n<=4;n++)tick(61.2f+n,0,-1);
    o.base.bind_generation++;o.base.simulation_delta=1.01f;
    d=tick(66.21f,ML_A,-1);CHECK(d.move!=W_FORESIGHT);
}
/* The recovery observes GU's pad sample before the command and action
 * callbacks. Exercise both reads on the same sample with the actual VM. */
static void recovery_idle(void){
    reset(0,32);o.state=1;o.flow_idle=1;o.base.eligible=0;
}
static void recover_hold(LsRecovery *r,unsigned keys,float step){
    o.base.sample_sequence++;
    ls_flow_sample_tail(r,keys,step,o.base.sample_sequence);
    s.keys=(WKeys){.actor=1,.epoch=1,.sample=o.base.sample_sequence,.held=keys};
    s.previous_held=s.consumed=keys;
}
static WDecision recover_ready(LsRecovery *r,unsigned held,int yaw){
    ls_flow_handoff(&s,r,held,o.base.sample_sequence+1,1,64,r->action);
    o.base.held=held;o.base.sample_sequence++;
    o.base.input_heading=yaw<0?0:yaw;o.base.magnitude=yaw<0?0:127;
    w_keys_tick(&s.keys,&o.base);
    return w_step(&s,&o);
}
static void recovery_inputs(void){
    const unsigned xa=ML_X|ML_A,rx=ML_R|ML_X;
    const LsRecovery initial={.actor=1,.area=1,.drawn=1,.action=80};
    LsRecovery r;
    WDecision d;
    CHECK(ls_flow_history(119,64,4)&&ls_flow_history(120,64,5));
    CHECK(!ls_flow_history(119,64,5)&&!ls_flow_history(120,64,4)&&!ls_flow_history(119,1,4));
    CHECK(ls_flow_tail(80,268,2,0)&&!ls_flow_tail(80,268,1,0));
    CHECK(ls_flow_tail(12,1280+403,2,0)&&ls_flow_tail(16,282,3,0));
    CHECK(ls_flow_tail(36,287,3,4)&&!ls_flow_tail(36,287,2,4));
    CHECK(ls_flow_tail(119,263,1,4)&&ls_flow_tail(120,272,1,4));
    for(unsigned i=0;i<5;i++){
        unsigned bit=1u<<i,other=bit==ML_X?ML_A:ML_X;
        r=initial;
        ls_flow_sample_tail(&r,bit,1,1);
        ls_flow_sample_tail(&r,bit,1.001f,2);
        ls_flow_sample_tail(&r,0,5.f,2);
        CHECK(r.edge==bit&&r.age[i]==1.001f);
        ls_flow_sample_tail(&r,bit|other,2.988f,3);
        CHECK(r.edge==(bit|other));
        ls_flow_sample_tail(&r,bit|other,.012f,4);
        CHECK(r.edge==other);
        ls_flow_sample_tail(&r,0,.5f,5);CHECK(!r.edge);
        ls_flow_sample_tail(&r,bit,1,6);CHECK(r.edge==bit&&!r.age[i]);
    }
    for(unsigned first=ML_X;first<=ML_A;first++){
        unsigned second=xa^first;
        /* Both orders of held X+A and a partner arriving on the exit. */
        for(unsigned last=0;last<=1;last++){
            recovery_idle();r=initial;
            recover_hold(&r,first,1);
            if(!last)recover_hold(&r,xa,1);
            d=recover_ready(&r,xa,-1);
            CHECK(d.kind==W_NATIVE&&d.native_action==8&&!r.actor);
            ls_flow_handoff(&s,&r,xa,o.base.sample_sequence,1,64,80);
            CHECK(!w_step(&s,&o).kind&&!tick(1,xa,-1).kind);
            CHECK(!tick(2,0,-1).kind);
        }
        for(unsigned inactive=0;inactive<3;inactive++){
            recovery_idle();r=initial;
            recover_hold(&r,first,1);
            if(!inactive)recover_hold(&r,0,1); /* released */
            if(inactive==1)recover_hold(&r,first,4); /* expired */
            recover_hold(&r,inactive?xa:second,1);
            d=recover_ready(&r,inactive==1?xa:second,-1);
            CHECK(!d.kind&&!s.keys.ready&&s.keys.waiting==second);
            CHECK(!tick(1,0,-1).kind);
            d=tick(2,0,-1);
            CHECK(d.kind==W_NATIVE&&d.native_action==(second==ML_A?4:0));
        }
    }
    /* An expired modifier cannot manufacture R+X, R+A or R+B. Releasing
     * and pressing it again makes it a normal live partner. */
    for(unsigned i=0;i<3;i++){
        unsigned second=i==0?ML_X:i==1?ML_A:ML_B,keys=ML_R|second;
        recovery_idle();r=initial;
        recover_hold(&r,ML_R,1);recover_hold(&r,ML_R,3);recover_hold(&r,keys,1);
        d=recover_ready(&r,keys,49152);
        CHECK(s.keys.recovery_spent==ML_R&&s.keys.held==second);
        if(second==ML_B)CHECK(d.kind==W_ROLL&&d.slot==RISE_ROLL_FRONT_SLOT&&d.heading==49152);
        else{
            CHECK(!d.kind&&s.keys.waiting==second);
            CHECK(!tick(1,keys,-1).kind);
            d=tick(2,keys,-1);CHECK(d.kind==W_NATIVE&&d.native_action==(second==ML_X?0:4));
        }
    }
    recovery_idle();r=initial;
    recover_hold(&r,ML_R,1);recover_hold(&r,rx,1);
    d=recover_ready(&r,rx,-1);CHECK(d.move==W_THRUST);
    recovery_idle();r=initial;
    recover_hold(&r,ML_R,1);recover_hold(&r,ML_R,4);
    d=recover_ready(&r,ML_R,-1);CHECK(!d.kind&&s.keys.recovery_spent==ML_R);
    CHECK(!tick(1,0,-1).kind&&!s.keys.recovery_spent);
    d=tick(2,rx,-1);CHECK(d.move==W_THRUST);
    /* Native walk competes before w_step. Only a still-valid single
     * roll owns that one movement request. */
    for(unsigned mode=0;mode<5;mode++){
        recovery_idle();r=initial;
        unsigned keys=mode==1||mode==2?ML_R|ML_B:ML_B;
        if(mode==2){recover_hold(&r,ML_R,1);recover_hold(&r,ML_R,4);}
        recover_hold(&r,keys,1);
        if(mode==3)recover_hold(&r,keys,4);
        if(mode==4)keys=0;
        unsigned seq=++o.base.sample_sequence;
        ls_flow_handoff(&s,&r,keys,seq,1,64,80);
        o.base.held=keys;w_keys_tick(&s.keys,&o.base);
        CHECK(!!ls_flow_before_walk(&s,seq,150.f)==(mode==0||mode==2));
        CHECK(!ls_flow_before_walk(&s,seq,149.f)&&!ls_flow_before_walk(&s,seq+1,600));
        d=w_step(&s,&o);
        CHECK(!ls_flow_before_walk(&s,seq,600));
        CHECK((d.kind==W_ROLL)==(mode==0||mode==2));
    }
    /* diagattack24, seq 1723 / 2787 / 3238. GU requests 2/0 before
     * the VM can see the combo or single R. Ordinary X/A still walk. */
    const unsigned face[]={xa,ML_R,ML_X,ML_A,ML_R|ML_A,rx,ML_R|ML_B,ML_Y};
    for(unsigned i=0;i<sizeof(face)/sizeof(*face);i++){
        recovery_idle();r=initial;
        unsigned keys=face[i];
        recover_hold(&r,keys,1);
        unsigned seq=++o.base.sample_sequence;
        ls_flow_handoff(&s,&r,keys,seq,1,64,80);
        o.base.held=keys;o.base.gauge=0;o.base.magnitude=127;o.base.input_heading=16384;
        w_keys_tick(&s.keys,&o.base);
        CHECK(!!ls_flow_before_walk(&s,seq,0)==(i<=1));
        CHECK(!ls_flow_before_walk(&s,seq+1,600));
        if(i>1)continue;
        d=w_step(&s,&o);
        CHECK(d.kind==W_NATIVE&&d.native_action==(i==0?8:17));
        CHECK(!ls_flow_before_walk(&s,seq,600)&&!w_step(&s,&o).kind);
    }
    /* Once control returns, sample the stick and stamina on that update.
     * A failed roll must not fire again after regeneration. */
    for(unsigned enough=0;enough<=1;enough++){
        recovery_idle();r=initial;
        recover_hold(&r,ML_B,1);o.stamina=149.f+enough;
        d=recover_ready(&r,ML_B,16384);
        if(enough)CHECK(d.kind==W_ROLL&&d.slot==RISE_ROLL_FRONT_SLOT&&d.heading==16384);
        else CHECK(!d.kind);
        o.stamina=600;CHECK(!tick(1,ML_B,49152).kind);
    }
    /* Invalid successor, earlier hit, lost owner, area, forced sheath.
     * Reject once. Revisiting idle later cannot replay the old keys. */
    for(unsigned bad=0;bad<7;bad++){
        recovery_idle();r=initial;recover_hold(&r,xa,1);
        if(bad==0)r.actor++;
        if(bad==1)r.area++;
        if(bad==2)r.drawn=0;
        ls_flow_handoff(&s,&r,xa,o.base.sample_sequence+(bad==6?2:1),bad!=3,bad==4?1:64,bad==5?12:80);
        CHECK(!r.actor&&s.consumed==xa&&!s.keys.recovery_spent);
        CHECK(!recover_ready(&r,xa,-1).kind&&!tick(6,xa,-1).kind);
    }
    /* These are ordinary movement nodes. They retain their own PreFrame
     * and bind lifetime, independent of damage recovery's four ticks. */
    const unsigned states[]={RISE_LAND_LOW,RISE_JUMP_LAND,RISE_FRONT_EVADE_NODE};
    const unsigned opens[]={12,66,32},pre[]={10,4,10};
    for(unsigned i=0;i<3;i++)for(unsigned mode=0;mode<3;mode++){
        unsigned state=states[i],keys=i==2?rx:xa;
        unsigned start=opens[i]-pre[i]-(mode==1);
        reset(i==2?6:0,i==2?47:32);
        o.base.animation_frame=start;o.base.sample_sequence++;
        o.base.held=keys;
        w_keys_tick(&s.keys,&o.base);
        d=flow_input(&s,&o,state,keys,start,0);
        CHECK(!d.kind&&!!s.rise_pending==(mode!=1));
        if(mode==2)o.base.bind_generation++;
        o.base.held=0;o.base.sample_sequence++;
        o.base.animation_frame=opens[i];
        w_keys_tick(&s.keys,&o.base);
        d=flow_input(&s,&o,state,0,opens[i],0);
        if(mode)CHECK(!d.kind&&!s.rise_pending);
        else if(i==2)CHECK(d.move==W_THRUST);
        else CHECK(d.kind==W_NATIVE&&d.native_action==8);
    }
    /* A held old injury input cannot re-fire over a menu or fresh hit. */
    recovery_idle();r=initial;
    recover_hold(&r,ML_X,1);
    d=recover_ready(&r,ML_X,-1);CHECK(!d.kind&&s.keys.waiting==ML_X);
    o.flow_blocked=1;tick(1,ML_X,-1);
    o.flow_blocked=0;d=tick(4,ML_X,-1);
    CHECK(!d.kind&&!s.keys.waiting&&!s.rise_pending);
}
static void interrupted_followups(void){
    /* Clear only uncommitted commands. Keep the current page and let the
     * swap finish, including the tap-and-release path with no menu. */
    const unsigned sources[]={W_SWAP_DRAWN,W_SWAP_DRAWN,W_SWAP_SHEATHED,W_SWAP_EVADE_FORWARD,W_SWAP_DRAWN};
    const unsigned keys[]={ML_R,ML_B,ML_X,ML_A,ML_Y};
    const unsigned kinds[]={W_NATIVE,W_MOTION,W_NATIVE,W_MOTION,W_PUT_AWAY};
    for(unsigned i=0;i<5;i++)for(unsigned block=0;block<3;block++){
        unsigned src=sources[i],key=keys[i],open=w_swap_execute(src,key);
        active(W_SCROLL_SWAP,w_clip(src)->slot,src);
        o.drawn=src!=W_SWAP_SHEATHED;s.swap_page=2;
        CHECK(!tick(open-8,key,-1).kind&&s.swap_follow==key);
        o.flow_blocked=block!=0;
        CHECK(!tick(open-7,0,-1).kind&&s.swap_page==2);
        o.flow_blocked=block==2;
        WDecision d=tick(open,0,-1);
        CHECK(d.kind==(block?W_KEEP:kinds[i])&&!s.swap_follow);
        if(block){
            o.flow_blocked=0;
            CHECK(!tick(open+1,0,-1).kind&&s.move==W_SCROLL_SWAP);
            CHECK(tick(w_clip(src)->length-1,0,-1).kind==W_IDLE&&!s.move);
        }
    }
    active(W_SCROLL_SWAP,w_clip(W_SWAP_DRAWN)->slot,W_SWAP_DRAWN);
    tick(52,ML_R,-1);o.flow_blocked=1;tick(54,ML_R,-1);o.flow_blocked=0;
    CHECK(!tick(60,ML_R,-1).kind);
    tick(61,0,-1);WDecision d=tick(62,ML_R,-1);
    CHECK(d.kind==W_NATIVE&&d.native_action==16);
    /* Never transfer an earned rank to a replacement hunter. */
    for(unsigned replaced=0;replaced<2;replaced++){
        active(W_BIG,w_clip(308)->slot,308);s.iai_counter_hit=1;
        o.base.epoch++;o.base.actor+=replaced;
        d=tick(20,ML_R,-1);
        CHECK(d.rank_delta==(replaced?0:1)&&!s.move&&s.consumed==ML_R);
        CHECK(!tick(21,ML_R,-1).rank_delta);
    }
    active(W_SILK,w_clip(W_KICK_HELM_RISE)->slot,W_KICK_HELM_RISE);
    s.rank=o.rank=2;o.grounded=0;
    d=tick(76,0,-1);CHECK(d.rank_delta==-1);
    CHECK(!tick(77,0,-1).rank_delta);
    o.grounded=1;d=tick(78,0,-1);
    CHECK(d.source==W_KICK_HELM_LAND&&!d.rank_delta&&!s.queued_mask);
    o.base.motion=1280+s.slot;o.base.bind_generation++;o.base.motion_finished=1;
    d=tick(w_clip(s.source)->length-1,0,-1);
    CHECK(d.kind==W_IDLE&&!d.rank_delta&&!s.move);
}
int main(void){
#ifndef LS_IAI_ONLY
    recovery_inputs();
#ifndef LS_RECOVER_ONLY
    interrupted_followups();
#endif
#endif
#ifdef LS_RECOVER_ONLY
    iai_links();iai_fractional_partner();
    printf("%u LS recovery, sheathe and fifth-sample checks passed\n",checks);
    return 0;
#endif
    iai_links();iai_spirit();iai_rank();iai_fractional_partner();
#ifdef LS_IAI_ONLY
    printf("%u LS Iai checks passed\n",checks);
    return 0;
#endif
    WDecision d;
    poke();o.thrust_links_ready=1;
    d=tap(29,ML_X,16384);CHECK(!d.kind&&s.rise_pending);
    d=tick(38,0,-1);CHECK(d.kind==W_ENTER&&d.source==W_TEMPERED_THRUST_UPPER&&d.heading==0&&!s.turn_duration);
    poke();o.thrust_links_ready=1;tap(25,ML_X,49152);
    d=tick(38,0,16384);CHECK(d.move==W_SILK&&d.heading==0&&s.heading==3640&&s.turn_delta==3640);
    o.base.motion=1280+s.slot;unsigned aimed=0;
    for(unsigned i=1;i<=3;i++){
        o.base.animation_frame=i;o.base.sample_sequence++;
        CHECK(w_rotation(&s,&o,&aimed)&&aimed==(i==1?0:i==2?2086:3640));
    }
    poke();d=tap(33,ML_R,16384);CHECK(d.kind==W_NATIVE&&d.native_action==16&&d.heading==0);
    poke();tick(33,ML_R,16384);for(int i=34;i<=37;i++)d=tick(i,0,16384);
    CHECK(d.kind==W_NATIVE&&d.flow_steer&&d.turn_heading==7281);
    poke();d=tick(34,ML_R|ML_A,16384);CHECK(d.move==W_FORESIGHT&&d.gauge_clear);
    poke();tick(20,ML_R,-1);tick(21,0,-1);tick(22,ML_B,-1);
    d=tick(32,0,-1);CHECK(d.move==W_SHEATHE&&!s.keys.waiting);
    poke();tick(29,ML_A,0);tick(30,0,-1);d=tick(34,ML_X,16384);
    CHECK(d.kind==W_NATIVE&&d.native_action==28);
    poke();tick(29,ML_A,-1);tick(30,0,-1);o.flow_blocked=1;
    tick(31,0,-1);o.flow_blocked=0;d=tick(40,0,-1);CHECK(!d.kind&&!s.keys.waiting&&!s.rise_pending);
    poke();tick(34,ML_X,-1);o.base.epoch=2;d=tick(40,ML_X,-1);
    CHECK(!d.kind&&!s.keys.waiting);
    poke();o.stamina=10;d=tick(34,ML_B,-1);CHECK(!d.kind);
    poke();d=tick(34,ML_B,16384);CHECK(d.kind==W_ROLL&&d.slot!=RISE_ROLL_FRONT_SLOT);
    reset(0,32);o.state=1;o.flow_idle=1;o.base.eligible=0;
    d=tick(5,ML_B,16384);CHECK(d.kind==W_ROLL&&d.slot==RISE_ROLL_FRONT_SLOT&&d.heading==16384);
    reset(0,93);o.state=2;o.drawn_attacks=1;o.base.eligible=0;
    tick(8,ML_A,16384);o.base.bind_generation++;o.base.motion=1280+259;
    o.drawn_attacks=0;o.drawn_walk_stopping=1;
    d=tick(10,0,-1);CHECK(d.kind==W_KEEP);
    d=tick(11,0,-1);CHECK(d.kind==W_NATIVE&&d.native_action==4);
    active(W_FORESIGHT,w_clip(140)->slot,140);
    d=tick(52,ML_R|ML_B,-1);CHECK(d.move==W_SHEATHE);
    active(W_FORESIGHT,w_clip(140)->slot,140);
    d=tick(53,ML_R|ML_B,-1);CHECK(!d.kind);
    active(W_FORESIGHT,w_clip(140)->slot,140);
    d=tap(150,ML_X,16384);CHECK(d.kind==W_NATIVE&&d.native_action==0);
    active(W_FORESIGHT,w_clip(140)->slot,140);
    d=tap(151,ML_X,16384);CHECK(d.kind!=W_NATIVE);
    active(W_FORESIGHT,w_clip(140)->slot,140);
    d=tap(90,ML_R,-1);CHECK(!d.kind);
    active(W_FORESIGHT,w_clip(140)->slot,140);o.counter=o.contact=1;
    d=tap(90,ML_R,-1);CHECK(d.kind==W_NATIVE);
    active(W_BIG,w_clip(308)->slot,308);d=tick(76,ML_R|ML_B,-1);CHECK(!d.kind);
    active(W_BIG,w_clip(308)->slot,308);s.counter_success=1;s.iai_counter_hit=1;
    d=tick(76,ML_R|ML_B,-1);CHECK(d.move==W_SHEATHE&&d.rank_delta==1);
    active(W_SMALL,w_clip(307)->slot,307);d=tap(48,ML_A,16384);
    CHECK(d.kind==W_NATIVE&&d.start==10&&d.heading==0);
    reset(23,106);tick(39,ML_R,-1);for(int i=40;i<=44;i++)tick(i,0,-1);
    CHECK(s.rise_pending);o.base.gauge=0;d=tick(48,0,-1);CHECK(!d.kind&&!s.rise_pending);
    /* TDB71 104 -> 307. A trigger at 22 matures at 27, one too early. */
    poke();d=tap(22,ML_X,-1);CHECK(!d.kind&&!s.rise_pending);
    d=tick(38,0,-1);CHECK(!d.kind);
    poke();d=tap(23,ML_X,-1);CHECK(!d.kind&&s.rise_pending);
    d=tick(38,0,-1);CHECK(d.native_action==25);
    reset(0,32);o.state=1;o.flow_idle=1;o.base.eligible=0;
    d=tick(0,ML_A,-1);CHECK(!d.kind);d=tick(1,0,-1);CHECK(!d.kind);
    d=tick(2,0,-1);CHECK(d.kind==W_NATIVE&&d.native_action==4);
    d=tick(3,0,-1);CHECK(!d.kind);
    reset(0,32);o.state=1;o.flow_idle=1;o.base.eligible=0;
    tick(0,ML_A,-1);d=tick(2,ML_X,-1);CHECK(d.kind==W_NATIVE&&d.native_action==8);
    reset(0,32);o.state=1;o.flow_idle=1;o.base.eligible=0;
    tick(1,ML_X,-1);d=tick(2,ML_R,-1);CHECK(d.move==W_THRUST);
    reset(0,32);o.state=1;o.flow_idle=1;o.base.eligible=0;
    tick(1,ML_R,-1);o.state=16;o.flow_idle=0;o.base.eligible=1;o.base.native_action=16;o.base.motion=0x568;
    o.base.gauge=85;o.base.bind_generation++;
    tick(0,0,-1);d=tick(1,ML_X,-1);
    CHECK(d.move==W_THRUST&&d.gauge_delta==15);
    for(unsigned i=0;i<3;i++){
        unsigned state=RISE_LEFT_EVADE_NODE+i;
        unsigned open=i==2?49:34;
        for(unsigned gap=10;gap<=11;gap++){
            reset(6,47);o.state=1;float frame=open-gap;
            o.base.animation_frame=frame;o.base.held=ML_X|ML_A;o.base.sample_sequence++;
            w_keys_tick(&s.keys,&o.base);
            d=flow_input(&s,&o,state,ML_X|ML_A,frame,0);
            CHECK(!d.kind&&!!s.rise_pending==(gap==10));
            d=flow_input(&s,&o,state,0,open,0);
            CHECK((d.kind==W_NATIVE&&d.native_action==8)==(gap==10));
        }
    }
    for(unsigned state=RISE_EVADE_WALK_FORWARD_NODE;state<=RISE_EVADE_WALK_BACK_NODE;state++){
        reset(0,273);o.state=2;o.base.held=ML_X|ML_A;o.base.sample_sequence++;
        w_keys_tick(&s.keys,&o.base);
        d=flow_input(&s,&o,state,ML_X|ML_A,0,0);CHECK(!d.kind&&s.rise_pending);
        d=flow_input(&s,&o,state,0,15,0);CHECK(d.kind==W_NATIVE&&d.native_action==8);
    }
    active(W_SHEATHE_END,w_clip(312)->slot,312);o.drawn=0;
    d=tick(39,0,16384);CHECK(!d.kind);d=tick(40,0,16384);
    CHECK(d.kind==W_NATIVE&&d.native_state==2&&d.native_action==1);
    active(W_SHEATHE_END,w_clip(312)->slot,312);o.drawn=0;o.stamina=149;
    d=tick(22,ML_B,-1);CHECK(!d.kind);
    active(W_SHEATHE_END,w_clip(312)->slot,312);o.drawn=0;
    d=tick(22,ML_B,-1);CHECK(d.kind==W_ROLL&&d.slot==RISE_ROLL_FRONT_SLOT);
    active(W_SACRED,w_clip(W_SACRED_MANUAL)->slot,W_SACRED_MANUAL);
    tick(28,ML_R,16384);tick(29,0,-1);d=tick(30,ML_A,-1);
    CHECK(!d.kind&&!s.sacred_follow_keys);
    active(W_SACRED,w_clip(W_SACRED_MANUAL)->slot,W_SACRED_MANUAL);
    tick(21,ML_R,16384);for(unsigned f=22;f<=30;f++)d=tick(f,0,-1);
    CHECK(d.kind==W_NATIVE&&d.native_action==16&&d.heading==7281);
    active(W_SACRED,w_clip(W_SACRED_RELEASE)->slot,W_SACRED_RELEASE);
    tick(18,ML_R,-1);tick(19,0,-1);d=tick(20,ML_A,-1);CHECK(d.move==W_FORESIGHT);
    active(W_SILK,w_clip(W_KICK_LAND)->slot,W_KICK_LAND);
    tick(38,ML_R,16384);tick(39,0,-1);tick(40,ML_B,16384);
    d=tick(46,0,-1);CHECK(d.move==W_SHEATHE&&d.heading==16384);
    active(W_SILK,w_clip(W_KICK_LAND)->slot,W_KICK_LAND);
    tick(39,ML_X,-1);tick(40,0,-1);tick(41,ML_A,-1);
    d=tick(46,0,-1);CHECK(!d.kind&&!s.queued_mask);
    active(W_SILK,w_clip(W_KICK_LAND)->slot,W_KICK_LAND);
    o.base.motion_finished=1;o.drawn_walk_ready=1;
    d=tick(88,0,16384);CHECK(d.kind==W_NATIVE&&d.native_state==2);
    CHECK(ls_flow_turn(65530,4,1,.12f)==10&&ls_flow_turn(4,65530,1,.12f)==-10);
    CHECK(ls_flow_turn(0,16384,1,.12f)==1252&&ls_flow_turn(0,49152,1,.09f)==-939);
    CHECK(ls_flow_turn(0,16384,.5f,.12f)==626&&ls_flow_turn(0,16384,0,.12f)==0);
    CHECK(ls_flow_side(16384,0)==0&&ls_flow_side(16384,1)==239&&ls_flow_side(16384,7)==8192);
    CHECK(ls_flow_side(-32768,7)==-16384&&ls_flow_side(-32768,14)==-32768);
    for(unsigned i=0;i<2;i++){
        unsigned m=i?W_DRAW_DOUBLE:W_SILK;
        active(m,264,W_IAI_REDRAW);s.turn_delta=16384;s.turn_duration=16;
        o.base.animation_frame=2;o.base.sample_sequence++;
        CHECK(w_rotation(&s,&o,&aimed)&&aimed==2086);
        o.base.animation_frame=9;o.base.sample_sequence++;
        CHECK(w_rotation(&s,&o,&aimed)&&aimed==16384&&!s.turn_duration);
    }
    CHECK(ls_flow_entry(-32768,1)==0&&ls_flow_entry(-32768,2)==-2086&&ls_flow_entry(-32768,17)==-32768);
    CHECK(ls_flow_entry(-3640,2.5f)==-3129&&ls_flow_entry(3640,3)==3640);
    CHECK(!ls_flow_reverse(0,24576)&&ls_flow_reverse(0,24577)&&ls_flow_reverse(0,32768));
    CHECK(ls_flow_tail(80,268,2,0)&&!ls_flow_tail(80,268,1,0));
    CHECK(ls_flow_tail(25,285,3,4)&&!ls_flow_tail(25,285,2,4));
    for(unsigned n=12;n<=15;n++){
        CHECK(ls_flow_tail(n,1280+403,2,0)&&ls_flow_tail(n,268,2,0));
        CHECK(!ls_flow_tail(n,267,1,0)&&!ls_flow_tail(n,1280+403,2,2));
        CHECK(ls_grip_hit(n,267,1,0,0)&&ls_grip_hit(n,1683,2,0,0));
    }
    CHECK(!ls_flow_tail(80,1683,2,0)&&!ls_grip_hit(80,1683,2,0,0));
    CHECK(ls_flow_tail(119,263,1,4)&&ls_flow_tail(120,272,1,4));
    CHECK(!ls_flow_tail(4,261,1,2)&&!ls_flow_tail(5,265,2,4));
    CHECK(ls_grip_hit(4,270,1,2,0)&&ls_grip_hit(5,276,1,2,0));
    CHECK(!ls_grip_hit(119,263,1,4,5)&&!ls_grip_hit(120,272,1,4,4));
    CHECK(ls_flow_tail(2,272,2,0)&&ls_flow_tail(3,263,2,0));
    CHECK(ls_flow_tail(17,1635,3,0)&&!ls_flow_tail(17,274,2,0));
    float hf=70;
    CHECK(ls_hit_slot(12,267,1,0,1,0,&hf)==406&&hf==0);
    hf=122;CHECK(ls_hit_slot(4,262,2,4,1,0,&hf)==419&&hf==122);
    hf=128;CHECK(ls_hit_slot(5,265,2,4,0,0,&hf)==420&&hf==128);
    CHECK(!ls_hit_slot(5,265,1,4,0,0,&hf)&&!ls_hit_slot(4,262,2,2,1,0,&hf));
    hf=46;CHECK(ls_hit_slot(119,263,1,4,1,4,&hf)==421&&hf==54);
    hf=92;CHECK(ls_hit_slot(119,263,1,4,0,4,&hf)==422&&hf==108);
    hf=76;CHECK(ls_hit_slot(120,272,1,4,1,5,&hf)==423&&hf==91);
    hf=38;CHECK(ls_hit_slot(120,272,1,4,0,5,&hf)==424&&hf==45.5f);
    LsRecovery tail={0};ls_flow_sample_tail(&tail,ML_X,1,1);ls_flow_sample_tail(&tail,ML_X,3,2);
    CHECK(tail.edge==ML_X);ls_flow_sample_tail(&tail,ML_X,1,3);CHECK(!tail.edge);
    ls_flow_sample_tail(&tail,0,1,4);ls_flow_sample_tail(&tail,ML_A,1,5);
    ls_flow_sample_tail(&tail,0,1,6);CHECK(!tail.edge);
    /* A new partner can replace a buffered roll until the roll commits.
     * The chord's own window starts when its second key arrives. */
    poke();tick(25,ML_B,-1);CHECK(s.rise_pending);
    tick(27,ML_B|ML_R,-1);d=tick(32,0,-1);CHECK(d.move==W_SHEATHE);
    poke();tick(21,ML_R,-1);tick(22,ML_R|ML_A,-1);
    d=tick(34,0,-1);CHECK(d.move==W_FORESIGHT);
    poke();tick(22,ML_R,-1);tick(23,0,-1);tick(25,ML_R,-1);
    for(unsigned f=26;f<=34;f++)d=tick(f,0,-1);
    CHECK(d.kind==W_NATIVE&&d.native_action==16);
    active(W_FORESIGHT,w_clip(140)->slot,140);
    tick(149,ML_X,-1);d=tick(151,ML_A,-1);CHECK(d.kind==W_KEEP&&!s.rise_pending);
    /* No late B+R changes a roll that is already in motion. */
    poke();d=tick(34,ML_B,-1);CHECK(d.kind==W_ROLL);
    o.state=1;o.base.native_action=6;o.base.motion=0x500+RISE_ROLL_FRONT_SLOT;
    o.base.bind_generation++;o.evade_attacks=1;d=tick(1,ML_R|ML_B,-1);
    CHECK(d.kind==W_KEEP&&!s.rise_pending);
    active(W_BIG,w_clip(308)->slot,308);s.counter_success=s.iai_counter_hit=1;
    d=tap(70,ML_R,16384);d=tick(76,0,16384);
    CHECK(d.kind==W_NATIVE&&d.native_action==WORLD_DIVIDING_REQUEST&&d.heading==10922);
    active(W_BIG,w_clip(308)->slot,308);s.counter_success=s.iai_counter_hit=1;o.blue_scroll=1;
    d=tap(70,ML_R,16384);d=tick(76,0,16384);
    CHECK(d.kind==W_NATIVE&&d.native_action==26&&d.heading==10922);
    active(W_BIG,w_clip(308)->slot,308);s.counter_success=s.iai_counter_hit=1;
    d=tap(70,ML_X,49152);d=tick(76,0,49152);
    CHECK(d.kind==W_NATIVE&&d.native_action==0&&d.flow_steer&&d.turn_heading==49152);
    CHECK(d.start==0&&d.blend==20);
    reset(0,273);o.state=2;o.evade_gait_slot=RISE_EVADE_WALK_FORWARD_SLOT;
    tick(4,ML_X,16384);tick(5,0,16384);d=tick(6,0,16384);
    CHECK(d.kind==W_NATIVE&&d.native_action==0&&d.flow_steer&&d.turn_heading==16384);
    CHECK(d.start==0);
    /* TDB71 see / splitai and the fifth update of spirit links. */
    poke();tick(21,ML_R|ML_A,49152);
    for(int i=22;i<=34;i++)d=tick(i,0,-1);
    CHECK(d.move==W_FORESIGHT);
    poke();tick(24,ML_B,-1);tick(25,0,-1);tick(27,ML_R,-1);
    for(int i=28;i<=34;i++)d=tick(i,0,-1);
    CHECK(d.kind==W_ROLL);
    reset(16,104);tick(60,ML_R,-1);
    for(int i=61;i<=64;i++)d=tick(i,0,-1);
    CHECK(!d.kind);
    d=tick(65,0,-1);CHECK(d.kind==W_NATIVE&&d.native_action==23);
    reset(23,106);tick(54,ML_R,-1);
    for(int i=55;i<=58;i++)d=tick(i,0,-1);
    CHECK(!d.kind);
    d=tick(59,ML_A,-1);CHECK(d.move==W_FORESIGHT);
    /* Cmd5 is not a blanket -5 on StartFrame: require actual progress. */
    poke();tick(16,ML_R|ML_A,-1);
    for(int i=17;i<=34;i++)d=tick(i,0,-1);
    CHECK(!d.kind&&!s.rise_pending);
    poke();tick(21,ML_R|ML_A,-1);
    for(int i=0;i<5;i++)tick(21,0,-1);
    tick(22,0,-1);d=tick(34,0,-1);CHECK(!d.kind);
    poke();tick(21,ML_R|ML_A,-1);
    for(int i=0;i<4;i++)tick(21,0,-1);
    tick(22,0,-1);d=tick(34,0,-1);CHECK(d.move==W_FORESIGHT);
    poke();tick(17,ML_R,-1);tick(18,0,-1);tick(21,ML_A,-1);
    tick(22,0,-1);d=tick(34,0,-1);CHECK(d.move==W_FORESIGHT);
    poke();tick(21,ML_R|ML_A,-1);o.flow_blocked=1;
    tick(22,0,-1);o.flow_blocked=0;d=tick(34,0,-1);CHECK(!d.kind);
    poke();tick(21,ML_R|ML_A,-1);o.base.bind_generation++;
    tick(22,0,-1);d=tick(34,0,-1);CHECK(!d.kind);
    poke();tick(21,ML_R|ML_A,-1);tick(22,0,-1);
    tick(25,ML_R,-1);for(int i=26;i<=34;i++)d=tick(i,0,-1);
    CHECK(d.kind==W_NATIVE&&d.native_action==16);
    reset(16,104);tick(60,ML_R,-1);
    for(int i=61;i<=64;i++)tick(i,0,-1);
    d=tick(65,ML_B,-1);CHECK(d.move==W_SHEATHE);
    reset(16,104);o.base.gauge=14;d=tap(60,ML_R,-1);CHECK(!d.kind);
    reset(23,106);o.base.gauge=19;d=tap(54,ML_R,-1);CHECK(!d.kind);
    reset(23,106);d=tap(54,ML_R,-1);CHECK(d.native_action==WORLD_DIVIDING_REQUEST);
    reset(23,106);o.blue_scroll=1;d=tap(54,ML_R,-1);CHECK(d.native_action==26);
    /* The request stays on its source carrier across a freeze. */
    reset(16,104);tick(40,ML_R,-1);
    for(int i=0;i<5;i++)tick(40,0,-1);
    d=tick(56,0,-1);CHECK(!d.kind&&!s.rise_pending);
    reset(16,104);tick(60,ML_R,-1);
    o.state=1;o.flow_idle=1;o.base.eligible=0;o.base.native_action=0;
    o.base.motion=1280+32;o.base.bind_generation++;
    for(int i=0;i<=5;i++){d=tick(i,0,-1);CHECK(!d.kind);}
    d=tick(6,ML_R,-1);CHECK(d.kind==W_NATIVE&&d.native_action==16);
    poke();tick(20,ML_R,-1);tick(21,0,-1);o.base.bind_generation++;
    tick(22,ML_A,-1);for(int i=23;i<=34;i++)d=tick(i,0,-1);
    CHECK(d.move!=W_FORESIGHT);
    reset(23,106);tick(54,ML_R,-1);tick(55,0,-1);
    o.base.simulation_delta=5;d=tick(60,ML_A,-1);CHECK(d.move!=W_FORESIGHT);
    reset(WORLD_DIVIDING_ACTION,WORLD_DIVIDING_STILL_SLOT);
    tick(60,ML_R,-1);for(int i=61;i<=64;i++)d=tick(i,0,-1);
    CHECK(!d.kind);
    d=tick(65,0,-1);CHECK(d.native_action==WORLD_RECKONING_ACTION);
    reset(WORLD_DIVIDING_ACTION,WORLD_DIVIDING_STEP_SLOT);
    o.base.gauge=24;d=tap(76,ML_R,-1);CHECK(!d.kind);
    /* A low landing's own F2 pre-window, without a carry from the air. */
    reset(0,32);
    for(int i=1;i<=12;i++){
        o.base.animation_frame=i;o.base.sample_sequence++;
        o.base.held=i==1?(ML_R|ML_A):0;
        w_keys_tick(&s.keys,&o.base);
        d=flow_input(&s,&o,RISE_LAND_LOW,o.base.held,i,0);
        if(i<12)CHECK(!d.kind);
    }
    CHECK(d.move==W_FORESIGHT);
    LsPivot pivot={0};
    CHECK(ls_pivot_rate(&pivot,0,16384,1,1)==1.f);
    CHECK(ls_pivot_rate(&pivot,0,32768,1,0)==1.f);
    CHECK(ls_pivot_rate(&pivot,0,32768,1,1)<.49f);
    CHECK(ls_pivot_rate(&pivot,63450,0,1,1)==1.f&&!pivot.age);
    for(int n=1;n<=2;n++){
        float length=0.f;
        for(int i=0;i<43*n;i++){
            unsigned old=i<16*n?32768-i*2048/n:0;
            float pace=ls_pivot_rate(&pivot,old,0,1.f/n,1);
            length+=pace*(4.f/51.f)/n;
            if(i==16*n-1)CHECK(length>.283f&&length<.284f);
        }
        CHECK(length>1.985f&&length<1.986f&&!pivot.age);
        CHECK(ls_pivot_rate(&pivot,0,0,1,1)==1.f);
    }
    /* 1884 -> 1869. MOT41 turns back after F16 and ends on F54. */
    LsDashPivot dash={0};
    ls_dash_tick(&dash,0,16384,1,1);CHECK(!dash.pending&&!dash.frame);
    ls_dash_tick(&dash,0,32768,1,0);CHECK(!dash.pending&&!dash.frame);
    ls_dash_tick(&dash,0,32768,1,1);CHECK(dash.pending&&dash.frame==1.25f&&dash.dz>0);
    ls_dash_tick(&dash,63450,0,1,1);CHECK(!dash.pending&&!dash.frame);
    for(int n=1;n<=2;n++){
        float x=0,z=0;
        int i=0;
        do{
            ls_dash_tick(&dash,i?49152:16384,49152,1.f/n,1);
            CHECK(dash.pending&&dash.weight>0&&dash.weight<=1);
            x+=dash.dx;z+=dash.dz;
            if(++i==8*n)CHECK(dash.weight==1.f&&z>72&&z<73);
            if(i==16*n)CHECK(dash.dz<0&&z>78&&z<79);
        }while(dash.frame<54.f&&i<100);
        CHECK(i==(n==1?44:87)&&x>.79f&&x<.81f&&z< -103&&z> -111);
        ls_dash_tick(&dash,49152,49152,1,1);CHECK(!dash.pending&&!dash.frame);
    }
    ls_dash_tick(&dash,0,32768,1,1);ls_dash_tick(&dash,64000,32768,1,0);
    CHECK(!dash.pending&&!dash.frame);
    LsDashPivot last={0};
    ls_dash_tick(&last,49152,16384,1,1);
    CHECK(last.tail==0&&ls_dash_forward(&last,-13.f)==-10.f);
    last.frame=53.75f;
    ls_dash_tick(&last,16384,16384,1,1);
    CHECK(last.frame==54&&last.tail>7.32f&&last.tail<7.33f);
    CHECK(ls_dash_forward(&last,0)==last.tail);
    /* Quest 636: the first face allows the pivot; the next one does not. */
    CHECK(ls_dash_level(1.f)&&ls_dash_level(.99916f)&&ls_dash_level(.999f));
    CHECK(!ls_dash_level(.99897f)&&!ls_dash_level(.84065f)&&!ls_dash_level(1.01f));
    LsDashPivot near={0};
    ls_dash_tick(&near,16384,49152,1,ls_dash_level(.99916f));
    CHECK(near.pending&&near.frame==1.25f);
    ls_dash_tick(&near,14298,49152,1,ls_dash_level(.99897f));
    CHECK(!near.pending&&!near.frame);
    printf("%u LS flow checks passed\n",checks);
}
