/* Existing 170968 dispatch -> 171350 reads +0x50, then asks 169548 for
   the physical multiplier. Restore the magnitude before the next target. */
static void ls_skill_damage(unsigned shell,void *manager,void *attack,void *target,void *point,
                            void *v1,void *v2,void *part,void *shape)
{
    void *a=ls_sk.actor;
    unsigned blade=a && (uptr)attack==(uptr)a+0x3020;
    unsigned own=blade || (a && shell);
    if(!own||!(ls_sk.frost||ls_sk.timer>0||ls_sk.charge)||!point||!target||
       !u16(attack,0x38)||byte(attack,0x3a)==66||
       world.actor!=(uptr)a||world.epoch!=ls_sk.area||!local_guild(a)||
       ls_sk.area!=byte(a,AREA)||(int16_t)u16(a,HP)<=0){
        world_original_monster_damage(manager,attack,target,point,v1,v2,part,shape);
        return;
    }
    unsigned charged=blade && world.move==W_SACRED && world.sacred_charge &&
                     world_owns_weapon_hit(attack) && world_hit>=W_SACRED_FIRST_HIT &&
                     world_hit<=W_SACRED_THIRD_HIT;
    unsigned ice=ls_ice_percent(&ls_sk),id=u16(attack,0x34);
    unsigned element=u16(attack,0x50),flags=word(attack,0x48);
    unsigned boosted=ls_skill_element(element,flags,ice,charged?ls_sk.charge:0);
    unsigned mv=u16(attack,0x9c);
    if(!mv)mv=u16(attack,0x38);
    unsigned previous=ls_wind_stage(&ls_sk);
    ls_skill_hit(&ls_sk,mv);
    LsSkillScale saved=ls_skill_scale;
    ls_skill_scale=(LsSkillScale){attack,id,ice};
    if(boosted!=element)*(uint16_t *)((uptr)attack+0x50)=boosted;
    if(ice!=ls_ice_percent(&ls_sk)||previous!=ls_wind_stage(&ls_sk)||
       ls_sk.hits==1||(charged&&ls_sk.charge))
        log_event("ls_skill_hit",mv,ice,(ls_sk.hits<<16)|(charged?ls_sk.charge:0),(element<<16)|boosted);
    world_original_monster_damage(manager,attack,target,point,v1,v2,part,shape);
    ls_skill_scale=saved;
    if(boosted!=element && u16(attack,0x34)==id && u16(attack,0x50)==boosted)
        *(uint16_t *)((uptr)attack+0x50)=element;
}
