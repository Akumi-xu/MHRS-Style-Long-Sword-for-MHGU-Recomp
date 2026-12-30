/* GU 1.4 process-lifetime DTI. The V4 and V3 contracts both expose the
 * read-only selected(weapon) query in slot 1. Never register another SDK,
 * change an SDK preference, or interpret the rest of a foreign table. */
typedef unsigned (*LsSelected)(unsigned);
static LsSelected sdk_selected;
extern void forge_log(int,const char *,...);

static LsSelected ls_registry(const char *name, unsigned magic)
{
    unsigned id=((unsigned (*)(const char *,int))(game+0x7cbdb4))(name,-1);
    const uintptr_t *d=((const uintptr_t *(*)(unsigned))(game+0x7aef68))(id&0x7fffffff);
    if(!d || !d[1])return 0;
    const char *actual=(const char *)d[1];
    for(unsigned i=0;;++i){
        if(actual[i]!=name[i])return 0;
        if(!name[i])break;
    }
    if(d[8]!=magic || !d[9] || (d[9]&3u))return 0;
    const uintptr_t *api=(const uintptr_t *)d[9];
    return (LsSelected)api[1];
}

static void bind_registry(void)
{
    sdk_selected=ls_registry("mhgu::StyleRegistryV4",0x34475253);
    if(sdk_selected)forge_log(1,"[rise-ls] StyleRegistryV4 selected(7)");
    else{
        sdk_selected=ls_registry("mhgu::StyleRegistryV3",0x33475253);
        if(sdk_selected)forge_log(1,"[rise-ls] StyleRegistryV3 selected(7)");
    }
}

unsigned rise_sdk_style(void)
{
    if(!game || !sdk_selected)return 0;
    unsigned owner=*(unsigned *)(game+0x18a6190+56);
    if(!owner || ((unsigned (*)(void))(game+0x13effd4))()!=owner)return 0;
    return sdk_selected(7);
}
