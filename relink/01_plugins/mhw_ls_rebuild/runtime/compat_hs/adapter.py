"""Only alter the prepared Runtime adapter. Leave the old input kit intact."""


def install(c):
    path = c / 'gu_adapter.c'
    src = path.read_text(encoding='utf8')

    def replace(old, new):
        nonlocal src
        if src.count(old) != 1:
            raise ValueError(('Review staged LS adapter', old))
        src = src.replace(old, new)

    # On 1.0-preview the built-in registry has no public DTI in a pure
    # Runtime profile. A registered controller can return a synthetic Guild
    # result before the GU getter runs. Pair only our own synchronous queries
    # with the native observer. Zero leaves the standalone path unchanged.
    replace('static unsigned local_guild(void *a)\n{',
            '''__attribute__((visibility("default"))) volatile uptr ls_carrier_probe;
static unsigned local_guild(void *a)
{''')
    replace('    return ((int (*)(void *))(main_base+0x268818))(a)==0;',
            '''    int (*style)(void *)=(int (*)(void *))(main_base+0x268818);
    uptr previous=ls_carrier_probe;
    if(!previous)return style(a)==0;
    ls_carrier_probe=(uptr)a;
    int id=style(a);
    unsigned reached=ls_carrier_probe==1;
    ls_carrier_probe=previous;
    return reached && id==0;''')
    # The original layer function serves other weapons too. The local check
    # also excludes other players and registered styles before any LS state.
    replace('    unsigned round_continuation=0;',
            '    if(!local_guild(a))return original_layer(a,layer,motion,flags,blend,start,speed);\n'
            '    unsigned round_continuation=0;')
    # Both relinquished slots and the actual ARM target are checked by
    # layer_preflight() before the guest installer is called.
    replace('const u32 offsets[]={0x324,0x318,0x31c,0xc4,0x2f8};',
            'const u32 offsets[]={0x324,0x318,0x31c,0x2f8};')
    replace('const u32 expected[]={0x11998b0,0x2cbfcc,0x2e5810,0x2a1d8c,0x119f7a0};',
            'const u32 expected[]={0x11998b0,0x2cbfcc,0x2e5810,0x119f7a0};')
    replace('for(u32 i=0;i<5;++i)if(vt[offsets[i]/4]',
            'for(u32 i=0;i<4;++i)if(vt[offsets[i]/4]')
    replace('original_layer=(NativeLayer)vt[0xc4/4];', '')
    replace('''    uptr detours[]={(uptr)weapon,(uptr)common1,(uptr)common2,(uptr)layer_hook};
    for(u32 i=0;i<4;++i){''',
            '''    forge_hook_create((void *)(main_base+0x2a1d8c),(void *)layer_hook,(void **)&original_layer);
    if(!original_layer)return 0;
    uptr detours[]={(uptr)weapon,(uptr)common1,(uptr)common2};
    for(u32 i=0;i<3;++i){''')
    # The release build's preview_equipment only calls through. The real
    # attachment and sheathe work stays in +3078b8 and +308b3c.
    if 'return result; /* Combat builds do not need per-bone preview telemetry. */' not in src:
        raise ValueError('Review equipment telemetry before changing ownership')
    replace('''#if ML_ANIMATION_PREVIEW || ML_WORLD_COMBAT
    volatile uptr *equipment_vt=(volatile uptr *)(main_base+0x1752088);
    if(equipment_vt[0x28/4]!=main_base+0x3077f0){restore();return 0;}
    original_equipment=(NativeCall)equipment_vt[0x28/4];
    uptr equipment_detour=(uptr)preview_equipment;
    patches[4]=forge_patch_create((void *)(equipment_vt+0x28/4),&equipment_detour,4,0);patch_count=5;
    if(patches[4].address)forge_patch_enable(&patches[4]);
    if(!patches[4].enabled){restore();return 0;}
#endif''',
            '''#if !ML_WORLD_COMBAT || !ML_WORLD_STYLE_ENHANCED || ML_ANIMATION_PREVIEW
#error The Runtime layer bridge requires the ordinary combat build
#endif''')
    path.write_text(src, encoding='utf8', newline='\n')
