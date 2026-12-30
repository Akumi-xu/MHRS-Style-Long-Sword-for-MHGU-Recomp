/* No GU wire PEL or draw vtable. Keep the existing virtual-input,
 * travel and voice clocks. The scene sees one immutable endpoint. */
#include "rise_travel_audio.h"
static struct {
    void *a;
    unsigned area,mode,joint,serial;
    float age,start[3],end[3],point[3];
} travel_fx;
static unsigned travel_serial;
static float travel_sound_from;
static void travel_fx_clear(void *a){
    (void)a;
    travel_fx=(__typeof__(travel_fx)){0};
    lsfx.travel=0;
}
static void travel_audio_tick(void *a,float frame){
    float from=travel_sound_from;
    travel_sound_from=frame;
#if defined(RISE_SE_DASH_CAST) && ML_WORLD_STYLE_ENHANCED
    static void *owner;
    static unsigned serial, played;
    if(owner!=a||serial!=travel_serial){
        owner=a;serial=travel_serial;played=0;
    }
    if(frame<from)return;
    /* Wirefall uses slot 72's F6/F28 cues. Keep its distinct F12 rumble. */
    unsigned recovering=travel.kind==TRAVEL_RECOVER;
    if(recovering&&travel.phase==TRAVEL_CAST&&from<12.f&&frame>=12.f)
        rise_pad_play(a,14,PAD_SWING);
    for(unsigned i=0;i<sizeof(rise_travel_cues)/sizeof(*rise_travel_cues);++i){
        const typeof(rise_travel_cues[0]) *cue=rise_travel_cues+i;
        if(cue->voice){
            if(cue->slot==travel.slot&&cue->frame>from&&cue->frame<=frame&&!(played&4u)){
                played|=4u;
                rise_hunter_voice(a,cue->request);
            }
            continue;
        }
        if(cue->slot!=travel.slot||cue->request>1||
           cue->frame<=from||cue->frame>frame||(played&(1u<<cue->request)))continue;
        unsigned request=cue->request?RISE_SE_DASH_PULL:RISE_SE_DASH_CAST;
        if(!recovering&&!cue->request)rise_pad_play(a,14,PAD_SWING);
        if(rise_extra_play_at_actor(a,request)){
            played|=1u<<cue->request;
            log_event("rise_travel_audio",(uptr)a,travel.slot,request,(unsigned)frame);
        }
    }

#endif
}
static void travel_feedback_tick(void *a,float frame,float step){
    travel_audio_tick(a,frame);
    unsigned mode=0;float age=0;
    if(travel.phase==TRAVEL_HANG){mode=3;age=travel.age;}
    else if(travel.kind==TRAVEL_RECOVER){
        if(travel.phase==TRAVEL_CAST&&frame>=12.f){mode=2;age=frame-12.f;}
        else if(travel_fx.mode==2&&travel.slot==TRAVEL_FALL_FLIGHT&&frame<(travel.air?16.f:30.f)){
            mode=2;age=travel_fx.age+step;
        }
    }else if(travel.phase==TRAVEL_CAST){
        static const unsigned start[2][3]={{7,10,10},{5,10,10}};
        unsigned begin=travel.wait&&travel.kind!=TRAVEL_AIM?(travel.kind==TRAVEL_HIGH?13:10):start[travel.air][travel.kind];
        if(frame>=begin){mode=1;age=frame-begin;}
    }else if(travel.phase==TRAVEL_PULL&&travel_fx.mode==1){mode=1;age=travel_fx.age+step;}

    if(travel_fx.a!=a||travel_fx.area!=byte(a,AREA)||travel_fx.mode!=mode||
       travel_fx.serial!=travel_serial)travel_fx_clear(a);
    if(!mode||!ls_on(a))return;
    if(!travel_fx.a){
        travel_fx.a=a;travel_fx.area=byte(a,AREA);
        travel_fx.mode=mode;travel_fx.joint=mode==1?8:12;travel_fx.serial=travel_serial;
        const float *m=world_bone(a,travel_fx.joint);
        unsigned h=u16(a,HEADING);
        for(unsigned k=0;k<3;++k){
            travel_fx.start[k]=m?m[12+k]:real(a,0x40+4*k);
            travel_fx.end[k]=travel.anchor[k];
        }
        if(mode>1){
            float forward=mode==2?600:0;
            travel_fx.end[0]=real(a,0x40)+forward*world_sin(h);
            travel_fx.end[1]=real(a,0x44)+(mode==2?250.f:217.245f);
            travel_fx.end[2]=real(a,0x48)+forward*world_sin(h+16384);
        }
    }
    float t=mode==3||age>=10?1:age*.1f;
    travel_fx.age=age;
    for(unsigned i=0;i<3;++i)travel_fx.point[i]=travel_fx.start[i]+t*(travel_fx.end[i]-travel_fx.start[i]);

    lsfx.travel=sample_sequence;
    lsfx.travelJoint=travel_fx.joint;
    lsfx.travelAge=age;
    ls_vec(lsfx.travelPoint,travel_fx.point);
}
