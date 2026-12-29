static void ls_skills_tick(void *a,float delta)
{
    if(ls_sk.actor!=a || ls_sk.area!=byte(a,AREA))
        ls_sk=(LsSkills){.actor=a,.area=byte(a,AREA)};
    ls_sk.frost=gu_native_mod_settings_v1(WORLD_SETTINGS_READ,WORLD_FROSTCRAFT,0);
    ls_sk.wind=gu_native_mod_settings_v1(WORLD_SETTINGS_READ,WORLD_WIND_MANTLE,0);
    ls_sk.charge=gu_native_mod_settings_v1(WORLD_SETTINGS_READ,WORLD_CHARGE_MASTER,0);
    unsigned state=u16(a,STATE),action=u16(a,ACTION);
    unsigned bound=world.actor==(uptr)a && world.epoch==ls_sk.area && state==16 &&
                   world.move && u16(a,MOTION)==0x500+world.slot;
    unsigned special=bound && world.move==W_SHEATHE;
    unsigned sacred=bound && world.move==W_SACRED;
    /* GU marks Sakura sheathed at the beginning of the finisher, before
       the blade returns to its scabbard or branches to another stance. */
    unsigned sakura=u16(a,MOTION)==0x500+w_clip(W_SAKURA_END)->slot && real(a,FRAME)<RISE_SAKURA_SEATED;
    unsigned stance=(special && real(a,FRAME)>=(world.slot==WORLD_IAI_SHEATHE_FAST_SLOT?RISE_FAST_IAI_SEATED:76)) ||
                    (sacred && (world.source==W_SACRED_CHARGE||world.source==W_SACRED_CHARGE_LOOP||
                                w_sacred_is_step(world.source)));
    unsigned sheathed=!(byte(a,DRAWN)&1) && !special && !sacred && !sakura;
    unsigned neutral=!world.move&&((state==1&&action==0)||(state==2&&action<=2));
    ls_skill_clock(&ls_sk,delta,sheathed,stance,neutral);
}
unsigned ml_ls_skill_hud(unsigned actor)
{
    if(!actor||actor!=(uptr)ls_sk.actor)return 0;
    /* Wind Mantle may draw by itself. Never export an ice bar for an empty slot. */
    unsigned hud=ls_wind_stage(&ls_sk)<<16;
    if(ls_sk.frost)hud|=(unsigned)ls_sk.ice | (ls_ice_cap(ls_sk.frost)<<8);
    return hud;
}
