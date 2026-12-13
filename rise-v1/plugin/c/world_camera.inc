/* Source Iai trigger31 requests an absolute camera turn twice (20/37).
 * World camera150/340 telemetry proves positive pitch raises its eye, while
 * GU camera9d8 lowers it; target pitch therefore maps to -3degrees here.
 * GU yaw describes look->eye rather than eye->look, hence the half turn.
 * Source nearest-main-bone selection currently uses GU posed bones: a rig
 * adaptation, pending per-monster semantic main-bone mapping.
 */
static void (*world_original_camera)(void *);
static unsigned world_camera_actor,world_camera_epoch,world_camera_seen;
static unsigned world_camera_sample,world_camera_active,world_camera_object;
static unsigned world_camera_origin[2];
static int world_camera_delta[2];
static float world_camera_age,world_camera_duration;

#if ML_WORLD_STYLE_ENHANCED
enum { WORLD_SACRED_CAMERA_FRAMES=20, WORLD_SACRED_CAMERA_SHIFT=30 };
static void (*world_original_sacred_camera_update)(void *);
static struct {
    void *actor,*scope;
    unsigned epoch,sample,applied,seen;
    float age,original_depth;
} world_sacred_camera;

static void world_sacred_camera_begin(void *a)
{
    world_sacred_camera.actor=a;world_sacred_camera.epoch=byte(a,AREA);
    world_sacred_camera.sample=sample_sequence;world_sacred_camera.age=0;
    world_sacred_camera.seen=0;
}

static void world_sacred_camera_apply(void *camera)
{
    void *a=world_sacred_camera.actor;
    if(world_sacred_camera.scope!=camera||!a)return;
    if(world.move!=W_SACRED||world.source!=W_SACRED_MANUAL||
       word(camera,0x85c)!=(u32)(uptr)a||!local_guild(a)||
       byte(a,AREA)!=world_sacred_camera.epoch||(int16_t)u16(a,HP)<=0){
        world_sacred_camera.actor=0;
        return;
    }
    if(world_sacred_camera.sample!=sample_sequence){
        float dt=real(a,0x1c);
        world_sacred_camera.sample=sample_sequence;
        if(world_sacred_camera.seen&&dt>0&&dt<30)world_sacred_camera.age+=dt;
    }
    if(world_sacred_camera.age>=WORLD_SACRED_CAMERA_FRAMES){
        world_sacred_camera.actor=0;
        log_event("world_sacred_camera_done",(u32)(uptr)a,sample_sequence,0,0);
        return;
    }
    /* The normal camera update reads the local Z distance after 23d80.
     * Apply the source dolly there and let GU build its own view matrix. */
    float distance=real(camera,0x998),magnitude=distance<0?-distance:distance;
    if(!(magnitude>WORLD_SACRED_CAMERA_SHIFT&&magnitude<10000))return;
    float t=1-world_sacred_camera.age/WORLD_SACRED_CAMERA_FRAMES;
    float shift=WORLD_SACRED_CAMERA_SHIFT*t*t;
    world_sacred_camera.original_depth=distance;
    set_real(camera,0x998,distance+(distance<0?shift:-shift));
    if(!world_sacred_camera.seen)
        log_event("world_sacred_camera",(u32)(uptr)a,(u32)(uptr)camera,(u32)(shift*1000),sample_sequence);
    world_sacred_camera.applied=world_sacred_camera.seen=1;
}

#include "std_kick_camera.inc"
#include "std_shake.inc"
static void world_sacred_camera_update(void *camera)
{
    if(!world_sacred_camera.actor){world_original_sacred_camera_update(camera);std_kick_camera(camera);shake_camera(camera);return;}
    world_sacred_camera.scope=camera;
    world_sacred_camera.applied=0;
    world_original_sacred_camera_update(camera);
    if(world_sacred_camera.applied)set_real(camera,0x998,world_sacred_camera.original_depth);
    world_sacred_camera.scope=0;
    std_kick_camera(camera);shake_camera(camera);
}
#endif

static unsigned world_direction(float x,float z)
{
    float ax=x<0?-x:x,az=z<0?-z:z;
    unsigned lo=0,hi=16384;
    while(hi-lo>1){
        unsigned mid=(lo+hi)/2;
        if(world_sin(mid)*az<world_sin(mid+16384)*ax)lo=mid;else hi=mid;
    }
    unsigned n=(lo+hi)/2;
    if(z<0)n=32768-n;
    return (x<0?65536-n:n)&65535;
}
#if ML_WORLD_STYLE_ENHANCED
/* MOT155 training captures: the first blade impact turns the camera while the
 * hunter travels past the impact. Keep the contact in world space and hand
 * the orbit back to the native camera as the short adjustment settles. */
static struct {
    void *actor;
    unsigned bind,area,active,sample;
    float point[3],age;
    unsigned goal[2];
} rise_iai_turn;

static void rise_iai_camera_contact(void *a,const float *point)
{
    if(!local_guild(a) || !world_bound || u16(a,MOTION)!=0x500+world.slot ||
       (rise_iai_turn.actor==a && rise_iai_turn.bind==bind_generation))return;
    for(unsigned k=0;k<3;++k)
        if(!(point[k]>-1000000.f && point[k]<1000000.f))return;
    rise_iai_turn.actor=a;
    rise_iai_turn.bind=bind_generation;
    rise_iai_turn.area=byte(a,AREA);
    rise_iai_turn.active=1;
    rise_iai_turn.age=0;
    rise_iai_turn.sample=sample_sequence-1;
    for(unsigned k=0;k<3;++k)rise_iai_turn.point[k]=point[k];
    log_event("rise_iai_camera_contact",(unsigned)real(a,FRAME),word(point,0),word(point,4),word(point,8));
}

static void rise_iai_camera_turn(void *camera)
{
    if(!rise_iai_turn.active)return;
    void *a=rise_iai_turn.actor;
    if((uptr)a!=word(camera,0x85c))return;
    if(!local_guild(a) || world.move!=W_BIG || bind_generation!=rise_iai_turn.bind ||
       byte(a,AREA)!=rise_iai_turn.area || (short)u16(a,HP)<=0 || !world_bound ||
       u16(a,ACTION)!=w_action(W_BIG) || u16(a,MOTION)!=0x500+world.slot){
        rise_iai_turn.active=0;
        return;
    }
    if(rise_iai_turn.sample==sample_sequence)return;
    rise_iai_turn.sample=sample_sequence;
    float dt=real(a,0x1c);
    if(!(dt>0 && dt<=6))return;
    unsigned current[2]={word(camera,0x9e0)&65535,word(camera,0x9e4)&65535};
    if(rise_iai_turn.age==0){
        rise_iai_turn.goal[0]=current[0];
        rise_iai_turn.goal[1]=current[1];
    }
    if(rise_iai_turn.age<20){
        float dx=rise_iai_turn.point[0]-real(a,0x40);
        float dz=rise_iai_turn.point[2]-real(a,0x48);
        float span=dx*dx+dz*dz;
        if(span>1){
            float horizontal;
            __asm__("vsqrt.f32 %0,%1":"=t"(horizontal):"t"(span));
            int pitch=(short)world_direction(rise_iai_turn.point[1]-real(camera,0x64),horizontal);
            if(pitch < -4551)pitch=-4551;
            if(pitch > 4551)pitch=4551;
            rise_iai_turn.goal[0]=(unsigned)pitch & 65535;
            rise_iai_turn.goal[1]=(world_direction(dx,dz)+32768)&65535;
        }
    }
    /* About 1/3 of the angular error per 60 Hz camera tick in the captures.
     * Compose the per-tick response when the native clock spans two ticks. */
    float remaining=dt,decay=1.f;
    while(remaining>=1.f){decay*=2.f/3.f;remaining-=1.f;}
    decay*=1.f-remaining/3.f;
    for(unsigned k=0;k<2;++k){
        int delta=ml_heading_delta(rise_iai_turn.goal[k],current[k]);
        unsigned next=(current[k]+(int)(delta*(1.f-decay)))&65535;
        put(camera,0x9d8+4*k,next);
        put(camera,0x9e0+4*k,next);
        put(camera,0x9e8+4*k,next);
    }
    if(rise_iai_turn.age==0)
        log_event("rise_iai_camera_turn",current[1],rise_iai_turn.goal[1],rise_iai_turn.goal[0],(u32)real(a,FRAME));
    rise_iai_turn.age+=dt;
    if(rise_iai_turn.age>=40){
        rise_iai_turn.active=0;
        log_event("rise_iai_camera_end",word(camera,0x9e4),word(camera,0x9e0),0,0);
    }
}
#endif

static void world_camera_begin(void *a)
{
    world_camera_actor=(u32)(uptr)a;world_camera_epoch=byte(a,AREA);
    world_camera_seen=world_camera_active=0;
}
static unsigned world_camera_target(void *a,unsigned *yaw)
{
    WFollow *job=world_follow+7;
    if(!job->target||job->area!=byte(a,AREA))return 0;
    void *target=world_monster(job->uid);
    if((u32)(uptr)target!=job->target||byte(target,AREA)!=job->area)return 0;
    const float *hit=job->bone<0?0:world_raw_bone(target,(unsigned)job->bone);
    if(!hit)return 0;
    int bone=world_nearest_bone(target,a);
    const float *near=bone<0?0:world_raw_bone(target,(unsigned)bone);
    float v[3],distance=0;
    for(unsigned k=0;k<3;++k){
        float p=near?near[12+k]:real(target,0x40+4*k);
        v[k]=(p+hit[12+k]+job->point[k])*.5f-real(a,0x40+4*k);
        distance+=v[k]*v[k];
    }
    if(!(distance>2500)||!(v[0]*v[0]+v[2]*v[2]>.000001f))return 0;
    unsigned direction=world_direction(v[0],v[2]);
    if(!ml_heading_delta(direction,word(a,HEADING)))return 0;
    *yaw=(direction+32768)&65535;return 1;
}
static void world_camera(void *camera)
{
    void *a=(void *)(uptr)word(camera,0x85c);
    unsigned valid=local_guild(a)&&world_camera_actor==(u32)(uptr)a&&
        world_camera_epoch==byte(a,AREA)&&(int16_t)u16(a,HP)>0;
    if(!valid)world_camera_active=0;
    else {
        if(world_camera_object!=(u32)(uptr)camera){
            world_camera_object=(u32)(uptr)camera;world_camera_active=0;
            log_event("world_camera_owner",(u32)(uptr)a,(u32)(uptr)camera,word(camera,0x9e0),word(camera,0x9e4));
        }
        unsigned fresh=world_camera_sample!=sample_sequence;float step=0;
        if(fresh){
            world_camera_sample=sample_sequence;
            float dt=real(a,0x1c)/60;
            if(dt>0&&dt<.5f){
                step=dt;
                if(world.move==W_BIG&&u16(a,STATE)==16&&u16(a,ACTION)==w_action(W_BIG)&&
                   u16(a,MOTION)==0x500+world.slot){
                    float frame=real(a,FRAME);
                    for(unsigned i=0;i<2;++i)if(!(world_camera_seen&(1u<<i))&&frame>=(i?37:20)){
                        world_camera_seen|=1u<<i;
                        unsigned yaw;
                        if(world_camera_target(a,&yaw)){
                            world_camera_origin[0]=word(camera,0x9e0)&65535;
                            world_camera_origin[1]=word(camera,0x9e4)&65535;
                            world_camera_delta[0]=ml_heading_delta((65536-546),world_camera_origin[0]);
                            world_camera_delta[1]=ml_heading_delta(yaw,world_camera_origin[1]);
                            /* Source TIML float keys0:.7 and37:.4, linear.
                             * Sample at the consumed frame, not at nominal20. */
                            world_camera_duration=w_float(world.source,W_FLOAT_CAMERA,frame);
                            world_camera_age=0;world_camera_active=1;
                            log_event("world_camera_request",(u32)(uptr)a,i,yaw,(u32)(world_camera_duration*1000000));
                        }
                    }
                }
            }
        }
        if(world_camera_active){
            float t=world_camera_age/world_camera_duration;if(t>1)t=1;
            float q=1-t;q*=q;float ease=1-q*q;
            for(unsigned k=0;k<2;++k){
                unsigned angle=(world_camera_origin[k]+(int)(world_camera_delta[k]*ease))&65535;
                put(camera,0x9e8+4*k,angle);put(camera,0x9e0+4*k,angle);put(camera,0x9d8+4*k,angle);
            }
            if(t>=1){world_camera_active=0;log_event("world_camera_done",(u32)(uptr)a,word(camera,0x9e0),word(camera,0x9e4),0);}
            /* Original samples the current clock, then advances it. The
             * read-only training trace agrees with a one-frame clock lag. */
            world_camera_age+=step;
        }
    }
    /* Keep GU's floor/obstruction constraints and eye-position calculation. */
#if ML_WORLD_STYLE_ENHANCED
    rise_iai_camera_turn(camera);
#endif
    world_original_camera(camera);
#if ML_WORLD_STYLE_ENHANCED
    world_sacred_camera_apply(camera);
#endif
}
