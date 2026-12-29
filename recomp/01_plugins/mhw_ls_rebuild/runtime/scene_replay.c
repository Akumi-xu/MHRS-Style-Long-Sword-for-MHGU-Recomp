/* Test only. Compile next to the private scene tables, never into the DLL.
 * Real compositor, local mock ABI 17. No game process or save involved. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <string.h>
#include "ls_weapon_rim.h"
#include "scene_packet.h"

static LsPacket input;
static const char *asset;
static float rim_gain;
static unsigned registered,attempts,submitted,peak,missing,broken,classCut,refuse;
static void report(const RmHostApi *api,int level,const char *msg){
    if(level>1||strstr(msg,"unavailable"))puts(msg);
}
static int texture(const RmHostApi *api,const char *name,void **out,int *bytes){
    assert(!strcmp(name,"longsword.rgba"));
    FILE *f=fopen(asset,"rb");
    assert(f);
    fseek(f,0,SEEK_END);*bytes=(int)ftell(f);rewind(f);
    *out=malloc(*bytes);assert(*out);
    assert(fread(*out,1,*bytes,f)==*bytes);
    fclose(f);
    if(broken==1)((char*)*out)[0]=0;
    if(broken>=2)((uint32_t*)*out)[4]=broken==2?0x20501:0x20601;
    return 0;
}
static int atlas(const RmHostApi *api,const RmSceneAtlasV1 *a){
    assert(a->version==1&&a->size==sizeof *a&&a->rgba);
    assert(a->width<=2048&&a->height<=2048&&a->width*a->height*4==a->bytes);
    registered++;
    return 0;
}
static int post(const RmHostApi *api,const RmSceneBatchV1 *b){
    attempts++;
    int indexed=b->flags&RM_SCENE_INDEXED_V1;
    assert(b->count&&b->count<=6144&&(indexed||b->count%3==0));
    if(indexed){
        const RmSceneRimV1 *rim=(const RmSceneRimV1 *)b;
        assert(b->size==((b->flags&RM_SCENE_RIM_V1)?sizeof *rim:sizeof rim->mesh));
        assert(rim->mesh.index_count%3==0&&rim->mesh.index_count<=RM_SCENE_MAX_INDICES_V1);
        for(unsigned i=0;i<rim->mesh.index_count;i++)assert(rim->mesh.indices[i]<b->count);
        if(b->flags&RM_SCENE_RIM_V1)rim_gain=rim->gain;
    }
    if(b->count>peak)peak=b->count;
    if((b->flags&classCut)||refuse)return -1;
    submitted++;
    for(unsigned j=0;j<b->count;j++){
        const RmSceneVertexV1 *v=b->vertices+j;
        for(unsigned k=0;k<4;k++)assert(isfinite(v->clip[k]));
        for(unsigned k=0;k<2;k++)assert(v->uv[k]>=(indexed?-1.f:0.f)&&v->uv[k]<=1);
    }
    return 0;
}
/* Isolated one-joint, four-vertex strip with a real guest layout. */
enum { Owner=0x200000, Model=0x203000, Resource=0x204000,
       Parts=0x205000, Joint=0x206000, Bind=0x207000,
       Vbuf=0x208000, Ibuf=0x209000, Raw=0x20a000, Strip=0x20b000 };
static uint8_t memory[0xc000];
static int getbytes(const RmHostApi *api,uint32_t address,void *out,int len){
    if(len<1||len>4096||address<Owner||address-Owner>sizeof memory-len)return -1;
    memcpy(out,memory+(address-Owner),len);
    return 0;
}
static int getword(const RmHostApi *api,uint32_t address,uint32_t *out){
    return getbytes(api,address,out,4);
}
static void word(uint32_t a,uint32_t v){
    assert(a>=Owner&&a-Owner<=sizeof memory-4);
    memcpy(memory+(a-Owner),&v,4);
}
static void equipped(void){
    memset(memory,0,sizeof memory);
    word(Owner+0x23a0,Model);
    word(Model+0x30,Owner);word(Model+0xf0,Resource);
    word(Model+0x110,1);word(Model+0x490,1);word(Model+0x494,Joint);
    word(Resource+0x68,1);word(Resource+0x70,Bind);
    word(Resource+0x74,Parts);word(Resource+0x78,1);
    word(Resource+0x90,4);word(Resource+0x9c,80);
    word(Resource+0xa0,Ibuf);word(Resource+0xa4,Vbuf);
    word(Ibuf+0x14,8);word(Ibuf+0x18,Strip);
    word(Vbuf+0x14,80);word(Vbuf+0x18,Raw);
    word(Parts,4<<16);word(Parts+8,1|(20<<16));word(Parts+20,0xa8fab018);
    word(Parts+28,4);
    for(unsigned j=0;j<4;j++){
        word(Joint+16+20*j,0x3f800000);
        word(Bind+20*j,j==3?0x3f800000:0x43000000);
        word(Raw+20*j,(j&1)?2600u:65536u-2600);
        word(Raw+20*j+4,(j&2)?32767u:0);
        word(Raw+20*j+8,0x007f0000);
    }
    word(Strip,0x00010000);word(Strip+4,0x00030002);
    input.owner=Owner;
}
static const RmHostApi mock={.log=report,.asset_read=texture,.asset_free=free,
    .guest_read_bytes=getbytes,.guest_read_u32=getword};
static const RmHostApi *host=&mock;
static void *cb_export(const RmHostApi *api,const char *symbol){
    if(missing)return NULL;
    if(!strcmp(symbol,"rm_native_scene_atlas_v1"))return (void*)atlas;
    assert(!strcmp(symbol,"rm_native_scene_submit_v1"));return (void*)post;
}
static int transfer(unsigned address,void *dst,size_t n,int write){
    assert(!write&&n==sizeof input&&address==1);
    memcpy(dst,&input,n);
    return 0;
}
#include "scene_native.inc"

static void reset(void){
    ls_scene_shutdown();
    registered=attempts=submitted=peak=missing=broken=classCut=refuse=0;
    input=(LsPacket){.epoch=1,.sample=1,.action=1,.valid=(1u<<LS_ANCHORS)-1,
        .clock=1,.frame=1,.cam={10000,1,1.78f,55,0,160,700,0,0,1,0,0,0,80,0}};
    for(unsigned i=0;i<2;i++)input.axes[i][0]=input.axes[i][4]=input.axes[i][8]=1;
}
static void event(unsigned id,float age){
    assert(input.n<LS_EVENTS);
    input.events[input.n++]=(LsEvent){.id=id,.age=age,.kind=LS_CAST};
}
static unsigned count(unsigned id){
    unsigned n=0;
    for(unsigned i=0;i<LS_POOL;i++)if(ls_scene.pool[i].id==id)n++;
    return n;
}
static unsigned tick(float delta){
    input.sample++;input.clock++;input.frame+=delta;
    unsigned ok=ls_scene_draw(1);
    input.n=0;
    return ok;
}
/* Keep Z fixed while moving laterally. Read the actual alpha byte in the
   particle batch so a duplicated or radial fade fails this check. */
static void depth_profiles(void){
    reset();event(10,0);assert(tick(1)&&registered);
    const LsLayer *spark=NULL;
    const LsMesh *wave=NULL,*slash=NULL;
    for(unsigned i=0;i<LS_LEN(ls_layers);i++)
        if(ls_layers[i].id==3005&&ls_layers[i].part==4)spark=ls_layers+i;
    for(unsigned i=0;i<LS_LEN(ls_mesh);i++){
        if(ls_mesh[i].id==14000&&ls_mesh[i].part==2)wave=ls_mesh+i;
        if(ls_mesh[i].id==10)slash=ls_mesh+i;
    }
    assert(spark&&wave&&slash&&spark->socket==LS_POINT);
    ReDraw *d=&ls_scene.draw;
    d->view.eye=re_vec(0,0,0);d->view.z=re_vec(0,0,1);
    d->view.x=re_vec(1,0,0);d->view.y=re_vec(0,1,0);
    LsCast e={.start=ls_scene.pose};
    const float z[]={100,200,200,300,800,4500,6000};
    unsigned a[LS_LEN(z)];
    for(unsigned j=0;j<LS_LEN(z);j++){
        d->n=ls_scene.particles=0;
        e.point=re_vec(j==2?500.f:0,0,z[j]);
        ls_particle(&e,spark,7123,0,0);
        assert(!d->n||(d->n==6&&fabsf(d->vertices[0].clip[3]-z[j])<.01f));
        a[j]=d->n?d->vertices[0].rgba&255u:0;
        assert(ls_fade(slash->depth,e.point)==1);
    }
    assert(!a[0]&&a[1]&&a[1]==a[2]&&abs((int)(2*a[1])-(int)a[3])<=1);
    assert(a[3]==a[4]&&a[5]==a[1]&&!a[6]);
    assert(ls_fade(wave->depth,re_vec(0,0,199.99f))==0&&ls_fade(wave->depth,re_vec(0,0,200))==1);
    assert(ls_fade(wave->depth,re_vec(0,0,2999))==1&&ls_fade(wave->depth,re_vec(0,0,3000))==0);
    assert(ls_fade(ls_wires[0].depth,re_vec(0,0,20))==1&&ls_fade(ls_wires[0].depth,re_vec(0,0,2000))==.5f);
    printf("127 3005:4 alpha @1/2/2+5x/3/8/45/60m %u %u %u %u %u %u %u, 14000:2 [2,30), wire far only, 10 unchanged\n",
           a[0],a[1],a[2],a[3],a[4],a[5],a[6]);
}
int main(int argc,char **argv){
    assert(argc==2);asset=argv[1];
    depth_profiles();
    reset();missing=1;assert(!tick(1));missing=0;assert(!tick(1)&&!registered);
    reset();broken=1;assert(!tick(1));broken=0;assert(!tick(1)&&!registered);
    reset();broken=2;event(10,0);assert(!tick(1)&&!registered&&!submitted);
    broken=0;assert(!tick(1)&&!registered);
    reset();broken=3;event(10,0);assert(!tick(1)&&!registered&&!submitted);
    puts("Old 0x20501/0x20601 atlas with current dimensions stays suppressed OK");
    reset();classCut=RM_SCENE_SOFT_EDGE_V1;event(10,0);
    assert(tick(1)&&registered==1&&attempts==2&&submitted==1&&ls_scene.support.edge<0);
    assert(tick(1)&&attempts==3&&submitted==2);
    reset();classCut=RM_SCENE_SOFT_EDGE_V1|RM_SCENE_DEPTH_FADE_V1;
    event(10,0);assert(tick(1)&&attempts==3&&submitted==1&&ls_scene.support.depth<0);
    assert(tick(1)&&attempts==4&&submitted==2);
    puts("Persistent missing export / malformed atlas, edge and depth fallbacks OK");

    reset();event(10,0);assert(tick(1)&&count(10)==1&&submitted==1);
    refuse=1;assert(tick(1)&&attempts==2&&submitted==1&&ls_scene.rejects==1);
    assert(ls_scene_draw(1)&&attempts==2&&count(10)==1);
    refuse=0;assert(tick(1)&&attempts==3&&submitted==2&&ls_scene.birth==1&&!ls_scene.rejects);
    assert(ls_scene.pool[0].age==2);
    assert(tick(0)&&ls_scene.pool[0].age==2);
    assert(tick(.25f)&&ls_scene.pool[0].age==2.25f);
    refuse=1;assert(tick(1)&&tick(1)&&!tick(1));
    assert(!count(10)&&!ls_scene_draw(1));
    refuse=0;event(11,0);assert(!tick(1)&&!count(11));
    input.action++;input.mode=LS_SHOW_IDLE;
    assert(tick(1)&&ls_scene.birth==1);
    input.action++;input.mode=0;event(11,0);
    assert(tick(1)&&count(11)==1&&ls_scene.birth==2&&registered==1);
    assert(!ls_scene_draw(0)&&!count(11));
    puts("One rejected frame recovers with one owner, repeated rejects clear to idle OK");

    reset();input.mode=LS_SHOW_GATHER;event(10200,0);assert(tick(1));
    input.action++; input.mode=0;assert(tick(1)&&!count(10200));
    input.mode=LS_SHOW_CHARGE;input.rank=2;event(2001,0);assert(tick(1)&&count(2001));
    input.rank=3;event(2002,0);assert(tick(1)&&!count(2001)&&count(2002));
    input.mode=0;input.action++;assert(tick(1)&&!count(2002));
    event(553,6);assert(tick(1));input.action++;assert(tick(1)&&!count(553));
    input.field=1;event(3012,20);assert(tick(1)&&count(3012));
    input.field=0;assert(tick(1)&&!count(3012));
    event(40001,0);assert(tick(1)&&count(40001));
    input.epoch++;assert(tick(1)&&!count(40001));
    puts("Seat cancel, rank replacement, interrupted cut, lost field, area clear OK");

    reset();
    event(500,0);assert(tick(1)&&ls_scene.draw.n==756&&ls_scene.birth==1);
    assert(tick(13.9f)&&ls_scene.draw.n==756);
    assert(tick(.11f)&&ls_scene.draw.n==1512);
    assert(tick(5)&&ls_scene.draw.n==2268);
    unsigned saved=attempts;
    assert(ls_scene_draw(1)&&attempts==saved);
    input.action++;
    assert(tick(1)&&count(500));
    input.clock+=70;assert(tick(1)&&!count(500));
    event(500,6);assert(tick(1));input.action++;
    assert(tick(1)&&!count(500));
    puts("500 original three cuts F0/14/19, repeat read, detached hit and pre-release cancel OK");

    /* Move a different joint one unit each update. Two consecutive
       world bursts and the two 15f+15f emitters must not share a pin. */
    reset();event(100,0);assert(tick(1));
    for(int j=1;j<=36;j++){
        input.anchors[LS_COG][0]=(float)j;
        input.anchors[LS_LEFT][0]=(float)j+100;
        assert(tick(1));
    }
    const LsCast *body=&ls_scene.pool[0];
    assert(body->taken==8);
    assert(ls_pin_at(body,4)->origin[LS_COG].x==4&&ls_pin_at(body,16)->origin[LS_COG].x==16);
    assert(ls_pin_at(body,15)->origin[LS_COG].x==15&&ls_pin_at(body,30)->origin[LS_COG].x==30);
    assert(ls_pin_at(body,20)->origin[LS_LEFT].x==120&&ls_pin_at(body,35)->origin[LS_LEFT].x==135);
    input.action++;input.anchors[LS_LEFT][0]=360;
    assert(tick(1)&&ls_pin_at(body,35)->origin[LS_LEFT].x==135&&body->locked.origin[LS_LEFT].x==136);
    reset();event(14000,0);assert(tick(1));
    for(unsigned j=1;j<=7;j++){
        input.anchors[LS_ROOT][2]=10.f*j;
        assert(tick(1));
    }
    const LsCast *water=&ls_scene.pool[0];
    assert(ls_pin_at(water,1)->origin[LS_ROOT].z==10&&ls_pin_at(water,3)->origin[LS_ROOT].z==30);
    assert(water->locked.origin[LS_ROOT].z==70);
    input.action++;input.anchors[LS_ROOT][2]=300;
    unsigned last_visible=0;
    for(unsigned j=8;j<=LS_WATER_TAIL;j++){
        assert(tick(1)&&!ls_scene.draw.overflow&&!ls_scene.shortage);
        assert(count(14000)==(j<LS_WATER_TAIL));
        if(ls_scene.draw.n)last_visible=j;
    }
    assert(LS_WATER_TAIL==123&&last_visible>64&&!ls_scene.draw.n);
    printf("Per-birth captures 4/16, COG 15/30, wrist 20/35. Water 1/3 before F7 detach, last visible F%u, expired F%u\n",last_visible,LS_WATER_TAIL);
    reset();event(14000,1);assert(tick(1));input.action++;
    assert(tick(1)&&!count(14000)&&!ls_scene.draw.n);
    reset();input.mode=LS_SHOW_TEMPERED;event(34030,0);assert(tick(1));
    assert(tick(51)&&count(34030)&&tick(19)&&!count(34030));
    reset();input.mode=LS_SHOW_CAST;event(3010,0);assert(tick(1));
    assert(tick(93)&&count(3010)&&tick(11)&&!count(3010));
    puts("Water interrupted before F7. Tempered F70 and Harvest Moon cast F104 end while active OK");

    /* 0071 release, including fractional first reads, field loss and
       the end of the launch. The ground and sustained strips are separate. */
    reset();input.mode=LS_SHOW_CAST;input.field=1;event(3011,.525f);
    assert(tick(1)&&count(3011)&&ls_scene.draw.n);
    unsigned stable=ls_scene.draw.n;
    assert(ls_scene_draw(1)&&count(3011)==1&&ls_scene.draw.n==stable);
    assert(LS_MOON_CORE==2&&LS_MOON_FAN==4);
    unsigned byPart[3]={0};
    for(unsigned j=0;j<LS_LEN(ls_forms);j++){
        const LsForm *m=ls_forms+j;
        ReVec orig=ls_form_keys[m->start].rgb,c=orig;
        float a=1,farA,closeA=1;
        ls_moon_launch(m,.525f,re_vec(0,80,0),&c,&a);
        if(m->id!=3011){assert(a==1&&!memcmp(&orig,&c,sizeof c));continue;}
        assert(m->part>=21&&m->part<=23);
        byPart[m->part-21]++;
        farA=a;
        assert(farA>.49f&&farA<.71f&&c.x<orig.x&&fabsf(c.z-orig.z)<1.e-6f);
        c=orig;
        ls_moon_launch(m,.525f,re_vec(0,160,600),&c,&closeA);
        assert(closeA<farA&&closeA>.4f);
        c=orig;a=1;
        ls_moon_launch(m,LS_MOON_FAN,re_vec(0,160,600),&c,&a);
        assert(a==1&&!memcmp(&orig,&c,sizeof c));
    }
    assert(byPart[0]==2&&byPart[1]==4&&byPart[2]==4);
    input.field=0;
    assert(tick(.25f)&&!count(3011)&&!ls_scene.draw.n);
    puts("Harvest Moon 0071 parts 21/22/23, 2+4+4, fractional launch, near, same sample, field loss, F4 tail OK");
    reset();input.mode=LS_SHOW_WEB;event(34020,0);
    assert(tick(1)&&count(34020));unsigned web=0;
    for(unsigned j=1;j<180;j++){
        assert(tick(1)&&count(34020)&&!ls_scene.draw.overflow&&!ls_scene.shortage);
        if(web<ls_scene.draw.n)web=ls_scene.draw.n;
        if(ls_scene.draw.n>=2916)
            assert((ls_scene.draw.vertices[0].rgba>>8)==0x2b9fd7);
    }
    assert(web>=2916&&tick(1)&&!count(34020)&&!ls_scene.draw.n);
    event(34020,50);assert(tick(1)&&ls_scene.draw.n);
    input.action++;input.mode=0;assert(tick(1)&&!ls_scene.draw.n);
    printf("34020 nine web sheets, peak %u, F180 expiry and interruption OK\n",web);
    reset();input.field=1;input.connected=128;
    for(unsigned j=0;j<4;j++)input.terrain[j]=0xffffffffu;
    for(unsigned j=0;j<300;j++){
        input.fieldAge=(float)j;
        assert(tick(1)&&!ls_scene.draw.overflow&&!ls_scene.shortage);
        if(j<102)assert(!ls_scene.draw.n);
        if(j==102)assert(ls_scene.draw.n);
    }
    assert(peak>0&&peak<1536);
    input.cam[5]=900.f;input.cam[6]=4200.f; /* all 128 sectors now in view */
    for(unsigned j=102;j<300;j++){
        input.fieldAge=(float)j;
        assert(tick(1)&&!ls_scene.draw.overflow&&!ls_scene.shortage);
    }
    assert(peak>=1536);
    printf("3000/3001 128 valid sectors, no pool shortage, peak %u\n",peak);
    input.connected=1;memset(input.terrain,0,sizeof input.terrain);input.terrain[3]=1u<<31;
    input.fieldAge=324;assert(tick(1)&&ls_scene.draw.n>=12&&ls_scene.draw.n<100);
    assert(!ls_connected_arc(&input,127.8f,.1f));
    input.cam[5]=160.f;input.cam[6]=700.f;
    assert(tick(1)&&!ls_scene.draw.n); /* sector 127 is now behind the eye */
    input.cam[5]=900.f;input.cam[6]=4200.f;
    assert(tick(1)&&ls_scene.draw.n>=12&&ls_scene.draw.n<100);
    input.connected=0;assert(tick(1)&&!ls_scene.draw.n);
    input.field=0;assert(tick(1)&&!ls_scene.draw.n);
    puts("One connected rim sector retained, gap and area boundary respected");

    reset();equipped();assert(tick(1)&&!submitted);
    uint32_t expected[]={0,0xffffff33u,0xffff0033u,0xff00004du};
    for(unsigned j=1;j<=3;j++){
        input.blade=j;
        assert(tick(1)&&submitted==j&&ls_equipped_rim.i==6);
        assert(ls_scene_draw(1)&&submitted==j);
        for(unsigned k=0;k<6;k++)assert(ls_equipped_rim.plain[k].rgba==expected[j]);
    }
    assert(!ls_gla_draw(&input,5)&&submitted==3);
    word(Model+0x30,Owner+4);
    assert(tick(1)&&submitted==3);
    word(Model+0x30,Owner);
    word(Parts+20,0x12345678);
    assert(tick(1)&&submitted==3);
    equipped();
    input.axes[0][0]=0;
    assert(tick(1)&&submitted==3);
    input.axes[0][0]=1;
    refuse=1;
    assert(tick(1)&&submitted==3&&ls_scene.rimFailed==1);
    refuse=0;
    assert(tick(1)&&submitted==4);
    input.blade=0;
    assert(tick(1)&&submitted==4);
    puts("Gla 0/1/2/3, repeated frame, signed layout, budget, owner, unknown mesh, bad socket, reject, clear OK");

    LsRimKey clip;
    assert(!ls_rim_for(2000)&&ls_rim_for(2001)->parts==386&&ls_rim_for(2012)->parts==130);
    assert(ls_rim_at(ls_rim_for(2002),73,&clip)&&clip.rgb.x==255&&clip.rgb.y==55&&clip.intensity==50);
    assert(ls_rim_at(ls_rim_for(2011),3,&clip)&&clip.intensity==12&&clip.rgb.x==247);
    assert(!ls_rim_at(ls_rim_for(2011),40,&clip));
    assert(ls_rim_at(ls_rim_for(2012),5,&clip)&&clip.intensity==30&&clip.blur==10);
    assert(ls_rim_at(ls_rim_for(9001),4,&clip)&&clip.rgb.y==240&&clip.intensity==10);
    assert(!ls_rim_at(ls_rim_for(9000),16,&clip));
    reset();input.mode=LS_SHOW_RELEASE;event(2010,0);assert(tick(1));
    input.action++;input.mode=0;assert(tick(1)&&!count(2010));
    puts("Switch CLIP 7 tracks, masks, 70f loop, release cancellation and 16f draw expiry OK");

    /* Synthetic simultaneous channels, using only the test weapon. */
    assert(ls_rim_at(ls_rim_for(2010),3.f,&clip)&&fabsf(clip.blend-.02f)<1.e-6f);
    assert(ls_rim_at(ls_rim_for(2001),3.f,&clip)&&fabsf(clip.blend-.05f)<1.e-6f);
    assert(ls_rim_at(ls_rim_for(2012),22.5f,&clip)&&fabsf(clip.w-.5f)<1.e-6f);
    assert(fabsf(clip.blend-(.06f*.5f*.875f))<1.e-6f);
    for(unsigned legacy=0;legacy<3;legacy++){
        reset();equipped();assert(tick(1)&&!submitted);
        for(unsigned j=0;j<4;j++)word(Raw+20*j+8,127);
        if(legacy)classCut=legacy==1?RM_SCENE_RIM_V1:RM_SCENE_INDEXED_V1;
        input.blade=2;
        ls_scene.pool[0]=(LsCast){.id=2001,.seed=11,.age=3};
        int cost=legacy==2?6:4;
        assert(ls_materials(&input,0)==cost+6&&submitted==2);
        assert(ls_equipped_rim.capability==(legacy?-(int)legacy:1)&&fabsf(rim_gain-.375f)<1.e-6f);
        assert(ls_materials(&input,6144-cost)==cost&&submitted==3);
        assert(ls_materials(&input,6144)==0&&submitted==3);
        input.blade=0;
        assert(ls_materials(&input,0)==cost&&submitted==4);
        ls_scene.pool[0].id=0;
        assert(!ls_materials(&input,0)&&submitted==4);
    }
    puts("Rim W at F3/22.5, Gla and CLIP simultaneously, paths 1/2, action before Gla under limited budget OK");
    reset();assert(tick(1));
    LsCast strike={.start=ls_scene.pose,.locked=ls_scene.pose};
    unsigned peaks[2]={0};
    for(unsigned j=0;j<2;j++){
        ls_scene.draw.n=0;strike.id=j?550:10;
        ls_geometry(&strike);
        assert(ls_scene.draw.n>=756);
        for(unsigned k=0;k<756;k++){
            unsigned rgba=ls_scene.draw.vertices[k].rgba;
            if(!j)assert((rgba>>8)==0x7cf6ff);
            if((rgba&255)>peaks[j])peaks[j]=rgba&255;
        }
    }
    assert(peaks[0]==125&&peaks[1]==195);
    unsigned changed=0;
    for(unsigned j=0;j<LS_LEN(ls_layers);j++){
        const LsLayer *l=ls_layers+j;
        float expected=l->id==3005&&(l->part==4||l->part==3||l->part==5)?.25f:
            ((l->id==2001&&l->part==31)||(l->id==2002&&l->part==15)||l->id==10100||l->id==25011)?.5f:1.f;
        assert(l->brightness==expected);
        if(expected!=1)changed++;
    }
    assert(changed==7);
    printf("1010 primary 100/200 peak opacity %u/%u, byte tint 7cf6ff, 7 shader brightness overrides OK\n",peaks[0],peaks[1]);

    reset();input.wire=2;input.line[LS_PATH-1][2]=400;
    input.flight=10;assert(tick(1)&&ls_scene.wire.stage==1&&ls_scene.draw.n>=768&&ls_scene.draw.n<=774);
    assert(ls_scene_draw(1)&&submitted==1&&ls_scene.wire.count==1);
    input.flight=10.02f;assert(tick(.02f)&&ls_scene.wire.stage==2);
    input.flight=18.01f;assert(tick(7.99f)&&ls_scene.wire.stage==2);
    input.flight=18.03f;assert(tick(.02f)&&ls_scene.wire.stage==3&&ls_scene.draw.n<100);
    input.wire=0;input.action++;assert(tick(1)&&!ls_scene.wire.stage&&!ls_scene.draw.n);
    input.wire=2;input.flight=0;assert(tick(1)&&ls_scene.wire.stage==1&&ls_scene.wire.count==1);
    input.wire=0;input.action++;event(50022,0);event(50023,0);
    input.events[0].kind=input.events[1].kind=LS_SHELL;
    assert(tick(1)&&count(50022)&&count(50023)&&!ls_scene.wire.stage);
    input.clock+=27;assert(tick(28)&&count(50022)&&!count(50023));
    input.clock+=18;assert(tick(19)&&!count(50022)&&!ls_scene.draw.n);
    puts("HunterWire 160/20 through 10, 21 parts switch at +8, cancel and finish lifetime OK");

    reset();
    for(unsigned i=0;i<LS_EVENTS;i++)event(10,3);
    assert(tick(1)&&ls_scene.shortage&&!ls_scene.draw.overflow&&submitted==1);
    unsigned full=peak;
    input.epoch++;
    for(unsigned i=0;i<LS_EVENTS;i++)event(40001,6);
    assert(tick(1));
    for(unsigned i=0;i<LS_EVENTS;i++)event(40001,4);
    assert(tick(1)&&ls_scene.drops&&!ls_scene.draw.overflow&&submitted==3);
    printf("Artificial saturation: %u/6144 vertices, %u/%u particles, %u optional samples culled\n",
           full,ls_scene.particles,LS_MAX_PARTICLES,ls_scene.drops);
    return 0;
}
