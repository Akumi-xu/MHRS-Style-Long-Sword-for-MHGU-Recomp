#pragma once
/* longsword 1884 -> 1869, plc_field_000 MOT41. Horizontal root in
 * entry space relative to F0, GU units. No change to the action clock. */
typedef struct {
    float frame,dx,dz,weight,tail;
    uint16_t origin,target;
    unsigned pending;
} LsDashPivot;

static inline float ls_dash_root(float f,unsigned axis)
{
    static const float path[55][2]={
#include "flow_dash_path.inc"
    };
    if(f>=54.f)return path[54][axis];
    if(!(f>0.f))return 0.f;
    unsigned i=(unsigned)f;
    return path[i][axis]+(path[i+1][axis]-path[i][axis])*(f-i);
}
/* The dash gate and root evaluator must agree. A nearly level floor
 * still has nonzero blend weight when the facing crosses the slope. */
static inline int ls_dash_level(float ny)
{
    return ny>=.999f&&ny<=1.001f;
}
static inline void ls_dash_tick(LsDashPivot *p,unsigned old,unsigned aim,float dt,int valid)
{
    /* Same one-update stick tolerance as the sheathed run. The pivot
     * must start on an already bound dash, never a dash startup. */
    int drift=(int16_t)(aim-(p->frame>0.f?p->target:old+32768u));
    if(!valid||!(dt>0.f&&dt<=6.f)||drift< -939||drift>939||p->frame>=54.f){
        *p=(LsDashPivot){0};
        return;
    }
    if(!p->frame){p->origin=old;p->target=aim;}
    float f=p->frame,end=f+dt*1.25f;
    float next=end>54.f?54.f:end;
    p->dx=ls_dash_root(next,0)-ls_dash_root(f,0);
    p->dz=ls_dash_root(next,1)-ls_dash_root(f,1);
    /* Finish a fractional last update at the normal MOT38 rate. */
    p->tail=end>54.f?(end-54.f)*(373.5150146f/51.f):0.f;
    p->weight=next<10.f?next*.1f:1.f;
    p->frame=next;p->pending=1;
}

/* On flat 2/2 MOT365, GU scales only the actor-local forward axis.
 * dash1 fit: 1.29994 while turning, 1.29972 once aligned. Keep the
 * fractional MOT38 remainder in native units after the F54 endpoint. */
static inline float ls_dash_forward(const LsDashPivot *p,float local)
{
    return local/1.30f+p->tail;
}
