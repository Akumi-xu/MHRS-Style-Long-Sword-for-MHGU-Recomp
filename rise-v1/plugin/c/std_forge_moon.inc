/* Project at game update. Forge only consumes screen coordinates. */
#include "world_harvest_camera.inc"
typedef struct {SilkPoint p; float scale;} MoonPoint;
typedef struct {SilkPoint a,b; float width,alpha; unsigned style;} MoonStroke;
static struct {
    _Alignas(16) HarvestCamera cam;
    MoonStroke lines[512];
    unsigned count,ready,owner,area;
    struct {float x,y,r,scale;} mask[6];
    unsigned masks;
} moon_fx;
enum { MOON_CAST=2, MOON_WARN, MOON_SPARK, MOON_CUT };
static MoonPoint moon_project(void *a,const float *p,int terrain){
    HarvestCamera *v=&moon_fx.cam;
    if(!moon_fx.ready){
        if(!harvest_camera(v))return (MoonPoint){0};
        /* The overlay has no depth buffer. Approximate the local silhouette
         * with projected head, torso and shoulder joints, only for strokes
         * behind the joint. Positions follow the current animation. */
        static const unsigned joints[]={4,3,2,0,6,10};
        static const float radii[]={14,19,22,20,13,13};
        moon_fx.masks=0;
        for(unsigned i=0;i<6;i++){
            const float *bone=world_bone(a,joints[i]);
            if(!bone)continue;
            float pos[]={bone[12],bone[13]+(i==0?9:0),bone[14]};
            SilkPoint q=harvest_project(v,pos);
            float depth=0;
            for(unsigned k=0;k<3;k++)depth+=(pos[k]-v->eye[k])*v->dir[k];
            if(!(depth>32))continue;
            float scale=v->yf*720/depth;
            moon_fx.mask[moon_fx.masks++]=(__typeof__(moon_fx.mask[0])){
                q.x*v->yf/v->xf,q.y,radii[i]*scale/720,scale};
        }
        moon_fx.ready=1;moon_fx.owner=(uptr)a;moon_fx.area=byte(a,AREA);
    }
    SilkPoint xy=harvest_project(v,p);
    if(!(xy.x>-.16f&&xy.x<1.16f&&xy.y>-.16f&&xy.y<1.16f))return (MoonPoint){0};
    float z=0;
    for(unsigned k=0;k<3;k++)z+=(p[k]-v->eye[k])*v->dir[k];
    if(!(z>24))return (MoonPoint){0};
    if(terrain&&moon_fx.area==world_harvest.area){
        _Alignas(16) float end[4]={p[0],p[1],p[2],0};
        if(harvest_blocked(a,v->eye,end))return (MoonPoint){0};
    }
    return (MoonPoint){xy,v->yf*720.f/z};
}
static void moon_link(MoonPoint u,MoonPoint v,unsigned style,float size,float alpha){
    if(!u.scale||!v.scale||alpha<=.01f||moon_fx.count>=512)return;
    float w=size*(u.scale+v.scale)*.5f;
    w=w>6?6:w<1?1:w;
    float aspect=moon_fx.cam.yf/moon_fx.cam.xf;
    float dx=v.p.x-u.p.x,dy=v.p.y-u.p.y;
    float x=dx*aspect,dd=x*x+dy*dy;
    if(dd<1e-9f)return;
    float left=1,right=0;
    for(unsigned i=0;i<moon_fx.masks;i++){
        const __typeof__(moon_fx.mask[0]) *m=moon_fx.mask+i;
        if(u.scale>=m->scale&&v.scale>=m->scale)continue;
        float rx=m->x-u.p.x*aspect,ry=m->y-u.p.y;
        float h=rx*dy-ry*x,disc=m->r*m->r*dd-h*h;
        if(disc<=0)continue;
        float mid=(rx*x+ry*dy)/dd;
        if(mid<0)mid=0;
        if(mid>1)mid=1;
        if(u.scale+(v.scale-u.scale)*mid>=m->scale)continue;
        float half=harvest_sqrt(disc/dd)/harvest_sqrt(dd);
        float t=(rx*x+ry*dy)/dd;
        if(t+half<=0||t-half>=1)continue;
        if(t-half<left)left=t-half;
        if(t+half>right)right=t+half;
    }
    if(alpha>1)alpha=1;
    if(left>0){
        SilkPoint b={u.p.x+left*dx,u.p.y+left*dy};
        moon_fx.lines[moon_fx.count++]=(MoonStroke){u.p,b,w,alpha,style};
    }
    if(right>0&&right<1&&moon_fx.count<512){
        SilkPoint a={u.p.x+right*dx,u.p.y+right*dy};
        moon_fx.lines[moon_fx.count++]=(MoonStroke){a,v.p,w,alpha,style};
    }
}
static void moon_wave(void *a,const float *o,float r,float phase,float tilt,float alpha,int field){
    unsigned n=field?48:24,start=(unsigned)(int)(phase*10430.378f);
    MoonPoint prev={0};
    for(unsigned i=0;i<=n;i++){
        unsigned h=start+i*65536/n;
        float rad=r*(1+.023f*world_sin(h*3+start));
        float p[]={o[0]+rad*world_sin(h+16384),o[1]+r*(tilt*world_sin(h-start)+.026f*world_sin(h*3)),o[2]+rad*world_sin(h)};
        MoonPoint pt=moon_project(a,p,field);
        moon_link(prev,pt,MOON_CAST,field?6:3,alpha*(.62f+.38f*world_sin(3*(h-start)+8192)));
        prev=pt;
    }
}
static void moon_spark(void *a,const float *o,float size,unsigned style){
    MoonPoint center=moon_project(a,o,style==MOON_WARN);
    for(unsigned i=0;i<10;i++){
        unsigned h=25033*i;
        float p[]={o[0]+size*65*world_sin(h),o[1]+size*(85.f-14.f*i),o[2]+size*65*world_sin(h+16384)};
        moon_link(center,moon_project(a,p,0),style,3,.72f);
    }
}
static void moon_cut(void *a,const float *o,float yaw,float roll,float scale){
    unsigned y=(unsigned)(int)(yaw*10430.378f),r=(unsigned)(int)(roll*10430.378f);
    float width=world_sin(r+16384)*scale*170;
    float d[]={width*world_sin(y+16384),scale*170*world_sin(r),-width*world_sin(y)};
    MoonPoint mid=moon_project(a,o,1);
    for(int side=-1;side<=1;side+=2){
        float p[]={o[0]+side*d[0],o[1]+side*d[1],o[2]+side*d[2]};
        moon_link(mid,moon_project(a,p,1),MOON_CUT,9*scale,scale*2);
    }
}
extern void ImDrawList_AddLine(void *,SilkPoint,SilkPoint,unsigned,float);
void ml_moon_draw(unsigned owner,void *draw,float x,float y,float w,float h){
    unsigned n=moon_fx.count;
    moon_fx.count=0;
    if(!n||!draw||!owner||owner!=moon_fx.owner||(uptr)sv.actor!=owner||sv.area!=moon_fx.area)return;
    static unsigned seen;
    for(unsigned pass=0;pass<3;pass++)for(unsigned i=0;i<n;i++){
        MoonStroke s=moon_fx.lines[i];
        if(s.style==MOON_CAST&&pass==0)continue;
        unsigned warn=s.style==MOON_WARN;
        unsigned rgb=pass==2?(warn?0x99c2ff:0xfffee0):(warn?0x3642ff:0xf4cb19);
        float gain=s.style==MOON_SPARK?1.f:s.style==MOON_CAST?.62f:.84f;
        unsigned alpha=(unsigned)((pass==0?31:pass==1?110:234)*gain*s.alpha);
        SilkPoint from={x+s.a.x*w,y+s.a.y*h},to={x+s.b.x*w,y+s.b.y*h};
        float width=(s.width*(pass==0?3.6f:pass==1?1.85f:.62f)+.48f)*h/720;
        ImDrawList_AddLine(draw,from,to,rgb|(alpha<<24),width);
        unsigned flag=1u<<s.style;
        if(!(seen&flag)){seen|=flag;log_event("forge_moon",s.style,n,moon_fx.area,world_harvest.cast_serial);}
    }
}
