// Relink a2f1aae, GU 1.4.0, Dec 28 Frontier/Newtype mix. Each profile
// requires the displaced GU tail and the complete matching handler prefix.
static int ls_dec28_chain(unsigned off,const uint32_t *p,const uint32_t *d)
{
    static const struct {
        uint32_t off,tail[2],code[12];
    } entries[]={
        {0x2f0c9c,{0xe3a04000,0xe1a08003},{ // em147_eva01_brachydios, HP
            0xe92d4ff0,0xe28db01c,0xe24dd004,0xed2d8b02,0xe24dd050,0xe58d000c,
            0xe1a06003,0xe59fa454,0xe1a05002,0xe1a04001,0xe79fa00a,0xeb003b4f}},
        {0x2f4ee0,{0xe3020749,0xe1a06004},{ // em164_landconquest_lagiacrus
            0xe92d4830,0xe28db008,0xe59f5030,0xe1a04000,0xe79f5005,0xeb003dfd,
            0xe1a00004,0xebfffe21,0xe3500000,0x0a000001,0xe3a00001,0xe8bd8830}},
        {0xa4e7b4,{0xe1a07000,0xe1a08001},{ // hc_espinas_gear, polygon draw
            0xe92d4ff0,0xe28db01c,0xe24dd004,0xed2d8b06,0xe24dd038,0xe59fa3f4,
            0xe1a04001,0xe1a05000,0xe08fa00a,0xe59a601c,0xeb001526,0xe1a00005}},
        {0x09dbf8,{0xe1d100b8,0xe1a04003},{ // mh4g_core, mounting
            0xe92d503f,0xed2d0b10,0xe10f1000,0xe92d0003,0xeb004cc3,0xe3500000,
            0xe8bd0003,0x0a000006,0xe28d0040,0xeb0080c4,0xe3500000,0xecbd0b10}},
        {0x0e7a6c,{0xe3510002,0x812fff1e},{ // estrellian, SP flag
            0xe92d4ff0,0xe28db01c,0xe24dd004,0xe59f61b0,0xe1a04001,0xe1a05000,
            0xe79f6006,0xeb007054,0xe1a00005,0xe1a01004,0xe12fff36,0xe3550000}},
        {0x2a2720,{0xe1a05001,0xe1a0a000},{ // mh4g_core, Arts gain
            0xe92d503f,0xed2d0b10,0xe10f1000,0xe92d0003,0xeb004e8a,0xe3500000,
            0xe8bd0003,0x0a000006,0xe28d0040,0xeb0083d5,0xe3500000,0xecbd0b10}},
    };
    for(unsigned i=0;i<sizeof(entries)/sizeof(entries[0]);++i)
        if(off==entries[i].off)
            return p[2]==entries[i].tail[0] && p[3]==entries[i].tail[1] &&
                world_hook_head_matches(d,entries[i].code,12);
    // Only the function start is wrapped. The existing nested mh4g_core
    // instruction callback at +12 must stay intact for em149_beetles.
    if(off==0x09d8b4 && p[2]==0xed2d8b02 && p[3]==0xe51ff004 &&
       p[4] && !(p[4]&3) && p[5]==0xe1a06000 && p[6]==0xe3540007){
        static const uint32_t outer[]={
            0xe92d4df0,0xe28db018,0xe24ddf6e,0xe24ddb03,0xe58d300c,0xe1a05003,
            0xe59f413c,0xe1a06002,0xe1a07001,0xe1a08000,0xe79f4004,0xeb0087dd};
        static const uint32_t inner[]={
            0xe92d503f,0xed2d0b10,0xe10f1000,0xe92d0003,0xeb004b3d,0xe3500000,
            0xe8bd0003,0x0a000006,0xe28d0040,0xeb007dfd,0xe3500000,0xecbd0b10};
        return world_hook_head_matches(d,outer,12) &&
            world_hook_head_matches((const uint32_t *)(uintptr_t)p[4],inner,12);
    }
    return 0;
}

// Runtime AROUND calls continue into the existing Forge chain via call_next.
// Compare post-jump GU words and the actual handler, never a fixed NRO base.
static int ls_mixed_entry(unsigned off,const uint32_t *entry,const uint32_t *detour)
{
    if(!detour || (entry[1]&3u) || entry[0]!=0xe51ff004u)return 0;
    if(ls_dec28_chain(off,entry,detour))return 1;
    switch(off){
    case 0x2f0c9c: { // rise_mobile_medicine.nro
        // Relink a342dce with the Runtime medicine module: existing Forge handler below it.
        static const uint32_t prior[]={
            0xe92d4ff0,0xe28db01c,0xe24dd004,0xed2d8b02,0xe24dd050,0xe58d000c,
            0xe1a06003,0xe59fa48c,0xe1a05002,0xe1a04001,0xe79fa00a,0xeb003d12
        };
        if(entry[2]==0xe3a04000u && entry[3]==0xe1a08003u &&
            world_hook_head_matches(detour,prior,sizeof(prior)/sizeof(*prior)))return 1;
        static const uint32_t head[]={
            0xe3510000,0xe52de004,0xda000004,0xe59fc030,0xe08fc00c,0xe59ce074,
            0xe150000e,0xa000004,0xe59fc020,0xe49de004,0xe08fc00c,0xe59cc080
        };
        return entry[2]==0xe3a04000u && entry[3]==0xe1a08003u &&
            world_hook_head_matches(detour,head,sizeof(head)/sizeof(*head));
    }
    case 0x171350: { // em013_06_jhen_mohran.nro
        static const uint32_t head[]={
            0xe24dd0d0,0xe88d1fff,0xe58de038,0xe10f2000,0xe58d203c,0xe28d00d0,
            0xe58d0034,0xe28d0040,0xec800b20,0xe1a0000d,0xe3a01051,0xeb0033f3
        };
        return entry[2]==0xed2d8b10u && entry[3]==0xe24dd050u &&
            world_hook_head_matches(detour,head,sizeof(head)/sizeof(*head));
    }
    case 0x2a5ce4: { // rise_mobile_medicine.nro
        static const uint32_t head[]={
            0xe59f3038,0xe08f3003,0xe593300c,0xe1530000,0xa000003,0xe59f3028,
            0xe08f3003,0xe5933010,0xe12fff13,0xeeb50ac0,0xeef1fa10,0x5afffff8
        };
        return entry[2]==0xeeb08a40u && entry[3]==0xe1a04000u &&
            world_hook_head_matches(detour,head,sizeof(head)/sizeof(*head));
    }
    case 0x9d8b4: { // em132_iceblast_brachydios.nro
        static const uint32_t head[]={
            0xe92d4ff0,0xe28db01c,0xe24dd004,0xed2d8b02,0xe24dd048,0xe59b4008,
            0xe1a0a003,0xe59f82e8,0xe1a07002,0xe1a05001,0xe1a06000,0xe79f8008
        };
        return entry[2]==0xed2d8b02u && entry[3]==0xe1a04001u &&
            world_hook_head_matches(detour,head,sizeof(head)/sizeof(*head));
    }
    case 0x170968: {
        // Damage Numbers r51, slot 0. Match the full save/dispatch/restore
        // stub as well as the displaced GU function's continuation.
        static const uint32_t numbers_r51[]={
            0xe92d5fff,0xed2d0b20,0xed6d0b20,0xe10f2000,0xeef13a10,
            0xe92d000c,0xe24dd008,0xe3a00000,0xe1a0100d,0xeb00058e,
            0xe58d0000,0xe59d2008,0xe59d300c,0xe128f002,0xeee13a10,
            0xe28dd010,0xecfd0b20,0xecbd0b20,0xe8bd5fff,0xe51df148
        };
        if(entry[2]==0xe1a05002u && entry[3]==0xe1a07000u &&
           world_hook_head_matches(detour,numbers_r51,sizeof(numbers_r51)/sizeof(*numbers_r51)))return 1;
        // mhgu-sdk.nro
        static const uint32_t head[]={
            0xe92d4ff0,0xe28db01c,0xe24dd09c,0xe58d3024,0xe1a05000,0xe59f0240,
            0xe1a07002,0xe1a0a001,0xe79f0000,0xe58d0020,0xeb015cc2,0xe59b6014
        };
        return entry[2]==0xe1a05002u && entry[3]==0xe1a07000u &&
            world_hook_head_matches(detour,head,sizeof(head)/sizeof(*head));
    }
    case 0x2f4ee0: { // em164_landconquest_lagiacrus.nro
        static const uint32_t head[]={
            0xe92d4830,0xe28db008,0xe1a04000,0xe59f0030,0xe08f0000,0xe5905008,
            0xeb005675,0xe1a00004,0xebfffd3a,0xe3500000,0xa000001,0xe3a00001
        };
        return entry[2]==0xe3020749u && entry[3]==0xe1a06004u &&
            world_hook_head_matches(detour,head,sizeof(head)/sizeof(*head));
    }
    case 0xa4e7b4: { // cyan_sharpness.nro
        static const uint32_t head[]={
            0xe92d4ff0,0xe28db01c,0xe24dd004,0xed2d8b06,0xe24dd038,0xe59f8430,
            0xe1a09001,0xe1a05000,0xe08f8008,0xe598a038,0xeb0028af,0xe1a00005
        };
        return entry[2]==0xe1a07000u && entry[3]==0xe1a08001u &&
            world_hook_head_matches(detour,head,sizeof(head)/sizeof(*head));
    }
    default:return 0;
    }
}
