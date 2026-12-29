#pragma once
#include "world_core.h"

/* The GU damage handler can skip the weapon VM entirely. Track only
 * uninterrupted holds on the final, known phase. The four-tick limit
 * belongs to this handoff, not to attack chords on the next action. */
typedef struct {
    unsigned actor,area,drawn,action,motion,phase,held,edge,sample;
    float frame,age[5];
} LsRecovery;
enum { LS_RECOVERY_KEYS=ML_X|ML_A|ML_R|ML_B|ML_Y };
static inline int ls_flow_tail(unsigned n,unsigned motion,unsigned phase,unsigned physics)
{
    if(physics==4&&phase==3)return (n==25&&motion==285)||(n==36&&motion==287);
    if(physics==4&&phase==1)return (n==119&&motion==263)||(n==120&&motion==272);
    if(physics)return 0;
    if(phase==2){
        if(n>=12&&n<=15)return motion==268||motion==0x500+403||motion==0x500+404;
        if(n==2||n==3)return motion==(n==2?272:263);
    }
    if(phase==3&&(n==16||n==17))return motion==282||motion==0x500+355;
    if(phase==1&&n<=1)return motion==257||motion==1481||(!n&&motion==256);
    return (n==80&&motion==268&&phase==2)||
           ((n==21||n==22)&&motion==26&&phase==1)||
           (n==18&&motion==283&&phase==1);
}
static inline int ls_flow_history(unsigned n,unsigned group,unsigned previous)
{
    if(n!=119&&n!=120)return 1;
    return group==64&&previous==(n==119?4u:5u);
}
static inline void ls_flow_sample_tail(LsRecovery *r,unsigned held,float step,unsigned sample)
{
    if(r->sample==sample)return;
    unsigned fresh=held&~r->held&LS_RECOVERY_KEYS;
    r->sample=sample;
    r->held=held;
    r->edge=(r->edge&held)|fresh;
    for(unsigned i=0;i<5;i++){
        unsigned bit=1u<<i;
        if(fresh&bit)r->age[i]=0;
        else if((r->edge&bit)&&(r->age[i]+=step)>=4.f)r->edge&=~bit;
    }
}
static inline void ls_flow_handoff(WState *s,LsRecovery *r,unsigned held,unsigned sample,
                                    unsigned idle,unsigned group,unsigned previous)
{
    unsigned same=r->actor&&r->actor==s->actor&&r->area==s->epoch;
    r->actor=0;
    if(!same||!idle||!r->drawn||group!=64||previous!=r->action||sample-r->sample>1u)return;
    /* Only the live edges are re-armed. A spent R may still be physically
     * down when a new X arrives. Exclude it from held-modifier checks until
     * release, without touching the raw pad or GU's own input table. */
    unsigned edge=r->edge&held;
    s->keys.recovery_sample=edge?sample:0;
    s->keys.recovery_spent=r->held&held&LS_RECOVERY_KEYS&~edge;
    s->keys.held&=~edge;
    s->previous_held&=~edge;
    s->consumed&=~edge;
}
static inline int ls_flow_before_walk(const WState *s,unsigned sample,float stamina)
{
    /* A walk request may leave state 2 with the idle clip for one
     * update. X/A alone survive this gap as waiting keys, R needs a
     * fresh edge and a completed X+A is valid only on the current read.
     * R+X has an earlier dedicated handler accepting either state. */
    const WKeys *k=&s->keys;
    if(!k->recovery_sample||k->recovery_sample!=sample||s->move||
       (k->held&(s->previous_held|s->consumed)))return 0;
    if(k->held==ML_B)return stamina>=150.f;
    return k->held==ML_R||(k->held==(ML_X|ML_A)&&k->ready==k->held);
}
