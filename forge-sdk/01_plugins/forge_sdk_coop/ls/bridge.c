/* Private SDK adapter. The linked Rust entry owns registration and lifecycle. */
#include <stdint.h>
#include <stdbool.h>
#include "world_settings.h"
#include "scene_packet.h"

typedef struct {unsigned w[6];} Hook;
extern Hook forge_hook_create(void*,void*,void**);
extern unsigned forge_mem_getMainTextAddr(void),coop_selected(void);
extern bool forge_fs_mountSaveData(void),forge_fs_fileExists(const char *);
extern void forge_fs_unmountSaveData(void);
extern void *fopen(const char *,const char *);
extern unsigned fread(void *,unsigned,unsigned,void *),fwrite(const void *,unsigned,unsigned,void *);
extern int fclose(void *);
extern unsigned ml_install(unsigned);
extern void ml_pad_refresh(void *),ml_std_after_update(void),ml_ls_scroll_animation(unsigned);
extern void ml_ls_draw_overlay(unsigned),ml_ls_hud_settings(void),ls_forge_frame(void);
extern unsigned ls_scene_frame(const LsPacket *);
static unsigned live, visible;
static unsigned (*original)(void *);

/* Only the SDK owns the equipment preference. No private tag in My Sets. */
unsigned world_style_selected(void){return live && coop_selected();}
void ml_scroll_hint(unsigned page){ml_ls_scroll_animation(page);}
void ml_scroll_on_hud(unsigned page,unsigned unused){(void)unused;visible=page;}
static unsigned sample(void *pad){
    unsigned result=original(pad);
    if(live)ml_pad_refresh(pad);
    return result;
}
#include "settings_base.inc"

static int loaded;
static int eq(const char *p,const char *end,const char *w){
    for(;p<end && *w && *p==*w;++w,++p){}
    return p==end&&!*w;
}
static int space(char c){return c==' '||c=='\t'||c=='\r';}
static void parse_options(const char *buf,unsigned len){
    int quick=-1,legacy=-1;
    unsigned seen=0;
    for(const char *p=buf,*end=buf+len,*e;p<end;p=e+(e<end)){
        for(e=p;e<end&&*e!='\n';++e){}
        while(p<e&&space(*p))++p;
        const char *start=p;
        while(p<e&&!space(*p)&&*p!='=')++p;
        const char *stop=p;
        while(p<e&&space(*p))++p;
        if(p==e||*p++!='=')continue;
        while(p<e&&space(*p))++p;
        if(p==e||*p<'0'||*p>'3')continue;
        unsigned n=*p++-'0';
        while(p<e&&space(*p))++p;
        if(p!=e)continue;
        if(eq(start,stop,"quick_sheathe_level"))quick=n;
        if(eq(start,stop,"sacred_quick_sheathe3")&&n<=1)legacy=n*3;
        for(unsigned i=0;i<SETTING_COUNT;++i)if(eq(start,stop,keys[i])&&n<=limit(i)){
            values=put(values,i,n);seen|=1u<<i;break;
        }
    }
    if(!(seen&(1u<<10))&&(legacy>=0||quick>=0))values=put(values,10,legacy>=0?legacy:quick);
    if(!(seen&(1u<<11))&&quick>=0)values=put(values,11,quick);
    values=capped(values);
}
static void load_options(void){
    if(loaded||!forge_fs_mountSaveData())return;
    if(forge_fs_fileExists(cfg)){
        void *f=fopen(cfg,"rb");
        if(!f)blocked=1;
        else{
            char data[4097];
            unsigned n=fread(data,1,sizeof data,f);
            if(fclose(f)||n>=sizeof data)blocked=1;
            else parse_options(data,n);
        }
    }
    loaded=1;
    forge_fs_unmountSaveData();
}
uint32_t ml_world_setting_changes(void){return values^LEGACY;}
uint32_t gu_native_mod_settings_v1(uint32_t op,uint32_t i,int32_t n){
    if(!op)return SETTING_COUNT;
    if(op==2&&i==255)return 3;
    if(i>=SETTING_COUNT)return 0;
    if(op==2)return get(values,i);
    if(op!=3||(unsigned)n>limit(i)||blocked||!loaded||!world_style_selected())return 0;
    unsigned next=put(values,i,n);
    if(next==values)return 1;
    if(next!=capped(next))return 0;
    char buf[1024];unsigned sz=0;
    for(unsigned j=0;j<SETTING_COUNT;++j){
        for(const char *p=keys[j];*p;++p){
            if(sz>=sizeof buf-5)return 0;
            buf[sz++]=*p;
        }
        buf[sz++]=' ';buf[sz++]='=';buf[sz++]=' ';
        buf[sz++]='0'+get(next,j);buf[sz++]='\n';
    }
    if(!forge_fs_mountSaveData())return 0;
    void *f=fopen(cfg,"wb");unsigned ok=0;
    if(f){
        unsigned wrote=fwrite(buf,1,sz,f);
        ok=!fclose(f)&&wrote==sz;
    }
    forge_fs_unmountSaveData();
    if(ok)values=next;
    return ok;
}
unsigned coop_init(void){
    if(live)return 1;
    unsigned base=forge_mem_getMainTextAddr();
    if(base!=0x200000)return 0;
    /* Never route a sample into a partially installed controller. */
    forge_hook_create((void*)(base+0x3de064),sample,(void**)&original);
    if(!original||!ml_install(base))return 0;
    return live=1;
}
void coop_update(void){
    if(!live)return;
    if(!loaded&&coop_selected())load_options();
    ml_std_after_update();
}
void coop_render(void){
    unsigned scroll=visible;visible=0;
    if(!world_style_selected())return;
    ls_forge_frame();
    ml_ls_draw_overlay(scroll);
}
void coop_editor(void){if(world_style_selected())ml_ls_hud_settings();}
