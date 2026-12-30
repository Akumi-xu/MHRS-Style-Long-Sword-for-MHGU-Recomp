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
        {0.000000f,0.000000f},
        {-1.625310f,7.645559f},
        {-2.843394f,15.616941f},
        {-3.663612f,24.173164f},
        {-3.773111f,33.198214f},
        {-3.427851f,42.025447f},
        {-3.331653f,49.923491f},
        {-3.721560f,57.421923f},
        {-4.612239f,64.094305f},
        {-5.794939f,68.999815f},
        {-6.892943f,72.363472f},
        {-7.930327f,74.687672f},
        {-8.759855f,76.273394f},
        {-9.213018f,77.415991f},
        {-9.327872f,78.068924f},
        {-9.442726f,78.721857f},
        {-9.399120f,78.931808f},
        {-9.355513f,79.141760f},
        {-8.983724f,79.042959f},
        {-8.611935f,78.944159f},
        {-7.938106f,78.376198f},
        {-7.133489f,77.203417f},
        {-6.182821f,75.302553f},
        {-5.052458f,72.550511f},
        {-3.922094f,69.798470f},
        {-2.732867f,66.528368f},
        {-1.546228f,62.652040f},
        {-0.418445f,58.313894f},
        {0.286979f,53.495812f},
        {0.992403f,48.677731f},
        {1.209108f,43.689239f},
        {1.425814f,38.700747f},
        {1.574515f,33.626890f},
        {1.723217f,28.553033f},
        {2.158100f,23.582602f},
        {2.592984f,18.612170f},
        {3.027867f,13.641739f},
        {3.322907f,8.372533f},
        {3.617947f,3.103328f},
        {3.671527f,-2.434516f},
        {3.725106f,-7.972360f},
        {3.506014f,-13.837385f},
        {3.081123f,-20.034337f},
        {2.489567f,-26.643884f},
        {1.898010f,-33.253431f},
        {1.323321f,-40.385258f},
        {0.748631f,-47.517085f},
        {0.399883f,-55.012393f},
        {0.051135f,-62.507701f},
        {-0.018874f,-70.131028f},
        {-0.088883f,-77.754354f},
        {0.066956f,-85.030925f},
        {0.222794f,-92.307496f},
        {0.477482f,-98.099756f},
        {0.799050f,-103.453732f},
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
