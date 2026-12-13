#include "aura_keys.h"
static void aura_emit(void *a,const unsigned short *keys,unsigned n,const float *p){
    for(unsigned i=0;i<n;i++)if(keys[i])stock_body_emit(a,keys[i],p,0);
}
#ifdef STD_AZURE
#include "std_azure.inc"
#endif
static void aura_update(void *a,const float *b,const float *cog,float f,int active){
#ifdef STD_AZURE
    azure_update(a,b,cog,f,active);
#else
    if(sv.aura.tail){
        if(!active||!cog||(world.move!=W_BIG&&world.move!=W_SMALL&&world.move!=W_SHEATHE))sv.aura.tail=0;
        else if(world.move!=W_SHEATHE){
            unsigned t=(unsigned)((world_elapsed-sv.aura.fade_start)*60.f+.005f);
            if(t>=22)sv.aura.tail=0;
            else if(t>=sv.aura.tail){
                aura_emit(a,aura_fade[t],1,sv.aura.anchor);
                sv.aura.tail=t+1;
            }
        }
    }
#endif
    if(!active||!cog){sv.aura.hold=0;return;}
    unsigned src=world.source;
    int charging=world.move==W_SACRED&&(src==W_SACRED_CHARGE||
        src==W_SACRED_CHARGE_LOOP||w_sacred_is_step(src));
    unsigned level=charging?world.sacred_charge:0;
    if(level!=sv.aura.hold){
        sv.aura.hold=level;sv.aura.born=world_elapsed;sv.aura.next=0;
    }
    if(level&&level<=3){
        float time=(world_elapsed-sv.aura.born)*60.f;
        if(time<0)return;
        unsigned age=(unsigned)(time+.005f);
        if(age<sv.aura.next)return;
        sv.aura.next=age+1;
        const unsigned short (*keys)[1]=level==1?aura_hold1:level==2?aura_hold2:aura_hold3;
        unsigned tick=age%30;
        aura_emit(a,keys[tick],1,cog+12);
        if(age>=30&&tick<22)aura_emit(a,keys[tick+30],1,cog+12);
        if(!tick&&age<=60)log_event("std_hold",level,age,keys[tick][0],src);
        return;
    }
#ifndef STD_AZURE
    if(world.move==W_SHEATHE&&b){
        int fast=world.slot==WORLD_IAI_SHEATHE_FAST_SLOT;
        if(f>=(fast?11:45)&&!(sv.aura.events&1)){
            sv.aura.events|=1;
            float p[3];
            for(unsigned j=0;j<3;j++)p[j]=b[12+j]+35*b[8+j];
            if(f<(fast?14:48))aura_emit(a,aura_start[0],1,p);
        }
        if(f<(fast?36:73))return;
        float p[3];
        for(unsigned j=0;j<3;j++)p[j]=b[12+j]+15*b[8+j];
        if(!(sv.aura.events&2)){
            sv.aura.events|=2;sv.aura.fade_start=sv.aura.born=world_elapsed;sv.aura.next=0;
            for(unsigned j=0;j<3;j++)sv.aura.anchor[j]=p[j];
            log_event("std_sheath",world.slot,(unsigned)f,fast,0);
        }
        unsigned t=(unsigned)((world_elapsed-sv.aura.born)*60.f+.005f);
        if(t>=22||t<sv.aura.next)return;
        sv.aura.tail=sv.aura.next=t+1;
        if(t<18)aura_emit(a,aura_blade[t],5,p);
        aura_emit(a,aura_fade[t],1,sv.aura.anchor);
    }else
#endif
    if(world.move==W_SILK&&src==W_TEMPERED){
        if(f>=21&&f<37&&sv.charged){
            unsigned t=(unsigned)(f-21);
            if(t>=sv.aura.next){
                sv.aura.next=t+1;
                aura_emit(a,aura_guard[t],3,sv.wrist);
                if(!t)log_event("std_guard_light",src,t,sv.charged,0);
            }
        }
        if(f>=1&&f<9&&!sv.aura_started){
            sv.aura_started=1;sb_begin(a,300);
        }
    }else if(world.move==W_FORESIGHT&&world.foresight_gauge&&f>=8&&f<46){
        unsigned t=(unsigned)f;
        if(t>=sv.aura.next){
            sv.aura.next=t+1;
            aura_emit(a,aura_mist[t],1,cog+12);
        }
    }
}
