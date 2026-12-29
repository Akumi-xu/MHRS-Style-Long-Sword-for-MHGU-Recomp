/* Ordinary Rise only. Sample the real action, gauge and game camera.
 * No private GU effects, PEL references or fallback draw hooks. */
#include "scene_guest.inc"
static struct {
    void *actor;
    unsigned area,tier,paid,gauge,divide_link,draw_credit,pre_spend,spend_action;
    unsigned binding,serial,sound_mask,heading,seen;
    float last_frame;
    struct {
        unsigned serial,warning,contact,scanned;
        unsigned char connected[128];
        float touched;
    } moon;
} sv;
/* GU171350 separates rModel groups from the long-lived W07 controller.
 * Main+310e4c has two local callers, +310b74/+3114a0. Each passes the
 * seven adjacent output bytes (1,0,20,21,22,23,23-color). Let GU choose
 * the base pose; only withhold its four rank-overlay selections. The HUD,
 * resources, MRL, group 20 and actual gauge are not touched. */
static unsigned ls_owns_sword(void *a){
    if(!a||a!=sv.actor||a!=lsfx.actor||!rise_ls_control_mode||
       byte(a,AREA)!=sv.area||!local_guild(a))return 0;
    void *w=(void *)(uptr)word(a,0x23a0);
    return w&&word(w,0x30)==(uptr)a;
}
typedef unsigned char *LsFlag;
typedef void (*LsRankQuery)(uptr,unsigned,void *,LsFlag,LsFlag,LsFlag,LsFlag,LsFlag,LsFlag,LsFlag);
static LsRankQuery ls_gu_rank;
static void ls_model_rank(uptr x,unsigned motion,void *a,LsFlag one,LsFlag zero,LsFlag base,
                          LsFlag white,LsFlag yellow,LsFlag red,LsFlag pulse){
    ls_gu_rank(x,motion,a,one,zero,base,white,yellow,red,pulse);
    if(!ls_owns_sword(a)||!pulse||
       (uptr)one!=(uptr)pulse+6||(uptr)zero!=(uptr)pulse+5||(uptr)base!=(uptr)pulse+4||
       (uptr)white!=(uptr)pulse+3||(uptr)yellow!=(uptr)pulse+2||(uptr)red!=(uptr)pulse+1)return;
    unsigned bits=*white|(*yellow<<1)|(*red<<2)|(*pulse<<3);
    if(!bits)return;
    *white=*yellow=*red=*pulse=0;
    if((sv.seen&bits)!=bits){
        sv.seen|=bits;
        log_event("ls_rank_hidden",bits,word(a,0x3330),motion,*base);
    }
}
/* Some native W07 instances outlive their motion and never enter the
 * hunter's request vtable. Ignore only these three complete resource
 * names on the current local hunter or its primary weapon. No emitter
 * allocation, material edits, private bank, or fallback visuals. */
static void ls_effect_pass(unsigned type,void *draw,u32 b,u32 c,u32 d){
    static const unsigned original[]={0xa956d8,0xa7b580,0xab1bec};
    if(sv.actor&&draw){
        void *fx=(void *)(uptr)word(draw,8);
        void *res=fx?(void *)(uptr)word(fx,0xf4):0;
        if(res&&byte(res,8)=='e'&&byte(res,18)=='w'&&byte(res,19)=='0'&&byte(res,20)=='7'){
            const char *name=(const char *)res+8;
            uptr bound=word(fx,0x30);
            unsigned hit=world_resource_path(name,"effect/pl/w07/w07_000")?16:
                         world_resource_path(name,"effect/pl/w07/w07_100")?32:
                         world_resource_path(name,"effect/pl/w07/w07_500")?64:0;
            if(hit&&ls_owns_sword(sv.actor)&&(bound==(uptr)sv.actor||bound==word(sv.actor,0x23a0))){
                if(!(sv.seen&hit)){
                    sv.seen|=hit;
                    log_event("ls_w07_hidden",hit,type,u16(sv.actor,ACTION),u16(sv.actor,MOTION));
                }
                return;
            }
        }
    }
    ((void (*)(void *,u32,u32,u32))(main_base+original[type]))(draw,b,c,d);
}
static void ls_object_pass(void *g,u32 b,u32 c,u32 d){ls_effect_pass(0,g,b,c,d);}
static void ls_glow_pass(void *g,u32 b,u32 c,u32 d){ls_effect_pass(1,g,b,c,d);}
static void ls_line_pass(void *g,u32 b,u32 c,u32 d){ls_effect_pass(2,g,b,c,d);}
static unsigned ls_install_w07(void){
    const u32 *site=(const u32 *)(main_base+0x310e4c);
    if(!rise_shared_entry(main_base,0x310e4c)&&
       (site[0]!=0xe92d4ff0||site[1]!=0xe24dd004||site[2]!=0xe1a06001||site[3]!=0xe59d8028))return 0;
    forge_hook_create((void *)site,(void *)ls_model_rank,(void **)&ls_gu_rank);
    if(!ls_gu_rank)return 0;
    static const unsigned slot[]={0x1790850,0x17901d0,0x1790cd8};
    static const unsigned original[]={0xa956d8,0xa7b580,0xab1bec};
    static const uptr pass[]={(uptr)ls_object_pass,(uptr)ls_glow_pass,(uptr)ls_line_pass};
    for(unsigned i=0;i<3;i++){
        uptr *dst=(uptr *)(main_base+slot[i]);
        if(*dst!=main_base+original[i]){
            log_event("ls_w07_owned_elsewhere",i,slot[i],*dst,0);
            continue;
        }
        PublicPatch *p=patches+patch_count++;
        *p=forge_patch_create(dst,pass+i,4,0);
        if(p->address)forge_patch_enable(p);
        if(!p->enabled||*dst!=pass[i])return 0;
    }
    return 1;
}

static unsigned std_quest_stage(void){
    void *q=*(void **)(main_base+0x188ad90);
    return q&&word(q,0)==main_base+0x1753b30?byte(q,0x50):~0u;
}
static void std_blossom(void *a,unsigned kind){
    /* Per-attack/target gating is owned by the real shell capture. */
    if(kind==W_SAKURA_FIRST_SHELL||kind==W_SAKURA_SECOND_SHELL)
        ls_emit(a,25011,0,(const float *)((uptr)a+0x3040),LS_SHELL);
}
static void std_helm_hit(void *a,const float *p,unsigned tier,unsigned index){
    (void)tier;
    if(index<7)ls_emit(a,40001,0,p,LS_HELM);
}
static void std_hit(void *a,const float *p,unsigned shell){
    ls_emit(a,40001,0,p,shell?LS_SHELL:LS_CAST);
}
#include "scene_paid.inc"

/* Collision probes only. The original EFX 1301 mesh supplies the surface. */
static void ls_floor_point(unsigned i,float *p){
    const HarvestSpoke *s=harvest_spokes+(i&127);
    p[0]=world_harvest.center[0]+2000*s->dx;
    p[1]=s->height[20]+60.f;
    p[2]=world_harvest.center[2]+2000*s->dz;
}
static void std_rim_prepare(void *a){
    if(harvest_prepared!=128||sv.moon.scanned==128)return;
    for(unsigned j=0;j<4;j++){
        unsigned i=sv.moon.scanned++,next=(i+1)&127;
        const HarvestSpoke *s=harvest_spokes+i,*t=harvest_spokes+next;
        if(!s->prepared||!t->prepared||s->steps<20||t->steps<20||
           harvest_abs(s->height[20]-t->height[20])>110)continue;
        _Alignas(16) float p[4]={0},q[4]={0};
        ls_floor_point(i,p);ls_floor_point(next,q);
        float y;
        if(!harvest_floor(a,(p[0]+q[0])*.5f,(p[2]+q[2])*.5f,
                          (s->height[20]+t->height[20])*.5f,52,&y))continue;
        if(harvest_blocked(a,p,q)||harvest_blocked(a,q,p))continue;
        sv.moon.connected[i]=1;
    }
}
static void ls_ring(void *a){
    if(world_harvest.actor!=a||world_harvest.area!=sv.area||world_harvest.frames<=0)return;
    if(sv.moon.serial!=world_harvest.cast_serial)sv.moon=(__typeof__(sv.moon)){.serial=world_harvest.cast_serial};
    std_rim_prepare(a);
    float elapsed=5400.f-world_harvest.frames;
    if(elapsed<140||harvest_prepared<128)return;
    float dx=real(a,0x40)-world_harvest.center[0],dz=real(a,0x48)-world_harvest.center[2];
    float r2=dx*dx+dz*dz;
    sv.moon.warning=r2>1450.f*1450.f;
    if(!sv.moon.contact&&r2>=1750.f*1750.f&&r2<2100.f*2100.f&&world_harvest_inside(a)){
        sv.moon.contact=1;sv.moon.touched=elapsed;
        ls_emit(a,3005,0,(float *)((uptr)a+0x40),LS_RIM_FX);
    }
}
#include "scene_moves.inc"

static void std_release_bank(unsigned stage){
    (void)stage;
    if(sv.actor||lsfx.actor)forge_log(1,"[rise-ls] cleared Sunbreak scene at quest end");
    ls_drop();
    std_core_active=0;
}
void ml_std_after_update(void){
    ls_present();
    unsigned stage=std_quest_stage();
    if(stage==2||stage==1){
        if(!std_core_active&&rise_ls_control_mode&&world_scroll_actor())std_core_part(STD_ATTACK);
        return;
    }
    if(stage!=0&&world_scroll_quest_actor())return;
    if(!sv.actor&&!std_core_active&&!lsfx.actor)return;
    __atomic_store_n(&std_dry_owner,0,__ATOMIC_RELAXED);
    __atomic_store_n(&std_mix_owner,0,__ATOMIC_RELAXED);
    ls_sk=(LsSkills){0};
    world_wire.actor=world_harvest.actor=0;
    std_release_bank(stage);
    sv.actor=0;
}
static void std_tick(void *a){
    if(!a||!local_guild(a)||(short)u16(a,HP)<=0){
        sv.actor=0;
        __atomic_store_n(&std_mix_owner,0,__ATOMIC_RELAXED);
        ls_drop();return;
    }
    u32 sound_owner=rise_ls_extra_request?(u32)(uptr)a:0;
    __atomic_store_n(&std_mix_owner,sound_owner,__ATOMIC_RELAXED);
    __atomic_store_n(&std_dry_owner,u16(a,STATE)==16&&u16(a,ACTION)==21?sound_owner:0,__ATOMIC_RELAXED);
    unsigned rank=word(a,0x3330),area=byte(a,AREA),motion=u16(a,MOTION);
    if(rank>3)return;
    if(sv.actor!=a||sv.area!=area)
        sv=(__typeof__(sv)){.actor=a,.area=area,.tier=rank,.gauge=word(a,0x2780)};
    ls_action_start(a,area);
    float f=real(a,FRAME);
    int active=world_bound&&world.actor==(uptr)a&&world.epoch==area&&motion==0x500+world.slot;
    /* GU can debit on the action switch one update before the motion.
       Ignore gradual drain, unrelated gauge clears and the dry opener. */
    unsigned gauge=word(a,0x2780),act=u16(a,ACTION);
    unsigned spent=sv.gauge>=gauge+5;
    /* The field draw debits at entry. Action 20 spans both MOT301 and
       Spirit I, which can start at F43. Never carry this through a cancel. */
    if(active||act!=20||u16(a,STATE)!=16)sv.draw_credit=0;
    else if(spent&&f<10&&!sv.draw_credit){
        sv.draw_credit=1;
        rise_extra_play(a,RISE_SE_COUNTER_GLOW,1668345424u);
    }
    /* Let native Spirit I start on press. Hold only its debit cue until
       an overlapping X can no longer convert the opening into a thrust. */
    unsigned checking=act==16&&world.keys.opening&&
        ((world.keys.waiting&ML_R)||world.keys.ready==(ML_R|ML_X));
    if(sv.pre_spend&&!checking)sv.pre_spend--;
    if(spent&&!active&&act!=17){
        sv.pre_spend=3;sv.spend_action=act;
    }
    sv.gauge=gauge;
    /* A confirmed dividing link is itself a valid non-debiting branch:
       the counter can skip Spirit II and an uppercut replaces its motion.
       Carry only through this transition, never through neutral or a roll. */
    int divide=act==WORLD_DIVIDING_ACTION&&w_dividing_motion(motion);
    int link=act==254&&world_bound&&world.actor==(uptr)a&&world.epoch==area&&
        (world.source==W_DIVIDING_LINK_STILL||world.source==W_DIVIDING_LINK_STEP||
         world.source==W_SPIRIT_UPPER_DIVIDING||world.source==W_SPIRIT_UPPER_DIVIDING_STEP);
    if(u16(a,STATE)!=16)sv.divide_link=0;
    else if(sv.serial!=motion||f+.1f<sv.last_frame){
        int paid_prev=sv.paid&&(sv.serial==0x56a||sv.serial==0x582||sv.serial==0x583||
            (sv.serial>=0x560&&sv.serial<=0x562)||sv.serial==0x599||sv.serial==0x59b||sv.serial==0x59d);
        sv.divide_link=link||(divide&&(paid_prev||sv.divide_link));
    }else if(!link&&act!=WORLD_DIVIDING_ACTION&&act!=254)sv.divide_link=0;
    if(sv.binding!=bind_generation||sv.serial!=motion||f+.1f<sv.last_frame){
        sv.sound_mask=sv.paid=0;
        sv.binding=bind_generation;sv.serial=motion;sv.tier=rank;
        sv.heading=u16(a,HEADING);
    }
    if(sv.draw_credit==1&&motion==0x568){
        sv.draw_credit=2;sv.paid=1;sv.pre_spend=0;
        log_event("std_draw_paid",motion,act,sv.tier,gauge);
    }
    if(divide&&sv.divide_link&&!sv.paid){
        sv.paid=1;sv.divide_link=0;
        log_event("std_divide_paid",motion,act,sv.tier,gauge);
    }
    /* The native clip can start inside the swing: Spirit I after movement
       or evasion (F44/F48), Spirit II after Drawn Double Slash (F32).
       Require the same action's debit even on these late entries. */
    int late_spirit=u16(a,STATE)==16&&((act==16&&motion==0x568&&f<62)||
                                      (act==23&&motion==0x56a&&f<48));
    if(!active&&!checking&&sv.pre_spend&&act==sv.spend_action&&(f<=24||late_spirit)&&
       (motion==0x568||motion==0x56a||motion==0x56c||motion==0x582||motion==0x583||
        motion==0x57f||motion==0x529||motion==WORLD_RECKONING_MOTION||
        (act==WORLD_DIVIDING_ACTION&&w_dividing_motion(motion))||
        (motion>=0x560&&motion<=0x562)||motion==0x599||motion==0x59b||motion==0x59d||
        w_rise_air_landing(act,motion))){
        if(!sv.draw_credit)rise_extra_play(a,RISE_SE_COUNTER_GLOW,1668345424u);
        sv.paid=1;sv.pre_spend=0;
        log_event("std_spend",motion,act,sv.tier,gauge);
    }
    if(!active)std_paid_sound(a,motion,act,f);
    sv.last_frame=f;
    ls_moves(a,active,motion,act,f);
    ls_ring(a);
}
