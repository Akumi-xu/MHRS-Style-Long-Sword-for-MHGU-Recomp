/* A small Forge indicator layer. GU retains its rank, contact and weapon
 * effects. Only immutable event positions are passed to the paint callback. */
#include <stdint.h>
#include <stdbool.h>
#include "scene_packet.h"
#include "ls_scene_keys.h"
typedef struct {float x,y;} Point;
typedef struct {float x,y,z;} Vec;
typedef struct {unsigned id,flags;Point pos,size;} Viewport;
extern const Viewport *igGetMainViewport(void);
extern void *igGetForegroundDrawList_Nil(void);
extern void ImDrawList_AddLine(void *,Point,Point,unsigned,float);
extern void ImDrawList_AddCircleFilled(void *,Point,float,unsigned,int);
extern bool forge_graphics_isMenuOpen(void);

typedef struct {Vec eye,x,y,z;float sx,sy,near,far;Point mid;} Camera;
static Vec vec(const float *p){return (Vec){p[0],p[1],p[2]};}
static Vec sub(Vec p,Vec q){return (Vec){p.x-q.x,p.y-q.y,p.z-q.z};}
static float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static Vec cross(Vec a,Vec b){return (Vec){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static bool unit(Vec *v){
    float d=dot(*v,*v);
    if(!(d>1e-8f&&d<1e18f))return false;
    float f=1.f/__builtin_sqrtf(d);
    *v=(Vec){v->x*f,v->y*f,v->z*f};return true;
}
static bool camera(Camera *v,const float *c,const Viewport *w){
    if(!(c[0]>c[1]&&c[1]>0&&c[2]>.1f&&c[2]<10&&c[3]>1&&c[3]<179))return false;
    v->eye=vec(c+4);v->z=sub(vec(c+12),v->eye);
    if(!unit(&v->z))return false;
    v->x=cross(v->z,vec(c+8));if(!unit(&v->x))return false;
    v->y=cross(v->x,v->z);
    float t=c[3]*.00872664626f,s=t*t;
    float sn=t*(1+s*(-.16666667f+s*(.008333333f+s*(-.000198413f+s*.000002756f))));
    float cs=1+s*(-.5f+s*(.041666667f+s*(-.001388889f+s*(.000024802f-s*.000000276f))));
    v->sy=w->size.y*.5f*cs/sn;v->sx=w->size.x*.5f*cs/(sn*c[2]);
    v->near=c[1];v->far=c[0];
    v->mid=(Point){w->pos.x+w->size.x*.5f,w->pos.y+w->size.y*.5f};
    return true;
}
static bool project(const Camera *v,Vec p,Point *out){
    Vec d=sub(p,v->eye);float z=dot(v->z,d);
    if(!(z>v->near&&z<v->far))return false;
    float x=dot(v->x,d)*v->sx/z, y=dot(v->y,d)*v->sy/z;
    if(!(x>-5e4f&&x<5e4f&&y>-5e4f&&y<5e4f))return false;
    out->x=v->mid.x+x;out->y=v->mid.y-y;
    return true;
}
static const LsPacket *packet;
static unsigned last_epoch,last_sample,show;
static struct {Vec p;float born;unsigned id;} flashes[12];
static unsigned head;
unsigned ls_scene_frame(const LsPacket *p){
    if(!p||p->n>LS_EVENTS||!p->owner){
        packet=0;last_epoch=0;show=0;head=0;return 0;
    }
    if(last_epoch!=p->epoch){
        last_epoch=p->epoch;last_sample=~p->sample;head=0;
        for(unsigned i=0;i<12;++i)flashes[i].id=0;
    }
    packet=p;
    if(last_sample==p->sample)return 1;
    last_sample=p->sample;show=1;
    for(unsigned i=0;i<p->n;++i){
        const LsEvent *e=p->events+i;
        if(e->id==40001||e->id==25011||e->id==310||e->id==10201||e->id==34030||
           (e->id>=2000&&e->id<=2002)){
            Vec pos=vec(e->origin);
            if(e->kind==LS_CAST&&e->id!=40001&&(p->valid&(1u<<LS_LEFT)))pos=vec(p->anchors[LS_LEFT]);
            unsigned slot=head++%12;
            flashes[slot].p=pos;flashes[slot].born=p->clock-e->age;flashes[slot].id=e->id;
        }
    }
    return 1;
}
void ls_forge_frame(void){
    const LsPacket *p=packet;
    if(!show||!p||forge_graphics_isMenuOpen())return;
    show=0;
    const Viewport *w=igGetMainViewport();
    if(!w||w->size.y<100.f)return;
    Camera v;if(!camera(&v,p->cam,w))return;
    void *draw=igGetForegroundDrawList_Nil();if(!draw)return;
    float scale=w->size.y/1080.f;
    Point a,b;
    if(p->wire==2&&project(&v,vec(p->line[0]),&a)&&project(&v,vec(p->line[LS_PATH-1]),&b)){
        ImDrawList_AddLine(draw,a,b,0x784ee9b5,4.f*scale);
        ImDrawList_AddLine(draw,a,b,0xd0dcffef,1.3f*scale);
        ImDrawList_AddCircleFilled(draw,b,3.f*scale,0xe9bbffbb,10);
    }
    if(p->field&&p->connected&&p->fieldAge>=120){
        float dx=0,dz=1;
        bool prev=false;
        for(unsigned i=0;i<=LS_RIM;++i){
            unsigned k=i&(LS_RIM-1);
            Vec pos={p->center[0]+100*LS_MOON_RADIUS*dx,p->ground[k]+9,p->center[2]+100*LS_MOON_RADIUS*dz};
            bool ok=project(&v,pos,&b);
            if(prev&&ok){
                unsigned j=(k-1)&(LS_RIM-1);
                if(p->terrain[j>>5]&(1u<<(j&31)))
                    ImDrawList_AddLine(draw,a,b,p->warning?0xc5f5edff:0xb4efdb7b,2.8f*scale);
            }
            if(ok)a=b;prev=ok;
            float nx=.998795456f*dx+.049067674f*dz;
            dz=.998795456f*dz-.049067674f*dx;dx=nx;
        }
    }
    for(unsigned i=0;i<12;++i){
        if(!flashes[i].id)continue;
        float age=p->clock-flashes[i].born;
        if(!(age>=0&&age<8)){flashes[i].id=0;continue;}
        if(!project(&v,flashes[i].p,&a))continue;
        float t=1.f-age*.125f, r=(6+8*t)*scale;
        unsigned col=((unsigned)(205*t)<<24)|(flashes[i].id==40001?0xc8edff:0xffe398);
        ImDrawList_AddLine(draw,(Point){a.x-r,a.y+r*.6f},(Point){a.x+r,a.y-r*.6f},col,1.7f*scale);
        ImDrawList_AddLine(draw,(Point){a.x-r*.3f,a.y-r*.5f},(Point){a.x+r*.3f,a.y+r*.5f},col,1.3f*scale);
    }
}
