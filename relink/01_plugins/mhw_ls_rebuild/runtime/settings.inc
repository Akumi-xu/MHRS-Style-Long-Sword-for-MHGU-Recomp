// Preserve the historical bit layout. The old Iai switch at bit 26 has no key.
#define QUICK ((3u<<17)|(3u<<19))
#define LEGACY (QUICK|1|2|16|256|2048|16384)
static unsigned values=QUICK|1|4|16|256|(2<<9)|2048|16384;
static const char *keys[]={
#include "keys.h"
};
static const unsigned shifts[]={1,2,3,4,7,8,9,11,13,14,17,19,22,24,27,29,21};
enum { SETTING_COUNT=sizeof(shifts)/sizeof(shifts[0]) };
_Static_assert(sizeof(keys)/sizeof(keys[0])==SETTING_COUNT,"LS settings key order");
static const char cfg[]="save_0/gu_world_style_settings.ini";
static int blocked;
static unsigned limit(unsigned i){return (i==6||i==7)?2:(i>=10&&i<=15)?3:1;}
static unsigned mask(unsigned i){return limit(i)>1?3:1;}
static unsigned get(unsigned v,unsigned i){return (v>>shifts[i])&mask(i);}
static unsigned put(unsigned v,unsigned i,unsigned n){return (v&~(mask(i)<<shifts[i]))|(n<<shifts[i]);}
static unsigned capped(unsigned v){
    int used=get(v,10)||get(v,11);
    for(unsigned i=12;i<=15;i++)if(get(v,i)&&++used>3)v=put(v,i,0);
    return v;
}
static void load_settings(void){
    if(!host->save_exists(host,cfg))return;
    void *data=NULL;int len;
    if(host->save_read(host,cfg,&data,&len,4096)){blocked=1;return;}
    char buf[4097];memcpy(buf,data,len);buf[len]=0;host->asset_free(data);
    int quick=-1,legacy=-1,seen=0;
    for(char *p=buf,*end;p;p=end){
        end=strchr(p,'\n');if(end)*end++=0;
        char key[96],extra;unsigned n;
        if(sscanf(p," %95[^= \t] = %u %c",key,&n,&extra)!=2)continue;
        if(!strcmp(key,"quick_sheathe_level")&&n<=3)quick=n;
        if(!strcmp(key,"sacred_quick_sheathe3")&&n<=1)legacy=n*3;
        for(unsigned i=0;i<SETTING_COUNT;i++)if(!strcmp(key,keys[i])&&n<=limit(i)){
            values=put(values,i,n);seen|=1<<i;
        }
    }
    if(!(seen&(1<<10))&&(legacy>=0||quick>=0))values=put(values,10,legacy>=0?legacy:quick);
    if(!(seen&(1<<11))&&quick>=0)values=put(values,11,quick);
    values=capped(values);
}
static unsigned settings(unsigned op,unsigned i,unsigned n){
    if(!op)return SETTING_COUNT;
    if(op==2&&i==255)return 3;
    if(i>=SETTING_COUNT)return 0;
    if(op==2)return get(values,i);
    if(op!=3||n>limit(i)||blocked)return 0;
    unsigned next=put(values,i,n);
    if(next==values)return 1;
    if(next!=capped(next))return 0;
    char buf[1024];int len=0;
    for(unsigned j=0;j<SETTING_COUNT;j++){
        int count=snprintf(buf+len,sizeof buf-len,"%s = %u\n",keys[j],get(next,j));
        if(count<0||(unsigned)count>=sizeof buf-len)return 0;
        len+=count;
    }
    if(host->save_write(host,cfg,buf,len))return 0;
    values=next;return 1;
}
