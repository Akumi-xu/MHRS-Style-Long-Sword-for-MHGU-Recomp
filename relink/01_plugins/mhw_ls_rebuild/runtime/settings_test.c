// Standalone storage fixture, never opens a game save.
#include <stdio.h>
#include <assert.h>
#include <string.h>
static char data[1024]="quick_sheathe_level = 1\nsacred_quick_sheathe_level = 2\nred_silk_x = 7\nworld_iai = 1\n";
static int fail;
typedef struct Store {
    int (*save_exists)(struct Store *,const char *);
    int (*save_read)(struct Store *,const char *,void **,int *,int);
    int (*save_write)(struct Store *,const char *,const void *,int);
    void (*asset_free)(void *);
} Store;
static int exists(Store *s,const char *p){return 1;}
static int read_cfg(Store *s,const char *p,void **d,int *n,int max){
    *d=data;*n=(int)strlen(data);return 0;
}
static int write_cfg(Store *s,const char *p,const void *d,int n){
    if(fail)return 1;
    assert(n<sizeof data);memcpy(data,d,n);data[n]=0;return 0;
}
static void release(void *p){}
static Store fixture={exists,read_cfg,write_cfg,release},*host=&fixture;
#include "settings.inc"
int main(void){
    unsigned defaults=values;
    assert(settings(0,0,0)==17 && settings(2,255,0)==3);
    assert(!strcmp(keys[16],"split_dash_weapon"));
    load_settings();
    assert(get(values,10)==2 && get(values,11)==1 && get(values,6)==2);
    assert(!get(values,16)&&!(values&(1u<<26))&&strstr(data,"world_iai = 1"));
    assert(settings(3,12,1)&&settings(3,13,3)&&!settings(3,14,2));
    assert(!strstr(data,"world_iai"));
    assert(settings(3,10,0)&&!settings(3,14,2));
    assert(settings(3,11,0)&&settings(3,14,2)&&settings(3,16,1));
    assert(!settings(3,16,2)&&!settings(3,17,0));
    assert(strstr(data,"split_dash_weapon = 1")&&(values&(1u<<21)));
    strcat(data,"world_iai = 1\n");
    unsigned before=values;
    fail=1;
    assert(!settings(3,14,0)&&before==values);
    values=defaults;load_settings();
    assert(before==values);
    assert(settings(2,16,0)==1 && !(values&(1u<<26)));
    puts("PASS settings defaults, retired Iai ignored, split controls, bounds, slots, failed write, reload");
}
