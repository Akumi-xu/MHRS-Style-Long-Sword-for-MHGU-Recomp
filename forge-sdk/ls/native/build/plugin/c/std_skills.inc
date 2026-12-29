/* EquipSkillParameter patch_014 #6430. Clocks in 60 Hz simulation frames.
   No target or shell pointer is retained by the skill gauges. */
typedef struct {
    void *actor;
    unsigned area, frost, wind, charge, hits;
    float ice, idle, timer;
} LsSkills;
static LsSkills ls_sk;

static unsigned ls_ice_cap(unsigned level)
{
    return level==3?100:level==2?80:level==1?45:0;
}
static unsigned ls_ice_percent(const LsSkills *s)
{
    return s->ice>=80 && s->frost==3?130:
           s->ice>=45 && s->frost>=2?120:s->ice>=15?105:100;
}
static unsigned ls_wind_stage(const LsSkills *s)
{
    return s->timer<=0?0:s->hits>=20?3:s->hits>=10?2:1;
}
static float ls_wind_rate(const LsSkills *s)
{
    static const float rates[3][3]={{1.05f,1.10f,1.20f},{1.07f,1.15f,1.30f},{1.10f,1.20f,1.40f}};
    unsigned stage=ls_wind_stage(s);
    return stage && s->wind ? rates[s->wind-1][stage-1]:1.f;
}
static void ls_wind_start(LsSkills *s)
{
    if(!s->wind)return;
    if(s->timer<=0)s->hits=0;
    s->timer=900.f;
}
static void ls_skill_hit(LsSkills *s,unsigned mv)
{
    if(s->timer>0){
        s->timer=900.f;
        if(s->hits<20)++s->hits;
    }
    float cost=mv>=36?12.f:mv>=16?10.f:6.f;
    s->ice=s->ice>cost?s->ice-cost:0.f;
    s->idle=0;
}
static void ls_skill_clock(LsSkills *s,float dt,unsigned sheathed,unsigned stance,unsigned neutral)
{
    if(sheathed||!s->wind||s->timer<=dt){s->timer=0;s->hits=0;}
    else s->timer-=dt;
    if(!s->frost){s->ice=s->idle=0;return;}
    if(sheathed||stance){
        s->idle=0;
        s->ice+=dt*(30.f/60.f);
    }else if(neutral){
        float delay=60.f-s->idle;
        if(delay>dt)delay=dt;
        s->idle+=delay;
        s->ice+=(dt-delay)*(2.f/60.f);
    }else s->idle=0;
    float cap=ls_ice_cap(s->frost);
    if(s->ice>cap)s->ice=cap;
}
/* GU reads one unsigned magnitude for the active element OR status.
   Frostcraft never multiplies status. Round once for both skills. */
static unsigned ls_skill_element(unsigned raw,unsigned flags,unsigned ice,unsigned charge)
{
    unsigned rate=(flags&0x2f0u)?ice:100;
    if(!(flags&(0x2f0u|0x2000fu)))return raw;
    unsigned n=(raw*rate*(10+charge)+500)/1000;
    return n>32767?32767:n;
}
