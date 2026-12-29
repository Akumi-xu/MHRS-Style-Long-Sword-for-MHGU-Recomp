enum { STD_FIELD, STD_ATTACK, STD_EXTRA, STD_CHARGE, STD_WORLD };
static const unsigned char std_core_offsets[]={0,4,21,52,57,85};
static void *std_core;
static unsigned std_core_ready, std_core_failed, std_core_active;
extern void forge_log(int,const char *,...);

/* 85 retained sound members. Each dependency group ends in its SRQR. */
static void **std_core_part(unsigned part)
{
    std_core_active=1;
    unsigned bit=1u<<part;
    if(std_core_failed&bit)return 0;
    if(!std_core){
        void *rm=*(void **)(main_base+0x2126a64);
        if(!rm)return 0;
        uptr *vt=*(uptr **)rm;
        std_core=((void *(*)(void *,void *,const char *,unsigned))vt[0x30/4])
            (rm,(void *)(main_base+0x2124df0),"arc/forge/rise_ls_core",2);
        if(!std_core)return 0;
        forge_log(1,"[rise-ls] queued sound core (85 entries)");
    }
    unsigned first=std_core_offsets[part],end=std_core_offsets[part+1];
    unsigned flags=byte(std_core,0x50);
    if(flags&0x50)goto failed;
    if(!(flags&1))return 0;
    void **children=*(void ***)((uptr)std_core+0x64);
    if(word(std_core,0x68)!=std_core_offsets[STD_WORLD+1]||!children)goto failed;
    if(std_core_ready&bit)return children+first;
    for(unsigned i=first;i<end;i++){
        if(!children[i])return 0;
        flags=byte(children[i],0x50);
        if(flags&0x50)goto failed;
        if(!(flags&1))return 0;
    }
    std_core_ready|=bit;
    return children+first;
failed:
    forge_log(3,"[rise-ls] invalid core group=%u flags=%u count=%u",part,flags,word(std_core,0x68));
    std_core_failed|=bit;
    return 0;
}

static void *std_sound_request(unsigned part,const char *path)
{
    void **children=std_core_part(part);
    if(!children)return 0;
    void *r=children[std_core_offsets[part+1]-std_core_offsets[part]-1];
    if(word(r,0)==main_base+0x1794210&&world_resource_path((const char *)r+8,path))return r;
    std_core_failed|=1u<<part;
    forge_log(3,"[rise-ls] wrong sound request group=%u",part);
    return 0;
}
