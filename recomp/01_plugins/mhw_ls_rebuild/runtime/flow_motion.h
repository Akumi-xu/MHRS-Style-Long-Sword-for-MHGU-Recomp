/* Heading is one unsigned turn, dt is the number of 60 Hz simulation ticks. */
#pragma once
#include <stdint.h>
static inline int ls_flow_reverse(unsigned current,unsigned target)
{
    int change=(int16_t)(target-current);
    return change>24576||change< -24576;
}
static inline int ls_flow_turn(unsigned current,unsigned target,float dt,float rate)
{
    if(!(dt>0.f&&dt<=6.f))return 0;
    int delta=(int16_t)(target-current);
    int cap=(int)(rate*dt*(65536.f/6.28318530718f)+.5f);
    return delta>cap?cap:delta< -cap?-cap:delta;
}

/* LS training take start, ticks 2179..2222. Cumulative horizontal
 * arc length, not the straight chord between the first and last pose.
 * Run 364 advances 400 GU units in 51 frames. Retiming its existing
 * track leaves stride, root, collision and all action gates together. */
typedef struct { float age; uint16_t target; } LsPivot;
static inline float ls_pivot_distance(float t)
{
    static const float path[44]={
#include "flow_motion_path.inc"
    };
    if(!(t>0.f))return 0.f;
    if(t>=43.f)return path[43]+(t-43.f)*(4.f/51.f);
    unsigned i=(unsigned)t;
    return path[i]+(path[i+1]-path[i])*(t-i);
}
static inline float ls_pivot_rate(LsPivot *p,unsigned old,unsigned aim,float dt,int allowed)
{
    /* One normal steering update of tolerance around a true reversal.
     * A release or change of intent gives control straight back to GU. */
    int drift=(int16_t)(aim-(p->age>0.f?p->target:old+32768u));
    if(!allowed||!(dt>0.f&&dt<=6.f)||drift< -939||drift>939){
        p->age=0.f;
        return 1.f;
    }
    if(!p->age)p->target=aim;
    float t=p->age;
    p->age=t+dt<43.f?t+dt:0.f;
    float rate=(ls_pivot_distance(t+dt)-ls_pivot_distance(t))*(51.f/4.f)/dt;
    return rate>0.f&&rate<1.f?rate:1.f;
}

/* A side launch follows 100:6/7. At F1, F7 and F14 the observed
 * fractions are .0146, .5 and 1 for both 90 and 180 degree starts.
 * The GU clip skips its four setup frames. Time the curve from bind. */
static inline int ls_flow_side(int delta,float age)
{
    if(!(age>0.f))return 0;
    if(age>=14.f)return delta;
    float u=age/14.f;
    return (int)((float)delta*u*u*(3.f-2.f*u)+(delta<0?-.5f:.5f));
}

/* Train 100:151 / 100:307 / 100:302. F1 is the entry pose. Aim
 * advances at about .20 rad per motion tick from F2, then locks. */
static inline int ls_flow_entry(int delta,float elapsed)
{
    if(!(elapsed>1.f))return 0;
    if(elapsed>=17.f)return delta;
    int cap=(int)((elapsed-1.f)*2086.0757f+.5f);
    return delta>cap?cap:delta< -cap?-cap:delta;
}
