#include "world_style_save.h"
static int forge_target(uint32_t address)
{
    return !(address&3) && ((address-0x03200000u)<0x00c00000u ||
                            (address-0xf0100000u)<0x08000000u);
}
int rise_shared_entry(uintptr_t base, unsigned off)
{
    const uint32_t *p=(const uint32_t *)(base+off);
    if(p[0]!=0xe51ff004u || !forge_target(p[1]))return 0;
    switch(off){
    case 0x2ab670:return p[2]==0xe1a04000 && p[3]==0xe3130040;
    case 0x3078b8:return p[2]==0xe24dd010 && p[3]==0xe7c3d01f;
    case 0x308b3c:return p[2]==0xe1a05001 && p[3]==0xe1a08000;
    case 0x169548:return p[2]==0xeeb70a00 && p[3]==0xe5d40010;
    case 0x16db68:return p[2]==0xe1a05001 && p[3]==0xe5d5006e;
    case 0x16bb38:return p[2]==0xe24dd004 && p[3]==0xed2d8b02;
    case 0x16c0c0:return p[2]==0xe24ddf53 && p[3]==0xe7c3d01f;
    case 0x9d8b4:
        return p[2]==0xed2d8b02 && (p[3]==0xe1a04001 ||
               (p[3]==0xe51ff004u && forge_target(p[4]) &&
                p[5]==0xe1a06000 && p[6]==0xe3540007));
    case 0x170968:return p[2]==0xe1a05002 && p[3]==0xe1a07000;
    case 0x2e846c:return p[2]==0xe24dd040 && p[3]==0xe7c3d01f;
    case 0x2ee508:return p[2]==0xe24dd004 && p[3]==0xed2d8b04;
    case 0x2f0c9c:return p[2]==0xe3a04000 && p[3]==0xe1a08003;
    case 0x2f4ee0:return p[2]==0xe3020749 && p[3]==0xe1a06004;
    case 0x2a2720:return p[2]==0xe1a05001 && p[3]==0xe1a0a000;
    case 0xe79c8:return p[2]==0xe3510002 && p[3]==0x812fff1e;
    case 0xe7a6c:return p[2]==0xe3510002 && p[3]==0x812fff1e;
    case 0x2878a0:return p[2]==0xe1a09000 && p[3]==0xe30103c4;
    case 0x280310:return p[2]==0xe1a04000 && p[3]==0xe3000fe8;
    case 0x23d80:return p[2]==0xe1a04000 && p[3]==0xe3a02001;
    case 0x24e54:return p[2]==0xed2d8b10 && p[3]==0xe24dd010;
    case 0x17260c:return p[2]==0xe1a06000 && p[3]==0xe59f0448;
    case 0x2a5ce4:return p[2]==0xeeb08a40 && p[3]==0xe1a04000;
    case 0x64b414:return p[2]==0xe59f015c && p[3]==0xe79f0000;
    case 0x9dbf8:return p[2]==0xe1d100b8 && p[3]==0xe1a04003;
    case 0x474674:return p[2]==0xe301036c && p[3]==0xe7945000;
    case 0xa4e7b4:return p[2]==0xe1a07000 && p[3]==0xe1a08001;
    default:return 0;
    }
}
