/* The ordinary sword uses one original-material scene pass. Missing
 * support suppresses that pass, with no guest weapon effect bank. */
#include "re_efx/scene.h"
#include "scene_packet.h"
#define LS_LEN(a) (sizeof(a)/sizeof(*(a)))
enum { LFX_CARD,LFX_LINE,LFX_FOLLOW,LFX_THREAD,LFX_GPU,LFX_SPECULAR,LFX_CLOUD };
typedef struct {ReVec p; float u,v,a;} LsPoint;
typedef struct {const LsPoint *p;const unsigned char *index;unsigned np,n;} LsGeo;
typedef struct {ReVec x,y,z,p;float uv[4];ReVec rgb;float alpha;} LsKey;
typedef struct {unsigned id,part,mesh,tex,delay,detach,start,life,uvwrap,strip,vertexAlpha;float emission,reference,depth[4];} LsMesh;
typedef struct {
    unsigned id,part,kind,socket,local,bind,release,mask,tx,frames,flags;
    unsigned n,loops,interval,delay,cap,rise[2],stay[2],fade[2],color,other;
    float rate,power,brightness,size[3],spread[3],localScale;
    ReVec pos,rot,offset;
    float roll,rollrange,spin,add[3],coef[3],growAt;
    ReVec velocity,cone;
    float speed[2],drag,gravity;
    unsigned shape;
    ReVec box,range,shapeRot;
    float angle[2];
    ReVec cloud[8];
    float streak,line[3],blink[8],depth[4];
    unsigned stops[4];
    float radius[2],radiusStep[2],radial,spinCoef;
    ReVec angles,variance,turn,turnVar;
} LsLayer;
typedef struct {float t,radius,alpha;} LsWireNode;
typedef struct {
    const LsWireNode *nodes;
    unsigned n,tx,color;
    float scale,spin,depth[4];
} LsWireMesh;
typedef struct {const LsPoint *p;const unsigned short *index;unsigned np,n;} LsFormGeo;
typedef struct {ReVec x,y,z,p;float uv[4];ReVec rgb;float alpha,power;} LsFormKey;
typedef struct {
    unsigned id,part,geom,tile,socket,at,start,life,hold,cycle,cap;
    float inherit,release,depth[4];
} LsForm;
typedef struct {ReVec rgb;float alpha;} LsGlaRank;
typedef struct {float t,blur,intensity,blend;ReVec rgb;float w;} LsRimKey;
typedef struct {unsigned id,parts,start,count,loop,appear,keep,vanish;} LsRimTrack;
#include "ls_scene_data.h"

typedef struct {
    ReVec origin[LS_ANCHORS],axis[2][3];
    float sn,cs;
    unsigned valid;
} LsPose;
typedef struct {
    unsigned id,kind,epoch,action,field,seed;
    float born,age,frame;
    ReVec point;
    LsPose start,locked;
    const unsigned char *stamps;
    unsigned taken;
    LsPose samples[LS_STAMPS];
} LsCast;
enum {LS_POOL=32,LS_MAX_PARTICLES=240,LS_CAPTURE_COUNT=96};
static struct {
    int state;
    RmSceneSubmitFnV1 submit;
    ReSceneSupport support;
    ReDraw draw;
    LsCast pool[LS_POOL];
    struct {unsigned birth;ReVec initial,fixed;} bindings[LS_LEN(ls_forms)];
    unsigned seenForm;
    LsPose pose;
    struct {
        unsigned action,stage,count,step;
        float shift;
        ReVec dust[40];
    } wire;
    unsigned epoch,sample,birth,particles,dropped,high,peak,frames,draws,keys,reported;
    unsigned drops,shortage,rejects,refused,waitIdle,rimFailed,rimLines,rimLog[3],glaLevels;
    float clock;
} ls_scene;

#include "scene_rim.inc"
static void ls_scene_shutdown(void){
    memset(&ls_scene,0,sizeof ls_scene);
    memset(&ls_equipped_rim,0,sizeof ls_equipped_rim);
}
static bool ls_prepare(void){
    if(ls_scene.state)return ls_scene.state>0;
    ls_scene.state=-1;
    RmSceneAtlasFnV1 reg=(RmSceneAtlasFnV1)cb_export(host,"rm_native_scene_atlas_v1");
    ls_scene.submit=(RmSceneSubmitFnV1)cb_export(host,"rm_native_scene_submit_v1");
    if(!reg||!ls_scene.submit||!host->asset_read||!host->asset_free){
        host->log(host,1,"Rise LS scene unavailable, Sunbreak weapon effects suppressed");return false;
    }
    int bytes=0;
    void *data=NULL;
    int rc=host->asset_read(host,"longsword.rgba",&data,&bytes);
    const uint8_t *p=data;
    if(!rc&&p&&bytes==20+LS_W*LS_H*4&&!memcmp(p,"LSX1",4)&&
       re_u(p+4)==LS_W&&re_u(p+8)==LS_H&&re_u(p+12)==LS_LEN(ls_tiles)&&re_u(p+16)==LS_ATLAS_VERSION){
        RmSceneAtlasV1 atlas={sizeof atlas,RM_SCENE_VERSION_V1,LS_W,LS_H,LS_W*LS_H*4,p+20};
        if(!reg(host,&atlas))ls_scene.state=1;
    }
    if(data)host->asset_free(data);
    host->log(host,ls_scene.state>0?1:2,ls_scene.state>0?"Rise LS Sunbreak atlas registered":
              "Rise LS missing or rejected atlas, Sunbreak weapon effects suppressed");
    return ls_scene.state>0;
}
static inline ReVec ls_vec3(const float *v){return re_vec(v[0],v[1],v[2]);}
static inline bool ls_finite(ReVec v){
    return isfinite(v.x)&&isfinite(v.y)&&isfinite(v.z)&&fabsf(v.x)<1.e6f&&fabsf(v.y)<1.e6f&&fabsf(v.z)<1.e6f;
}
static inline ReVec ls_add(ReVec a,ReVec b){return re_mad(a,b,1.f);}
static inline ReVec ls_times(ReVec a,ReVec b){return re_vec(a.x*b.x,a.y*b.y,a.z*b.z);}
static inline ReVec ls_rotate(ReVec p,const LsPose *b){
    return re_vec(p.x*b->cs+p.z*b->sn,p.y,p.z*b->cs-p.x*b->sn);
}
static inline ReVec ls_at(const LsPose *pose,unsigned socket,ReVec origin,ReVec offset){
    if(socket==LS_BLADE||socket==LS_SHEATH){
        const ReVec *axis=pose->axis[socket-LS_BLADE];
        return re_mad(re_mad(re_mad(pose->origin[socket],axis[0],offset.x),axis[1],offset.y),axis[2],offset.z);
    }
    return ls_add(socket==LS_POINT?origin:pose->origin[socket],ls_rotate(offset,pose));
}
static inline float ls_sq_dist(ReVec a,ReVec b){
    ReVec d=re_mad(a,b,-1);
    return re_dot(d,d);
}
static bool ls_read_pose(const LsPacket *p,LsPose *pose){
    if(!isfinite(p->yaw)||!isfinite(p->frame)||!isfinite(p->clock)||!isfinite(p->fieldAge)||
       p->n>LS_EVENTS||!(p->valid&(1u<<LS_COG)))return false;
    pose->valid=p->valid;
    pose->sn=sinf(p->yaw);pose->cs=cosf(p->yaw);
    for(unsigned j=0;j<LS_ANCHORS;j++){
        pose->origin[j]=ls_vec3(p->anchors[j]);
        if((pose->valid&(1u<<j))&&!ls_finite(pose->origin[j]))return false;
        if(j>=LS_COG&&ls_sq_dist(pose->origin[j],pose->origin[LS_ROOT])>520*520)
            pose->valid&=~(1u<<j);
    }
    for(unsigned i=0;i<2;i++)for(unsigned j=0;j<3;j++){
        ReVec v=ls_vec3(p->axes[i]+3*j);
        float n=re_dot(v,v);
        if(!(n>.04f&&n<16.f)||!re_normalize(&v))pose->valid&=~(1u<<(LS_BLADE+i));
        pose->axis[i][j]=v;
    }
    return (pose->valid&(1u<<LS_COG))!=0;
}
static inline bool ls_reserve(unsigned n){
    if(n<=RM_SCENE_MAX_VERTICES_V1-ls_scene.draw.n)return true;
    ls_scene.shortage++;
    return false;
}
/* Event-local samples. Keep only authored emission / unlink times, never
   an unbounded pose history or pointers to equipment. A late first read
   uses the first available pose. Duplicate reads cannot move a sample. */
static void ls_snapshot(LsCast *e,float age){
    if(!e->stamps)return;
    while(e->taken<LS_STAMPS&&e->stamps[e->taken]&&age>=e->stamps[e->taken]){
        e->samples[e->taken]=ls_scene.pose;
        e->taken++;
    }
}
static const LsPose *ls_pin_at(const LsCast *e,unsigned frame){
    if(!frame||!e->stamps)return &e->start;
    for(unsigned j=0;j<e->taken;j++)if(e->stamps[j]==frame)return e->samples+j;
    /* The issuing motion ended before that sample. Never pick up the
       current hunter or another action for an already released strip. */
    return &e->locked;
}
static bool ls_active(LsCast *e,const LsPacket *p){
    unsigned uid=e->id;
    if(!uid||p->epoch!=e->epoch)return false;
    bool same=e->action==p->action;
    float age=p->clock-e->born;
    /* Motion-attached clocks stop during hitstop. Once detached, the
       emitter and already-created particles age on simulation time. */
    if(same&&e->kind==LS_CAST&&uid!=40001&&uid!=9000&&uid!=9001&&
       uid!=2000&&uid!=2001&&uid!=2002){
        age=fmaxf(e->age,p->frame-e->frame);
        e->born=p->clock-age;
    }
    if(age<-.01f||!isfinite(age))return false;
    if(same&&(age<=7.f||uid==100))e->locked=ls_scene.pose;
    if(same||((uid==10201||uid==2021)&&(p->mode&LS_SHOW_CLICK)))ls_snapshot(e,age);
    bool detached=e->age>=7;
    e->age=fmaxf(age,0.f);
    switch(uid){
    case 10200:case 2020:return same&&(p->mode&LS_SHOW_GATHER);
    case 10201:case 2021:return (p->mode&LS_SHOW_CLICK)&&age<50;
    case 16000:return same&&(p->mode&LS_SHOW_SACRED);
    case 300:return same&&(!(p->mode&LS_SHOW_IAI)||p->frame<18)&&age<50;
    case 2000:case 2001:case 2002:return (p->mode&LS_SHOW_CHARGE)&&p->rank==uid-1999;
    case 2010:case 2011:case 2012:return (same||(p->mode&LS_SHOW_RELEASE))&&age<60;
    case 100:return age<85;
    case 500:return (same||detached)&&age<65;
    case 3011:return p->field&&p->field==e->field&&age<90;
    case 3010:return same&&(p->mode&LS_SHOW_CAST)&&age<LS_MOON_TAIL;
    case 3012:case 3005:return p->field&&p->field==e->field&&age<200;
    case 34020:return same&&(p->mode&LS_SHOW_WEB)&&age<180;
    case 34030:return same&&(p->mode&LS_SHOW_TEMPERED)&&age<LS_TEMPER_TAIL;
    case 50022:return age<47;
    case 50023:return age<28;
    case 40001:return age<15;
    case 10100:case 25011:return age<13;
    case 14000:return (same||detached)&&age<LS_WATER_TAIL;
    case 550:case 551:case 552:case 553:
        return (same||detached)&&age<64;
    case 9000:case 9001:return age<75;
    default:return age<60;
    }
}
static void ls_spawn(const LsEvent *ev,const LsPacket *p){
    ReVec point=ls_vec3(ev->origin);
    if(!ev->id||!(ev->age>=0&&ev->age<=180)||!ls_finite(point))return;
    LsCast *slot=NULL,*old=NULL;
    for(unsigned j=0;j<LS_POOL;j++){
        LsCast *e=ls_scene.pool+j;
        if(!e->id){slot=e;break;}
        if(e->id==40001&&(!old||e->born<old->born))old=e;
    }
    if(!slot)slot=old;
    if(!slot){ls_scene.dropped++;return;}
    *slot=(LsCast){.id=ev->id,.kind=ev->kind,.seed=++ls_scene.birth,.action=p->action,
        .epoch=p->epoch,.field=p->field,.age=ev->age,.frame=p->frame-ev->age,
        .born=p->clock-ev->age,.point=point,.start=ls_scene.pose,.locked=ls_scene.pose};
    unsigned schedule=ev->id==9001?9000:ev->id;
    for(unsigned j=0;j<LS_LEN(ls_schedules);j++){
        if(ls_schedules[j].id!=schedule)continue;
        slot->stamps=ls_schedules[j].frames;
        ls_snapshot(slot,ev->age);
        break;
    }
    if(ls_scene.keys++<LS_CAPTURE_COUNT){
        char msg[192];
        snprintf(msg,sizeof msg,"LS EFX id=%u F=%.2f t=%.2f action=%u at=%.1f,%.1f,%.1f",ev->id,
                 p->frame,p->clock,p->action,point.x,point.y,point.z);
        host->log(host,1,msg);
    }
}
/* Material UVs stay inside the cell even with the dividing arc's negative
 * V scroll. Part 1114 uses the original centred UV space. */
static inline float ls_fade(const float depth[4],ReVec at){
    /* EFX 127 uses eye-space Z (clip.w), independent of wall occlusion.
       A layer without this property keeps full strength. */
    if(depth[1]==0.f&&depth[3]==0.f)return 1.f;
    const ReView *view=&ls_scene.draw.view;
    return re_camera_fade(re_dot(re_mad(at,view->eye,-1.f),view->z),
                          depth[0],depth[1],depth[2],depth[3]);
}
static ReVec ls_specular(const LsCast *event,ReVec color){
    float time=event->age;
    for(unsigned j=0;j<LS_LEN(ls_layers);j++){
        const LsLayer *l=ls_layers+j;
        if(l->kind!=LFX_SPECULAR||time<l->delay)continue;
        float age=time-l->delay,end=l->rise[0]+l->stay[0]+l->fade[0];
        if(age>=end)continue;
        float envelope=fminf(re_unit((age+1.f)/fmaxf(l->rise[0],1.f)),
                              re_unit((end-age)/fmaxf(l->fade[0],1.f)));
        ReVec at=ls_at(&event->locked,l->socket,event->point,re_mul(l->pos,100.f));
        color=re_mix(color,re_rgb(l->color),re_unit(l->size[0]*l->power*envelope)*ls_fade(l->depth,at));
    }
    return color;
}
/* Reject triangles only if all vertices are outside the same homogeneous
 * clip plane, or all their alphas are zero. Preserve near-plane crossings. */
static inline unsigned ls_outside(const RmSceneVertexV1 *v){
    const float *p=v->clip;
    return (p[0]<-p[3])|((p[0]>p[3])<<1)|((p[1]<-p[3])<<2)|((p[1]>p[3])<<3)|
           ((p[2]<0)<<4)|((p[2]>p[3])<<5)|((!(v->rgba&255))<<6);
}
static inline float ls_close(ReVec p){
    const ReView *v=&ls_scene.draw.view;
    float depth=re_dot(re_mad(p,v->eye,-1),v->z);
    return re_unit((460.f-depth)/230.f);
}
static void ls_geometry(const LsCast *e){
    unsigned first,end;
    if(!ls_mesh_range(e->id,&first,&end))return;
    for(unsigned j=first;j<end;j++){
        const LsMesh *m=&ls_mesh[j];
        if(e->age<m->delay||e->age>=m->delay+m->life)continue;
        const LsPose *basis=m->detach?&e->locked:&e->start;
        unsigned socket=e->id==14000?LS_ROOT:LS_COG;
        if(!(basis->valid&(1u<<socket)))continue;
        const LsGeo *g=ls_geo+m->mesh;
        if(!ls_reserve(g->n))continue;
        float age=e->age-m->delay;
        unsigned frame=(unsigned)age;
        const LsKey *k=ls_key+m->start+frame,*next=k+(frame+1<m->life);
        float f=age-frame;
        ReVec x=ls_rotate(re_mix(k->x,next->x,f),basis);
        ReVec y=ls_rotate(re_mix(k->y,next->y,f),basis);
        ReVec z=ls_rotate(re_mix(k->z,next->z,f),basis);
        ReVec origin=ls_at(basis,socket,e->point,re_mix(k->p,next->p,f));
        const ReTile *t=ls_tiles+m->tex;
        /* The source tint is already byte RGB. EmissiveIntensity remains
           independent of hue and is normalized against the whole family. */
        ReVec rgb=re_mix(k->rgb,next->rgb,f);
        if(e->id==550&&m->part==1)rgb=ls_specular(e,rgb);
        /* 1020 has four fins over the same ridge. Do not spend the full
         * additive budget on each. 1010 is thin and keeps its normal peak.
         * Remove a fraction of the common RGB floor before SDR saturation,
         * preserving peak channel and hue instead of flattening to grey. */
        float nearEye=ls_close(origin);
        float exposure=m->uvwrap?.29f:m->strip?.98f:.25f;
        if(!m->uvwrap){
            float white=fminf(rgb.x,fminf(rgb.y,rgb.z))*(m->strip?.37f:.53f);
            float scale=1.f/(1.f-white);
            rgb=re_mul(re_mad(rgb,re_vec(1,1,1),-white),scale);
        }
        exposure*=1.f-nearEye*(m->strip?.28f:.44f);
        if(e->id==500)exposure*=.83f;
        if(e->id==550&&m->strip)exposure*=.78f;
        float a=re_lerp(k->alpha,next->alpha,f)*exposure*(m->emission/m->reference);
        if(!(a>=.5f/255))continue;
        RmSceneVertexV1 v[224]; unsigned char mask[224];
        for(unsigned i=0;i<g->np;i++){
            const LsPoint *w=g->p+i;
            ReVec at=re_mad(re_mad(re_mad(origin,x,w->p.x),y,w->p.y),z,w->p.z);
            float u=k->uv[0]+k->uv[2]*w->u;
            float b=re_lerp(k->uv[1],next->uv[1],f)+k->uv[3]*w->v;
            if(m->uvwrap){u=re_unit(u);b=re_unit(b);}
            else if(m->strip)u=(64.f*k->uv[0]+15.f*re_unit(w->u))/63.f;
            v[i]=re_vertex(&ls_scene.draw.view,at,t,re_unit(u),re_unit(b),re_color(rgb,(m->vertexAlpha?a*w->a:a)*ls_fade(m->depth,at)));
            mask[i]=(unsigned char)ls_outside(v+i);
        }
        ReDraw *d=&ls_scene.draw;
        for(unsigned i=0;i<g->n;i+=3){
            const unsigned char *ix=g->index+i;
            if(mask[ix[0]]&mask[ix[1]]&mask[ix[2]])continue;
            d->vertices[d->n++]=v[ix[0]];d->vertices[d->n++]=v[ix[1]];d->vertices[d->n++]=v[ix[2]];
        }
    }
}
#include "scene_particles.inc"

/* 160/20 and 160/21 are successive views of one object. The authored
 * crossed sheets share the same centre, so never draw the legacy tape,
 * its pulse or the two GU side filaments in this pass. */
static void ls_launch(const LsPacket *p){
    ReVec h=ls_vec3(p->line[0]),tip=ls_vec3(p->line[LS_PATH-1]);
    const float flight=p->flight;
    if(!(flight>=0&&flight<520)||!ls_finite(h)||!ls_finite(tip)||
       ls_sq_dist(h,ls_scene.pose.origin[LS_COG])>520*520||ls_sq_dist(h,tip)>1100*1100)return;
    ReVec axis=re_mad(tip,h,-1);
    if(!re_normalize(&axis))return;
    ReDraw *d=&ls_scene.draw;
    ReVec right=re_cross(axis,d->view.z);
    if(!re_normalize(&right))right=d->view.x;
    ReVec up=re_cross(right,axis);
    if(!ls_scene.wire.stage||ls_scene.wire.action!=p->action){
        memset(&ls_scene.wire,0,sizeof ls_scene.wire);
        ls_scene.wire.action=p->action;
    }
    unsigned stage=1;
    if(flight>10.f){
        if(ls_scene.wire.stage<2)ls_scene.wire.shift=flight;
        stage=flight-ls_scene.wire.shift>=LS_WIRE_CROSS?3:2;
    }
    if(stage!=ls_scene.wire.stage&&ls_scene.keys++<LS_CAPTURE_COUNT){
        char msg[172];
        snprintf(msg,sizeof msg,"LS wire 160/%u part=%u F=%.2f age=%.2f action=%u tip=%.1f,%.1f,%.1f",
                 stage==1?20:21,stage==3?2:1,p->frame,flight,p->action,tip.x,tip.y,tip.z);
        host->log(host,1,msg);
    }
    ls_scene.wire.stage=stage;
    const LsWireMesh *m=ls_wires+stage-1;
    if(!ls_reserve(12*(m->n-1)))return;
    float age=stage==1?flight:flight-ls_scene.wire.shift;
    float tilt=age*m->spin;
    ReVec side[2]={re_mad(re_mul(right,cosf(tilt)),up,sinf(tilt)),
                   re_mad(re_mul(up,cosf(tilt)),right,-sinf(tilt))};
    ReVec rgb=re_rgb(m->color);
    float pos=stage==1?re_lerp(ls_glint[0],ls_glint[1],re_unit(age/ls_glint[2]))-.5f:0;
    const ReTile *tx=ls_tiles+m->tx;
    /* Preserve the cross section when sub-pixel in the GU camera.
       The two-texel bright core is sampled inside 2000 in stage three. */
    for(unsigned plane=0;plane<2;plane++){
        RmSceneVertexV1 q[4];
        for(unsigned i=0;i<m->n;i++){
            const LsWireNode *v=m->nodes+i;
            ReVec point=re_mix(h,tip,v->t);
            float depth=re_dot(re_mad(point,d->view.eye,-1.f),d->view.z);
            float width=fmaxf(v->radius*m->scale,fminf(1.95f,.00165f*depth));
            float glow=stage==1?ls_glow[(unsigned)(255*re_unit(.5f+(1.f-pos-v->t)*.15f))]:0.f;
            unsigned color=re_color(re_mix(rgb,re_vec(1,1,1),glow*.66f),v->alpha*(.70f+.30f*glow)*ls_fade(m->depth,point));
            if(i){q[0]=q[3];q[1]=q[2];}
            for(unsigned j=0;j<2;j++){
                float u=stage==3?.5f+((float)j-.5f)*.033f:(float)j;
                float y=stage==3?.5f+(.5f-v->t)*.0625f:1-v->t;
                q[3-j]=re_vertex(&d->view,re_mad(point,side[plane],j?width:-width),tx,u,y,color);
            }
            if(i)re_quad(d,q);
        }
    }
    /* 160/13 samples the bug at birth. Prior motes do not follow the
       current hand. Keep one birth per two ticks and no switched owner. */
    unsigned step=(unsigned)(flight*.5f);
    unsigned cap=LS_LEN(ls_scene.wire.dust);
    if(!ls_scene.wire.count||step!=ls_scene.wire.step){
        ls_scene.wire.dust[step%cap]=tip;
        if(ls_scene.wire.count<cap)ls_scene.wire.count++;
        if(ls_scene.wire.step+1!=step)ls_scene.wire.count=1;
        ls_scene.wire.step=step;
    }
    const LsLayer *l=ls_layer(50013,LFX_GPU);
    if(!l)return;
    LsCast e={.start=ls_scene.pose};
    for(unsigned j=0;j<ls_scene.wire.count;j++){
        unsigned birth=step-j;
        e.point=ls_scene.wire.dust[birth%cap];
        ls_particle(&e,l,7919*p->action+45613*birth,flight-birth*2.f,0);
    }
}
#include "scene_forms.inc"
static void ls_silk(const LsPacket *p){
    if(p->wire==2){ls_launch(p);return;}
    ls_scene.wire.stage=0;
    if(p->wire==1)ls_tempered(p);
}
static void ls_perimeter(const LsPacket *p){
    if(!p->field||!p->connected||p->fieldAge<120)return;
    const LsLayer *l=ls_layer(3001,LFX_GPU);
    if(!l)return;
    for(unsigned k=0;k<LS_RIM;k+=4){
        if(!ls_sector(p,k))continue;
        unsigned seed=(p->field*LS_RIM+k)*87491u;
        float rise=ls_range(&seed,l->rise);
        float hold=ls_range(&seed,l->stay);
        float fall=ls_range(&seed,l->fade);
        float duration=rise+hold+fall;
        float delay=ls_random(&seed)*92.f;
        float t=p->fieldAge-120-delay;
        if(t<0||duration<=1)continue;
        t=fmodf(t,duration);
        float a=fminf(re_unit(t/fmaxf(rise,1.f)),re_unit((duration-t)/fmaxf(fall,1.f)));
        float t0=k*(6.28318530718f/LS_RIM);
        ReVec start=re_vec(p->center[0]+sinf(t0)*LS_FIELD_RADIUS,p->ground[k]+l->pos.y*100,
                           p->center[2]+cosf(t0)*LS_FIELD_RADIUS);
        if(!ls_finite(start)||ls_sq_dist(start,ls_scene.pose.origin[LS_ROOT])>2700.f*2700.f)continue;
        start.y+=re_lerp(-50,50,ls_random(&seed))+t*(l->speed[0]+l->speed[1]*ls_signed(&seed));
        float scale=100*(l->size[0]+l->spread[0]*ls_signed(&seed));
        if(!ls_reserve(6)||ls_scene.particles>=LS_MAX_PARTICLES)return;
        re_sprite(&ls_scene.draw,start,scale,scale,0,ls_tex(l,seed,t),
                  re_color(re_mix(re_rgb(l->color),re_rgb(l->other),ls_random(&seed)),a*.92f*l->brightness*ls_fade(l->depth,start)));
        ls_scene.particles++;
    }
}
static void ls_statistics(unsigned live,unsigned extras){
    unsigned n=ls_scene.draw.n+extras;
    bool high=n>ls_scene.high;
    if(high)ls_scene.high=n;
    if(ls_scene.particles>ls_scene.peak)ls_scene.peak=ls_scene.particles;
    if(!n)return;
    ls_scene.draws++;
    /* Report the first high-water buckets and rare budget issues once.
       Normal long hunts do not write a line per frame. */
    unsigned bucket=n/512+1;
    if((high&&bucket>ls_scene.reported)||ls_scene.draws==120||ls_scene.draws==600||
       ((ls_scene.drops||ls_scene.shortage||ls_scene.dropped)&&!(ls_scene.reported&0x100))){
        char s[236];
        snprintf(s,sizeof s,"LS scene draws=%u active=%u vertices=%u peak=%u sprites=%u peakSprites=%u culled=%u over=%u poolMiss=%u depth=%d edge=%d",
            ls_scene.draws,live,n,ls_scene.high,ls_scene.particles,ls_scene.peak,
            ls_scene.drops,ls_scene.shortage,ls_scene.dropped,ls_scene.support.depth,ls_scene.support.edge);
        host->log(host,1,s);
        ls_scene.reported=ls_scene.high/512+1;
        if(ls_scene.drops||ls_scene.shortage||ls_scene.dropped)ls_scene.reported|=0x100;
    }
}
/* An unavailable interface or invalid atlas is permanent. A particular
 * rejection skips a frame. A sustained refusal clears the old intervals
 * and resumes on the next neutral pose or new area. */
static void ls_clear_casts(void){
    memset(ls_scene.pool,0,sizeof ls_scene.pool);
    memset(&ls_scene.wire,0,sizeof ls_scene.wire);
    memset(ls_scene.bindings,0,sizeof ls_scene.bindings);
    ls_scene.rejects=ls_scene.waitIdle=0;
}
static unsigned ls_refused(void){
    if(++ls_scene.refused==1)host->log(host,2,"Rise LS skipped a scene frame, retaining effect ownership");
    if(++ls_scene.rejects<3)return 1;
    ls_clear_casts();
    ls_scene.waitIdle=1;
    if(ls_scene.refused<=9)host->log(host,2,"Rise LS repeated scene rejection, cleared until idle");
    return 0;
}
static unsigned ls_scene_draw(uint32_t address){
    LsPacket p;
    if(!address){
        ls_clear_casts();ls_scene.epoch=ls_scene.sample=0;
        return 0;
    }
    if(ls_scene.state<0||transfer(address,&p,sizeof p,0))return 0;
    bool ready=ls_scene.state>0&&!ls_scene.waitIdle;
    LsPose pose;
    if(!ls_read_pose(&p,&pose))return ready;
    if(ls_scene.sample==p.sample&&ls_scene.epoch==p.epoch)return ready;
    if(ls_scene.waitIdle&&ls_scene.epoch==p.epoch){
        if(!(p.mode&LS_SHOW_IDLE)||p.n||p.wire)return 0;
        ls_scene.waitIdle=0;
    }
    ReCamera cam;
    memcpy(&cam,p.cam,sizeof cam);
    if(!re_begin(&ls_scene.draw,&cam))return ready;
    if(!ls_prepare())return 0;
    if(ls_scene.epoch!=p.epoch||p.clock<ls_scene.clock||
       ls_sq_dist(pose.origin[LS_ROOT],ls_scene.pose.origin[LS_ROOT])>900.f*900.f){
        ls_clear_casts();
        ls_scene.epoch=p.epoch;
    }
    ls_scene.frames++;
    ls_scene.pose=pose;ls_scene.clock=p.clock;ls_scene.sample=p.sample;
    ls_scene.particles=0;
    for(unsigned j=0;j<LS_POOL;j++){
        LsCast *e=ls_scene.pool+j;
        if(e->id&&!ls_active(e,&p))e->id=0;
    }
    for(unsigned j=0;j<p.n;j++)ls_spawn(p.events+j,&p);
    unsigned live=0;
    for(unsigned j=0;j<LS_POOL;j++){
        LsCast *e=ls_scene.pool+j;
        if(e->id){
            live++;
            ls_geometry(e);
            ls_form_cast(&p,e);
        }
    }
    ls_silk(&p);
    ls_outer_mesh(&p);
    ls_outer_trail(&p);
    for(unsigned fine=0;fine<2;fine++)
        for(unsigned j=0;j<LS_POOL;j++)if(ls_scene.pool[j].id)ls_details(ls_scene.pool+j,fine!=0);
    ls_perimeter(&p);
    ReDraw *d=&ls_scene.draw;
    if(d->overflow)return ls_refused();
    if(d->n){
        RmSceneBatchV1 batch={sizeof batch,RM_SCENE_VERSION_V1,
            RM_SCENE_TEXTURED_V1|RM_SCENE_ADDITIVE_V1,d->n,d->vertices};
        /* A separate SEM batch cannot join the filtered depth queue. The
         * fallback repeats depth-faded triangles eight times. In these mixed
         * frames use one ordinary scene-depth-tested pass. Keep the opt-in
         * filtered path on single-material effects and the older host bridge. */
        bool body=p.blade&&p.blade<LS_LEN(ls_gla_levels)&&(pose.valid&(1u<<LS_BLADE));
        float span=body?0.f:re_depth_span(&d->view,ls_scene.pose.origin[LS_COG],11.f);
        if(re_submit_scene(&ls_scene.support,host,ls_scene.submit,&batch,span))return ls_refused();
    }
    ls_scene.rejects=0;
    if(live||d->n||p.blade)ls_statistics(live,ls_materials(&p,d->n));
    return 1;
}
