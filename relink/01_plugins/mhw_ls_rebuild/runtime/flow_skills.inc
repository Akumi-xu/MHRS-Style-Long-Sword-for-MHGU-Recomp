/* Rise LS only. GU 1.4.0 reads the equipment skill bitmap at 0x2864c4. */
#include "flow_graph.h"
static unsigned ls_gu_skill(void *a,unsigned id)
{
    return a&&word(a,0x13c4)&&((unsigned (*)(void *,unsigned))(main_base+0x2864c4))(a,id);
}

/* 0x2cde38 accepts any one of these activations. Apply to the authored
 * rate, never to the previous tick or GU's moving WeaponOff (1/3). */
static float ls_gu_sheathe(void *a,float rate)
{
    return ls_gu_skill(a,93)||ls_gu_skill(a,314)||ls_gu_skill(a,279)||ls_gu_skill(a,297)
        ?rate*1.4f:rate;
}

static float ls_gu_special_rate(void *a,unsigned fast,unsigned level,float frame)
{
    /* MOT156 (Lv3) is already fast. Keep the B node and 4.5 s hold. */
    if(frame<(fast?LS_FAST_B:LS_IAI_B))
        return ls_gu_sheathe(a,fast?1.f:world_quick_rate(level));
    return frame>=(fast?63.f:129.f)?142.f/(4.5f*60.f):1.f;
}

static float ls_gu_sacred_close(void *a,unsigned level,float frame)
{
    if(frame<WORLD_SACRED_QUICK_FRAME)return 1.f;
    float rate=world_sacred_close_rate(level);
    return frame<WORLD_SACRED_SHEATHE?ls_gu_sheathe(a,rate):rate;
}

/* Latch at contact creation. Carrying a live attack through floor binding
 * must keep its qualification. A new grounded contact has its own ID. */
static unsigned ls_air_cut;
static unsigned ls_gu_air_cut(int hit,unsigned source)
{
    if(hit>=W_AIR_SPIRIT_HIT_FIRST&&hit<=W_AIR_SPIRIT_HIT_LAST){
        unsigned offset=hit-W_AIR_SPIRIT_HIT_FIRST;
        /* Near landings open separate F0..10 hits. */
        return offset!=3&&offset!=7&&offset!=9&&offset!=11;
    }
    if(hit==W_KICK_TOE)return source==W_KICK_LEAP||source==W_KICK_FALL;
    if(hit==W_KICK_DROP_HIT||hit==W_KICK_DROP_SECOND||hit==W_KICK_DROP_THIRD)
        return source==W_KICK_HIT||source==W_KICK_DROP;
    return 0;
}

/* Only the actual Jumping Slash corresponds to GU w07 row 14 (MV 26).
 * The stock type handles Airborne and its native mount contribution. */
static void ls_gu_jump_type(void *hit,int source)
{
    if(source==W_JUMP_SLASH_HIT&&byte(hit,0x3a)==1&&!(word(hit,0x40)&0x80000000u))
        *(uint8_t *)((uptr)hit+0x3a)=36;
}

/* Multi-hit contacts stay non-mounting. GU 0x177db8 also tests bit 31
 * and even a zero mount byte adds one. Only supplement our type-1 rows,
 * excluding stock 34/35/36/73 and sign-flagged contacts (0x177450).
 * Use the original float loaded by 0x177470. Do not change MV or element. */
static float ls_gu_air_rate(void *a,void *hit)
{
    if(!hit||byte(hit,0x3a)!=1||(word(hit,0x40)&0x80000000u)||!u16(hit,0x38)||
       !a||world.actor!=(uptr)a)return 1.f;
    /* GU 0x176b58 takes a blade's owner from +0x0c. Our delayed attacks
     * belong to the registered shell there, and reference the hunter at +0x70. */
    if((uptr)hit==(uptr)a+0x3020){
        if(byte(hit,0x10)||word(hit,0xc)!=(uptr)a)return 1.f;
    }else if(byte(hit,0x10)!=2||byte(hit,0x6e)||word(hit,0x70)!=(uptr)a)return 1.f;
    if(world.epoch!=byte(a,AREA)||!local_guild(a)||!ls_gu_skill(a,199))return 1.f;
    return *(const float *)(main_base+0x1776d4);
}
