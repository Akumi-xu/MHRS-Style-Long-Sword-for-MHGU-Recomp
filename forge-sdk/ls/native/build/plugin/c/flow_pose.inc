/* Visual-only support on the local 19-joint GU hunter. Reuse the shared
   two-bone solver in its standalone mode, without the other mod's gait. */
#include "flow_hit.h"
#define B(a,o) FIELD(uint8_t,a,o)
#define H(a,o) FIELD(uint16_t,a,o)
#define F(a,o) FIELD(float,a,o)
#define W(a,o) FIELD(Word,a,o)
typedef Word U;
typedef struct { float v[4]; } Vec;
typedef struct { Word type,flags[3]; Vec value; Word tail; } Row;
static float smooth(float x){return x<0?0:x>1?1:x*x*(3.f-2.f*x);}
static float positive_root(float x){
    float y;
    __asm__("vsqrt.f32 %0, %1":"=t"(y):"t"(x));
    return y;
}
static float vertical_axis(Vec q){return 1.f-2.f*(q.v[0]*q.v[0]+q.v[2]*q.v[2]);}
static Vec compose(Vec a,Vec b){
    Vec q;
    for(unsigned i=0;i<3;i++){
        unsigned j=(i+1)%3,k=(i+2)%3;
        q.v[i]=a.v[3]*b.v[i]+a.v[i]*b.v[3]+a.v[j]*b.v[k]-a.v[k]*b.v[j];
    }
    q.v[3]=a.v[3]*b.v[3]-a.v[0]*b.v[0]-a.v[1]*b.v[1]-a.v[2]*b.v[2];
    return q;
}
#define R(a,o) F(a,o)
#define heading_sin hopper_sine
#define MOBILE_ITEM_RENDERER
#include "ls_terrain.inc"
#undef MOBILE_ITEM_RENDERER
#undef heading_sin
#undef R


extern unsigned ml_ls_motion_source_slot(Word,unsigned);
static bool ls_pose_ready(Word a){
    if(!a||!sample_field_track||W(a,0x490)!=19||!W(a,0x5e0)||B(a,0x31e0))return false;
    unsigned g=H(a,ACTION_GROUP);
    if(g!=64){
        if(B(a,0x2505)||!(F(a,0x1084)>.72f&&F(a,0x1084)<.9997f))return false;
        /* Standing draw and stow. Keep the last supported leg pose
           through the outgoing bind, before GU blends into idle. */
        if(g==1){
            unsigned n=H(a,ACTION_NO),m=H(a,MAIN_MOTION),drawn=B(a,DRAWN)&1;
            if(m==0x552)return drawn&&(n==1||(!n&&H(a,0x2508)==1&&H(a,0x250c)==1));
            if(m==0x55c)return !drawn&&(n==2||(!n&&H(a,0x2508)==1&&H(a,0x250c)==2));
        }
        /* The first launch sample can still carry the last evaluated
           idle pose. Correct that support before the launch blends in. */
        if(g==1&&!H(a,ACTION_NO)){
            unsigned m=H(a,MAIN_MOTION);
            if(m==0x520)return B(a,DRAWN)&1;
            /* 1/0 phase 0 still evaluates the outgoing stop at its last
               key. GU then blends that result into idle for six ticks. */
            if(B(a,5)||m<0x500||m>=0x600)return false;
            unsigned last=ml_ls_motion_source_slot(a,m);
            return (B(a,DRAWN)&1)?last==259:last>=367&&last<=371;
        }
        if(g!=2&&!(g==1&&(H(a,ACTION_NO)==6||H(a,ACTION_NO)==13||H(a,ACTION_NO)==14))&&
           !(g==4&&H(a,ACTION_NO)==3))return false;
        /* Retain the existing run / dash slope leaves and turning starts. */
        struct FieldTrackBlend mix;
        if(field_start_mix(a,&mix)||field_run_loop_bound(a))return false;
    }
    return true;
}
static void ls_support(Word a,Row *rows,float f,bool roll,unsigned slot){
    float weight=smooth((.9997f-F(a,0x1084))/.014f);
    if(roll)weight*=1.f-smooth((f-7.f)/5.f)+smooth((f-28.f)/9.f);
    /* GU blends in the last pose after computing the local joints.
       Only bias the solver, never write the pelvis or the floor. */
    float reserve=roll?10.f*(1.f-smooth((f-7.f)/6.f)):
        slot==259?(8.f+10.f*smooth((.98f-F(a,0x1084))/.06f))*(1.f-smooth((f-13.f)/6.f)):
        (slot==32||slot==82||slot==92)?0.f:slot==93?3.8f:11.f*(1.f-smooth((f-7.f)/7.f));
    /* At a triangle boundary the support normal can steepen after
       sampling MOT2. Reserve a small clearance only on sloped draws. */
    if(slot==82)reserve=2.f*smooth((.995f-F(a,0x1084))/.06f);
    /* On the first uphill stride after the short climb, GU blends
       the trailing foot through the slope as stop 259 starts at F10.
       Give that outgoing foot room before the stop takes over. */
    if(slot==93&&H(a,0x2508)==1&&H(a,0x250c)==137&&f>23.f&&f<37.f){
        unsigned yaw=H(a,0xfec);
        float up=F(a,0x1080)*hopper_sine(yaw)+F(a,0x1088)*hopper_sine(yaw+16384);
        reserve+=10.f*smooth((up-.22f)/.14f)*smooth((f-23.f)/5.f)*(1.f-smooth((f-32.f)/5.f));
    }
    rows[1].value.v[1]-=weight*reserve;
    support_feet(a,rows,weight,true);
}
static void ls_mixed_support(Word a,struct FieldSlopeRow *mix,Word *used,float frame){
    if(!(F(a,0x1084)>.72f&&F(a,0x1084)<.9997f))return;
    Row rows[20]={0};
    for(unsigned i=0;i<20;i++)if(i<2||i>=14){
        if(!used[i+1])return;
        for(unsigned k=0;k<4;k++)rows[i].value.v[k]=mix[i+1].value.axes[k];
    }
    ls_support(a,rows,frame,false,field_gait.source);
    for(unsigned i=14;i<20;i++)for(unsigned k=0;k<4;k++)mix[i+1].value.axes[k]=rows[i].value.v[k];
}
static Word ls_pose(Call native,Word a,Word b,Word c,Word d){
    unsigned m=H(a,MAIN_MOTION),n=H(a,ACTION_NO),hit=H(a,ACTION_GROUP)==64;
    Word bank=field_actor_bank(a),cache=W(a,0x5e0);
    float f=F(a,FIELD_DRAW_FRAME);
    if(!bank||m>=0x600||!(f>=0&&f<1000))return native(a,b,c,d);
    unsigned slot=0,roll=0;
    if(hit){
        slot=ls_hit_slot(n,m,B(a,5),B(a,0x2505),B(a,DRAWN)&1,H(a,0x2508)==64?H(a,0x250c):0,&f);
    }else if(m>=0x500){
        slot=ml_ls_motion_source_slot(a,m);
        roll=(slot>=47&&slot<=50)||slot==432;
        if(!roll&&slot!=32&&slot!=82&&slot!=92&&slot!=93&&!(slot>=256&&slot<=259)&&slot!=275&&slot!=276&&
           !(slot>=362&&slot<392)&&!(slot>=285&&slot<=287))return native(a,b,c,d);
    }
    if(!slot||H(bank,6)<=slot)return native(a,b,c,d);
    Word clip=W(bank,8+4*slot),res=W(a,0xf04+4*(m>>8)),origin=res?W(res,0x64):0;
    if(!clip||W(clip,4)!=21||!origin||H(origin,6)<=(m&255))return native(a,b,c,d);
    /* Older overlays contain short knockdowns in these same slots. */
    if(hit&&slot>=419&&slot<=424){
        unsigned frames=slot==419?123:slot==420?129:slot<=422?109:92;
        if(W(clip,8)!=frames)return native(a,b,c,d);
    }
    Word active=W(origin,8+4*(m&255)),donor=W(clip,0);
    if(!active||!donor||!W(active,0)||!W(clip,8)||(!hit&&active!=clip))return native(a,b,c,d);
    Word table=W(active,0),end=table+36*W(active,4);
    if(f>W(clip,8)-1)f=W(clip,8)-1;
    Row rows[20]={0};
    struct FieldTrackCursor *ptr[20]={0},saved[20];
    unsigned count=0;
    for(unsigned j=0;j<19;j++)for(unsigned u=0;u<2;u++){
        struct FieldTrackCursor *cur=(void*)(uintptr_t)(cache+j*0x34+u*16);
        Word r=cur->row;
        if(r<table||r>=end||(r-table)%36)continue;
        for(unsigned i=0;i<20;i++){
            Word row=donor+36*(1+i);
            if(ptr[i]||(W(r,0)>>8)!=(W(row,0)>>8))continue;
            if(!hit&&i>=2&&i<14)continue;
            struct FieldTrackValue v;
            if(B(row,0)==1||B(row,0)==2){
                for(unsigned k=0;k<4;k++)v.axes[k]=F(row,16+4*k);
            }else if((B(row,0)==6||B(row,0)==3)&&W(row,12))v=field_sample_track(row,f);
            else return native(a,b,c,d);
            for(unsigned k=0;k<4;k++)rows[i].value.v[k]=v.axes[k];
            rows[i].type=u?1:2;
            ptr[i]=cur;count++;break;
        }
    }
    if(count!=(hit?20:8))return native(a,b,c,d);
    if(!hit)ls_support(a,rows,f,roll,slot);
    for(unsigned i=hit?0:14;i<20;i++){
        saved[i]=*ptr[i];ptr[i]->row=(Word)(uintptr_t)&rows[i];
    }
    Word result=native(a,b,c,d);
    for(unsigned i=hit?0:14;i<20;i++)*ptr[i]=saved[i];
    return result;
}
#undef W
#undef B
#undef H
#undef F
