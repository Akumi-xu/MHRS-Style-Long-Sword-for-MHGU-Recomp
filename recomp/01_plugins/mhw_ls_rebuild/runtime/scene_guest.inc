/* Arm side. All names and offsets are private to the ordinary LS build.
 * Publish one immutable final pose. Never retain guest effect handles. */
#include "scene_packet.h"
#include "ls_scene_keys.h"
extern unsigned ls_scene_frame(const LsPacket *);
static struct {
    void *actor;
    unsigned area,epoch,ready,pending,touched,last,bind,motion,action,emitted;
    unsigned previous_drawn,charge,closing,disarmed,edge,field;
    unsigned threadSource,travel,travelJoint;
    float travelAge,travelPoint[3];
    float frame,base[3];
    LsPacket pose;
} lsfx;
static void ls_vec(float *out,const float *v){
    for(unsigned k=0;k<3;k++)out[k]=v[k];
}
static void ls_drop(void){
    if(lsfx.actor)ls_scene_frame(0);
    lsfx.actor=0;lsfx.ready=0;lsfx.pending=0;
    lsfx.pose.n=lsfx.pose.valid=lsfx.pose.connected=0;
}
static int ls_on(void *a){
    return lsfx.ready&&a&&lsfx.actor==a&&lsfx.area==byte(a,AREA);
}
static int ls_emit(void *a,unsigned id,float age,const float *p,unsigned kind){
    if(!ls_on(a)||age<0||age>180||lsfx.pose.n>=LS_EVENTS)return 0;
    LsEvent *e=lsfx.pose.events+lsfx.pose.n++;
    e->id=id;e->kind=kind;e->age=age;
    if(p)ls_vec(e->origin,p);
    else for(unsigned j=0;j<3;j++)e->origin[j]=real(a,0x40+j*4);
    return 1;
}
static void ls_action_start(void *a,unsigned area){
    if(a!=lsfx.actor||area!=lsfx.area){
        unsigned epoch=lsfx.epoch+1;
        lsfx=(__typeof__(lsfx)){.actor=a,.area=area,.epoch=epoch,.frame=-1,
               .previous_drawn=byte(a,DRAWN)&1};
        lsfx.pose.epoch=epoch;
    }
    lsfx.touched=sample_sequence;
    lsfx.pose.wire=0;
}
static void ls_pin(unsigned socket,const float *b){
    if(!b)return;
    ls_vec(lsfx.pose.anchors[socket],b+12);
    if(socket==LS_BLADE||socket==LS_SHEATH)
        for(unsigned j=0;j<3;j++)ls_vec(lsfx.pose.axes[socket-LS_BLADE]+3*j,b+4*j);
    lsfx.pose.valid|=1u<<socket;
}
