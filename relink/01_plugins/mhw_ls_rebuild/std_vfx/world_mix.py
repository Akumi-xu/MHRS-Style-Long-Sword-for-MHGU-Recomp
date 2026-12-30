"""Release-only integration with the existing World clips and the Rise command table."""
import shutil


def apply(here,c,patch,replace,scene=False):
    def source(name):
        return (c/name).read_text(encoding='utf8')
    for name in ('mix_audio','mix_strokes','mix_input','mix_ground','rise_armor'):
        if not scene or name!='mix_strokes':shutil.copy2(here/(name+'.inc'),c)
    core = 'world_core.c'
    adapter = 'world_adapter.inc'
    driver = 'rise_ground_driver.inc'
    # W03_00 uses its authored heading every update. No MOT155 exit correction.
    replace(core,'#if ML_WORLD_STYLE_ENHANCED\nextern unsigned ml_iai_pose_heading','static WDecision enter(', '')
    replace(core,'#if ML_WORLD_STYLE_ENHANCED\n    /* MOT155 stores','    if(o->base.magnitude>=50&&move!=W_SMALL','')
    replace(core,'#if ML_WORLD_STYLE_ENHANCED\n    MLObservation aimed;','    WDecision d=w_leave(s);d.kind=W_ROLL;', '')
    replace(adapter,'#if ML_WORLD_STYLE_ENHANCED\nunsigned ml_iai_pose_heading','static void world_commit(', '')
    replace(adapter,'    /* MOT155 ends facing backwards.', '        world_iai_idle_heading=facing;', '''    if(d.kind==W_IDLE&&u16(a,STATE)==16&&
       u16(a,ACTION)==w_action(W_BIG)&&rise_iai_spirit_motion(from)){
        unsigned frame=(unsigned)real(a,FRAME);
        unsigned facing=u16(a,HEADING);
''')
    patch(core,[
        ('    if(move>=W_THRUST&&move<=W_LAND)return (WDecision){0};\n    const unsigned iai_sheathe=s->move==W_BIG && move==W_SHEATHE;\n',''),
        ('(move==W_BIG || move==W_SMALL)', 'move==W_SMALL'),
        ('    float frame=b->animation_frame;\n    if(s->move==W_SILK&&s->source==W_KICK_HELM_RISE)',
         '    if(s->move!=W_BIG&&(s->move<W_THRUST||s->move>W_LAND)){\n    float frame=b->animation_frame;\n    if(s->move==W_SILK&&s->source==W_KICK_HELM_RISE)'),
        ('    return 1;\n#else\n    float dt=b->simulation_delta/60.0f;', '    return 1;\n    }\n#endif\n    float dt=b->simulation_delta/60.0f;'),
        ('    return 1;\n#endif\n}\nWDecision w_leave','    return 1;\n}\nWDecision w_leave')])
    patch(adapter,[
        ('if(!ML_WORLD_STYLE_ENHANCED&&world.move==W_BIG&&world_bound','if(world.move==W_BIG&&world_bound'),
        ('if(world.move==W_BIG||world.move==W_SMALL||world.move==W_FORESIGHT)return 1.0f;',
         'if(world.move==W_SMALL||world.move==W_FORESIGHT)return 1.0f;'),
        ('int hit=frame>=18 && frame<34 ? (world.counter_success||world_counter_seen ? 87 : 86) : -1;',
         'int hit=e && e->hit>=0 ? (world.counter_success||world_counter_seen ? 87 : 86) : -1;'),
        ('    if(!world.move && (rise_step_kind(a)||rise_evade_step(a,0)) &&','''    if(!world.move&&attack&&(byte(a,DRAWN)&1)&&!(word(a,AIR)&0x400)&&
       (u16(a,STATE)==1||u16(a,STATE)==2)&&u16(a,ACTION)<=5&&world_ready(a)&&
       held==(ML_R|ML_X))return 1;
    if(!world.move && (rise_step_kind(a)||rise_evade_step(a,0)) &&''')])
    # The enhanced profile does not run the World control VM.
    patch('world_core.h',[('    float remaining[3];','    unsigned opening,gauge,debit;\n    float elapsed;')])
    patch('rise_spirit_hud.inc',[('    float current=real(hud,0xa4),maximum=real(hud,0xa8);',
        '''    /* GU debits Spirit I at entry. Keep that temporary debit off the
       HUD until the five-tick window closes or the thrust takes over. */
    if(world.keys.opening&&(world.keys.waiting&ML_R)&&u16(a,STATE)==16&&
       u16(a,ACTION)==16&&world.keys.gauge==gauge+15)gauge=world.keys.gauge;
    float current=real(hud,0xa4),maximum=real(hud,0xa8);''')])
    replace(core,'/* World11edc90: raw keys','float w_float(', '#include "mix_input.inc"\n\n')
    patch(core,[('        if(s->move==W_SILK)return combine(d,w_silk_step(s,o,new_sample,pressed));',
                 '''        if(s->move==W_SILK){
            if(o->grounded&&mix_rx(&s->keys,pressed&~s->consumed)&&
               (s->keys.ready|s->keys.waiting)==(ML_R|ML_X)&&
               (s->source==W_DRAWN_RUN_SPIRIT||s->source==W_EVADE_SPIRIT||
                s->source==W_DRAWN_RUN_ATTACK||s->source==W_EVADE_OVERHEAD))
                return combine(d,enter(s,o,W_THRUST,ML_R|ML_X));
            return combine(d,w_silk_step(s,o,new_sample,pressed));
        }''')])
    replace(driver,'    w_rise_chord_tick(s,b);\n    unsigned fresh=pressed&~s->consumed;',
            '        for(unsigned i=0;i<sizeof(rise_commands)/sizeof(*rise_commands);++i){\n            const RiseCommand *r=rise_commands+i;',
            '''    s->rise_chord_sample=b->sample_sequence;
    unsigned keys=mix_ground_keys(s,state,pressed);
    if(keys){
        const unsigned fade_action=w_rise_fade_action(b->heading,b->input_heading,b->magnitude);
''')
    patch('world_detector.inc',[
        # Iceborne MOT140: both contact and damage checks use [0,45).
        # Keep the Sunbreak gauge gate, cancel routes and success child.
        ('world.move==W_FORESIGHT&&world.foresight_gauge&&f<40',
         'world.move==W_FORESIGHT&&world.foresight_gauge&&f<45'),
        ('    world_counter_seen=1;', '''    world_counter_seen=1;
    if(world.move==W_SMALL||world.move==W_BIG){
        world.counter_success=1;
        mix_iai.accepted=mix_iai.seconds;
    }'''),
        ('if(world.move==W_BIG||world.move==W_FORESIGHT||world.move==W_SACRED)',
         'if(world.move==W_SMALL||world.move==W_BIG||world.move==W_FORESIGHT||world.move==W_SACRED)'),
        # Count simulation time, independently of accelerated animation,
        # contact slowdown, duplicate callbacks and the selected follow-up.
        ('static void world_detector_begin(void *a)', '''static struct {
    unsigned start;
    float seconds,window,accepted;
} mix_iai;
static void world_detector_begin(void *a)'''),
        ('    if(!ML_WORLD_STYLE_ENHANCED&&world.move==W_SMALL)world_detector_spawn(a,0,.12f);',
         '''    mix_iai=(__typeof__(mix_iai)){.start=sample_sequence,
        .window=world.move==W_SMALL?.12f:world.move==W_BIG?.25f:0.f};
    if(mix_iai.window>0.f)log_event("world_iai_start",world.source,(unsigned)(mix_iai.window*1000),sample_sequence,0);'''),
        ('    for(unsigned i=0;i<3;++i)world_detectors[i].remaining-=dt;',
         '''    if(mix_iai.start!=sample_sequence&&mix_iai.window>0.f&&world_bound){
        float before=mix_iai.seconds;
        mix_iai.seconds+=dt;
        /* Float accumulation can leave the exact end one update short. */
        if(before<mix_iai.window&&mix_iai.seconds+1e-6f>=mix_iai.window){
            if(mix_iai.seconds<mix_iai.window)mix_iai.seconds=mix_iai.window;
            log_event("world_iai_clock",world.source,(unsigned)(real(a,FRAME)*100),mix_iai.start,sample_sequence);
        }
    }'''),
        ('    return (world.move==W_BIG&&f<18)||', '''    return ((world.move==W_SMALL||world.move==W_BIG)&&mix_iai.seconds<mix_iai.window)||'''),
        ('    unsigned cursor=(parry||redirect||sacred)?byte(a,0x31e8):0;',
         '''    unsigned iai=parry&&(world.move==W_SMALL||world.move==W_BIG)&&!byte(a,0x31e0);
    unsigned cursor=(parry||redirect||sacred)?byte(a,0x31e8):0;'''),
        ('    if(parry&&cursor!=byte(a,0x31e8))world_counter_accept(a,byte(attack,0x3a));',
         '''    if(parry&&cursor!=byte(a,0x31e8)){
        world_counter_accept(a,byte(attack,0x3a));
        /* The same packet can reach damage processing just after the cutoff.
         * Only consume a new, eligible hit from this accepted query. */
        if(iai&&byte(a,0x31e0)&&(int16_t)u16(a,0x321c)>=0&&
           byte(a,0x3216)==byte(attack,0x3a))*(unsigned char *)((uptr)a+0x31e0)=0;
    }'''),
        ('if(!ML_WORLD_STYLE_ENHANCED && (world.move==W_BIG || (world.move==W_FORESIGHT && world.foresight_gauge)))',
         'if(world.move==W_BIG || (world.move==W_FORESIGHT && world.foresight_gauge))')])
    patch(adapter,[('Use the same Sunbreak window for body contacts and damage packets.',
                    'Use the same window for body contacts and damage packets.')])
    # Reuse each native branch's accepted/cancel window. The World thrust
    # itself has no scroll or wire cost and can miss or hit with no colour.
    rows = []
    for line in source('rise_ground_commands.inc').splitlines():
        if ',ML_R|ML_B,RISE_SHEATHE,' in line and not line.strip().startswith('{155,'):
            rows.append(line.replace(',ML_R|ML_B,RISE_SHEATHE,',',ML_R|ML_X,MIX_THRUST,'))
        for entry in ('RISE_EVADE_SPIRIT','RISE_DRAWN_RUN_SPIRIT'):
            if f',ML_R,{entry},' in line:
                rows.append(line.replace(f',ML_R,{entry},',',ML_R|ML_X,MIX_THRUST,'))
    rows += ['#define MIX_LEDGE(kind,open,pre) {RISE_LEDGE_NODE_FIRST+kind-1,ML_R|ML_X,MIX_THRUST,open,pre,0,0,0},',
             ' RISE_LEDGE_WINDOWS(MIX_LEDGE)',
             '#undef MIX_LEDGE',
             ' {RISE_DRAWN_STOP_NODE,ML_R|ML_X,MIX_THRUST,0,0,0,0,0},',
             ' {154,ML_R|ML_X,MIX_THRUST,52,5,0,0,0},',
             ' {155,ML_R|ML_X,MIX_THRUST,70,30,0,0,0},',
             ' {MIX_STAB,ML_R|ML_B,RISE_SHEATHE,38,19,0,0,0},',
             ' {MIX_STAB,ML_B,RISE_ROLL,140,10,0,0,0},',
             ' {MIX_LAND,ML_R|ML_B,RISE_SHEATHE,15,10,0,0,0},',
             ' {MIX_LAND,ML_R|ML_A,RISE_FORESIGHT,15,15,0,0,0},',
             ' {MIX_LAND,ML_B,RISE_ROLL,91,11,0,0,0},']
    patch(driver,[
        ('static const RiseCommand rise_commands[]={','''enum { MIX_STAB=RISE_DRAWN_STOP_NODE+1, MIX_LAND, MIX_THRUST };
static const RiseCommand rise_commands[]={'''),
        ('#include "rise_ground_commands.inc"','#include "rise_ground_commands.inc"\n'+'\n'.join(rows)),
        ('    case RISE_FORESIGHT:case RISE_SHEATHE:{','''    case MIX_THRUST:return enter(s,o,W_THRUST,r->keys);
    case RISE_FORESIGHT:case RISE_SHEATHE:{'''),
        ('static WDecision rise_ground_step(WState *s,','#include "mix_ground.inc"\nstatic WDecision rise_ground_step(WState *s,'),
        ('    if(s->rise_chord_time<=0)s->rise_chord_first=0;\n',''),
        ('b->gauge>=r->gauge && r->keys!=s->rise_chord_first','b->gauge>=r->gauge'),
        ('    (void)source;(void)event;', '''    const float frame=b->animation_frame;
    unsigned fresh=pressed&~s->consumed;
    if(s->move==W_THRUST&&s->hit_success&&o->rank)return enter(s,o,W_RISE,0);
    if(s->move==W_RISE){
        if(b->motion_finished||frame>=w_clip(source)->length-2)return enter(s,o,W_AIR,0);
        return (WDecision){0};
    }
    if(s->move==W_AIR||s->move==W_DOWN){
        if(o->grounded&&frame>0)return enter(s,o,W_LAND,0);
        if(s->move==W_AIR){
            unsigned stage=input_stage(event,WI_A);
            if(stage&&(fresh&(ML_X|ML_A|ML_R)))s->queued=W_DOWN;
            if(stage==3&&s->queued==W_DOWN)return enter(s,o,W_DOWN,ML_R|ML_X|ML_A);
            if(frame>=60||b->motion_finished)return enter(s,o,W_DOWN,0);
        }
        return (WDecision){0};
    }
    if(!s->move&&o->grounded&&!o->drawn_step&&!o->drawn_ledge_land&&mix_rx(&s->keys,fresh)){
        if((o->state==1||o->state==2)&&b->native_action<=5)
            return enter(s,o,W_THRUST,ML_R|ML_X);
        /* GU's stationary Spirit I starts at F8. Payment belongs to the
         * actual starter only. No credit on a dry or cost-free opener. */
        if(o->state==16&&s->keys.opening&&(s->keys.ready|s->keys.waiting)==(ML_R|ML_X)&&frame<18&&
           ((b->native_action==0&&b->motion==0x565)||
            ((b->native_action==16||b->native_action==17)&&b->motion==0x568))){
            WDecision d=enter(s,o,W_THRUST,ML_R|ML_X);
            if(b->native_action==16)d.gauge_delta=s->keys.debit;
            return d;
        }
    }'''),
        ('        case W_DRAW_DOUBLE:state=125;break;', '''        case W_THRUST:state=MIX_STAB;break;
        case W_LAND:state=MIX_LAND;break;
        case W_DRAW_DOUBLE:state=125;break;''')])
    damage_and_camera(c,patch,replace)
    playback(c,patch,replace,scene)

def damage_and_camera(c,patch,replace):
    follow = 'world_follow.inc'
    adapter = 'world_adapter.inc'
    # Recover the raw MV from GU's second field before multiplying in float.
    # Only the owned toe / thrust gets an entry rate. Delayed hits carry their
    # own pre-spend tier and can still be active during another attack.
    patch(adapter,[
        ('static float rise_helm_physical_rate(void *collider);','''static float rise_helm_physical_rate(void *collider);
static unsigned world_owns_weapon_hit(void *attack);
enum { MIX_THRUST_COL=65 };
static const float mix_sunbreak_colour[]={1.f,1.04f,1.08f,1.12f};
static const float mix_iceborne_colour[]={1.f,1.05f,1.10f,1.20f};
static float mix_helm_entry_rate;'''),
        ('static void world_close_hit(void *a)', '''/* The contact latch belongs to the open attack ID. A native interrupt
 * can close it before the next poll, so settle a confirmed hit in dispatch. */
static void mix_thrust_gain(void *a)
{
    if(world_contact_seen||world.move!=W_THRUST||world_hit!=MIX_THRUST_COL||
       !a||(uptr)a!=world.actor||byte(a,AREA)!=world.epoch||(short)u16(a,HP)<=0)return;
    world_contact_seen=1;
    unsigned before=word(a,0x2780);
    if(before<100)world_original_gauge_gain(a,10,~0u,0);
    log_event("mix_thrust_gain",world_attack_id,before,word(a,0x2780),world.rank);
}
static void world_close_hit(void *a)'''),
        ('    if(o.contact&&!world_contact_seen){world_contact_seen=1;', '''    if(o.contact&&!world_contact_seen){
        if(world_hit==MIX_THRUST_COL&&o.alive){
            mix_thrust_gain(a);
            o.base.gauge=word(a,0x2780);
        }
        world_contact_seen=1;'''),
        ('static enum RiseResistance rise_resistance(', '#include "rise_armor.inc"\nstatic enum RiseResistance rise_resistance('),
        ('    case W_SHEATHE: case W_SMALL: case W_BIG:', '''    case W_SILK:
        return rise_silk_resistance(source,frame,success);
    case W_SCROLL_SWAP:
        return source>=W_SWAP_DRAWN && source<=W_SWAP_SPIRIT_START ? RISE_LIGHT : RISE_NORMAL;
    case W_DRAW_DOUBLE: /* MOT125 retains light resistance after its F0..19 timer. */
    case W_SHEATHE: case W_SMALL: case W_BIG:'''),
        ('        case W_SACRED_CLOSE: case W_SACRED_CHARGE: case W_SACRED_CHARGE_LOOP:', '''        case W_SACRED_UPPER_FROM_RELEASE: case W_SACRED_THRUST_FROM_MANUAL:
        case W_SACRED_UPPER_FROM_AUTO: case W_SACRED_SPIRIT_TWO_FROM_AUTO:
        case W_SACRED_DIVIDING_LINK:
        case W_SACRED_CLOSE: case W_SACRED_CHARGE: case W_SACRED_CHARGE_LOOP:'''),
        ('    world_counter_seen=0;world_detector_clear();',
         '    __atomic_store_n(&std_foresight_owner,0,__ATOMIC_RELAXED);\n    world_counter_seen=0;world_detector_clear();'),
        ('static unsigned world_super_depth;', 'static unsigned world_super_depth,world_armor_expired;'),
        ('    return world_original_flinch_resist(a);','''    /* GU's own attack timer can outlive the Rise child (e.g. MOT105).
     * Mask only this timer during the local light-reaction query, never
     * at idle, on untracked actions or while checking another hunter. */
    if(world_armor_expired && a==(void *)(uptr)world.actor && real(a,0x2830)>0){
        unsigned saved=word(a,0x2830);
        put(a,0x2830,0);
        u32 result=world_original_flinch_resist(a);
        put(a,0x2830,saved);
        return result;
    }
    return world_original_flinch_resist(a);'''),
        ('    if(eligible&&world_helm_airborne(a)){', '''    enum RiseNativeArmor native_armor=ARMOR_UNMAPPED;
    if(eligible&&!world.move&&u16(a,STATE)==16){
        native_armor=rise_native_armor(a);
        super=native_armor==ARMOR_ACTIVE;
    }
    if(eligible&&world_helm_airborne(a)){'''),
        ('    u32 result=world_original_damage(a);','''    unsigned previous_expired=world_armor_expired;
    world_armor_expired=native_armor==ARMOR_EXPIRED;
    u32 result=world_original_damage(a);
    world_armor_expired=previous_expired;'''),
        ('    float helm_rate=rise_helm_physical_rate(collider);','''    if(mix_helm_entry_rate && world_owns_weapon_hit(collider)){
        scale*=mix_helm_entry_rate;
        log_event("helm_entry",world_hit,u16(collider,0x38),word(&mix_helm_entry_rate,0),word(&scale,0));
        return scale;
    }
    float helm_rate=rise_helm_physical_rate(collider);'''),
        ('    world_attack_owned=0;world_hit=-1;world_contact_seen=0;',
         '    world_attack_owned=0;world_hit=-1;world_contact_seen=0;mix_helm_entry_rate=0;'),
        ('    put(a,0x30a8,hit->shape);','''    put(a,0x30a8,hit->shape);
    /* Sunbreak RCOL 36 and Iceborne COL 65, before either route spends colour. */
    if(e->hit==W_KICK_TOE || e->hit==MIX_THRUST_COL){
        unsigned rank=word(a,0x3330);
        if(rank>3)rank=0;
        mix_helm_entry_rate=e->hit==W_KICK_TOE?mix_sunbreak_colour[rank]:mix_iceborne_colour[rank];
        *(uint16_t *)((uptr)a+0x3058)=u16(a,0x30bc);
    }''')])
    replace('world_silk_follow.inc','            /* Snapshot the pre-spend colour','            for(unsigned i=0;i<count;++i)delay[i]=40', '''            /* LongSwordShell000/kabutowari_move, distinct from the player table. */
            static const float helm_power[]={1.f,1.5f,2.5f,4.f};
            rate=helm_power[rank]*mix_sunbreak_colour[rank];
''')
    replace(follow,'    if(job->kind==W_KICK_HELM_SHELL){\n        /* World finish_delay_hit','    if(job->kind==RISE_IAI_SHELL){','''    if(job->kind==1||job->kind==W_KICK_HELM_SHELL){
        /* Thrust follow-ups only. Keep the pre-spend Iceborne colour rate. */
        static const uint16_t power[]={0,11,18,28};
        uint16_t mv=job->kind==1?power[job->tier]:7;
        *(uint16_t *)((uptr)collider+0x38)=mv;
        *(uint16_t *)((uptr)collider+0x9c)=mv;
        log_event("helm_physical",job->tier,job->emitted,mv,word(&job->rate,0));
    }
''')
    patch(follow,[
        # Match the active blade contact even across the thrust-to-rise transition.
        # The existing HP-only queue leaves stagger, break and mount meters alone.
        ('if(world.move==W_THRUST&&world_owns_weapon_hit(attack)){',
         'if(world_hit==MIX_THRUST_COL && world_owns_weapon_hit(attack)){'),
        ('world_queue_thrust_hp(target,work,damage);','''world_queue_thrust_hp(target,work,damage);
                if(damage>0&&world_attack_id==id&&world_owns_weapon_hit(attack)&&byte(target,AREA)==world.epoch)
                    mix_thrust_gain((void *)(uptr)world_attack_actor);'''),
        ('world_follow[j].remaining=.05f;\n                }','''world_follow[j].remaining=.05f;
                }
                /* Slots 0..6 are reserved for Helm Breaker. Start newly
                 * filled slots on the next tick and still process Iai at 7. */
                i=6;'''),
        ('if(p->kind==W_KICK_HELM_SHELL && p->shell','if((p->kind==1||p->kind==W_KICK_HELM_SHELL) && p->shell'),
        ('    if(job->kind==W_KICK_HELM_SHELL)\n        log_event("helm_physical",job->tier,job->emitted,u16(collider,0x38),word(&job->rate,0));\n',''),
        ('int bone;float point[3],remaining,age,rate;', 'int bone;unsigned local,work,pose,mapping;float point[3],remaining,age,rate;'),
        ('void *data=(void *)(uptr)word(target,0x1428);unsigned uid=byte(data,0x1b5);',
         '''void *data=(void *)(uptr)word(target,0x1428);
    if(!data||!std_pose_ready(target))return;
    unsigned uid=byte(data,0x1b5);'''),
        ('world_bone(target,bone),*m2=world_bone(target,other)', 'std_target_bone(target,bone),*m2=std_target_bone(target,other)'),
        ('void *target=world_monster(job->uid);', 'void *target=std_follow_target(job);'),
        ('if(job->area!=byte(a,AREA)||(u32)(uptr)target!=job->target||\n           byte(target,AREA)!=job->area||',
         'if(!target||job->area!=byte(a,AREA)||'),
        ('world_bone(target,job->bone)', 'std_target_bone(target,job->bone)'),
        ('unsigned rotate=job->kind==1||job->kind==RISE_IAI_SHELL;', 'unsigned rotate=job->local;'),
        ('static void rise_iai_camera_contact(void *a,const float *point);','static void mix_iai_contact(void *,const float *);'),
        ('rise_iai_camera_contact((void *)(uptr)world_attack_actor,(const float *)point);',
         'mix_iai_contact((void *)(uptr)world_attack_actor,(const float *)point);'),
        ('            if(kind)rise_contact_audio(hunter,point,kind,u16(attack,0x34));','''            if(kind>=4)rise_contact_audio(hunter,point,kind,u16(attack,0x34));
            if(kind==1&&point)mix_helm_contact(hunter,point,tier_fx,index_fx);''')])
    patch('world_silk_follow.inc',[
        ('unsigned uid=byte(data,0x1b5);','if(!data||!std_pose_ready(target))return;\n    unsigned uid=byte(data,0x1b5);'),
        ('.age=world_elapsed,.rate=rate};','.age=world_elapsed,.rate=rate};\n        std_bind_target(job,target);')])
    # One live target anchor, independent of the choice of damage rules.
    # World uses the nearest posed bone and a translation-only offset. Rise
    # uses the local point of the hurt volume for all three rotating hits.
    text=(c/follow).read_text(encoding='utf8')
    begin=text.index('        unsigned id=u16(a,0x3054), entry=10;')
    end=text.index('            int hurt=std_hurt;',begin)
    reserve=text[begin:end]
    start=text.index('    int std_hurt=bone;')
    stop=text.index('    if(helm){\n        #if ML_WORLD_PRESENTATION',start)
    patch(follow,[(text[start:stop],'''    const float *hit=(const float *)((uptr)a+0x3040);
    WFollow record={.live=1,.target=(uptr)target,.uid=uid,.area=world.epoch,.tier=tier,
                    .age=world_elapsed,.bone=bone};
    std_bind_target(&record,target);
    if(!helm&&world.world_iai){
        int nearest=world_nearest_bone(target,a);
        const float *raw=nearest<0?0:world_raw_bone(target,(unsigned)nearest);
        if(raw){
            record.bone=nearest;
            record.kind=world.counter_success||world_counter_seen?3:2;
            for(unsigned k=0;k<3;++k)record.point[k]=hit[k]-raw[12+k];
        }
    }
    if(!record.kind){
        const float *m=std_target_bone(target,bone);
        if(!m||!world_inverse(m,hit,record.point)){HELM_CAPTURE_REJECT(5,(u32)bone);return;}
        record.kind=helm?1:RISE_IAI_SHELL;
        record.local=1;
    }
    if(!helm){
        if(!std_iai_anchor.live||world.world_iai)std_iai_anchor=record;
        if(world.world_iai){
            if(!tier)return;
            record.kind=world.counter_success||world_counter_seen?3:2;
            record.remaining=.5f;
            world_follow[7]=record;
            log_event("world_follow_capture",(uptr)a,record.kind,tier,uid);
            return;
        }
        if(!world.counter_success&&!world_counter_seen)return;
'''+reserve+'''            unsigned segment=0;
            for(unsigned i=8;i<WORLD_FOLLOW_CAPACITY&&segment<3;++i){
                if(world_follow[i].live)continue;
                record.emitted=segment;
                record.remaining=(70+4*segment)/60.f;
                record.rate=1.f;
                world_follow[i]=record;
                ++segment;
            }
            log_event("rise_iai_mark",id,uid,segment,(u32)real(a,FRAME));
        }
        return;
    }
    WFollow *job=world_follow+world_helm_count;
    if(job->remaining>0){HELM_CAPTURE_REJECT(6,world_helm_count);return;}
    record.rate=mix_iceborne_colour[tier];
    record.emitted=world_helm_count;
    record.remaining=world_helm_count?world_follow[world_helm_count-1].remaining+.05f:.4f;
    *job=record;
''')])
    replace(follow,'#if ML_WORLD_STYLE_ENHANCED\n            if(!world.world_iai && (job->kind==2','            if(job->tier){','')
    replace(follow,'        #if ML_WORLD_PRESENTATION\n        if(!world_helm_count){','        ++world_helm_count;', '')
    patch(follow,[
        ('static float world_helm_landed,world_helm_sound_point[3];\n',''),
        ('            if(job->tier){','''            /* Sunbreak IaiSuccess uses the same RCOL 3 at every colour,
             * including an uncoloured start. World still requires a level. */
            if(job->tier || job->kind==RISE_IAI_SHELL){''')])
    patch(adapter,[('if(!ML_WORLD_STYLE_ENHANCED)world_camera_begin(a);','world_camera_begin(a);')])
    # The old Rise orbit and the World camera must never write yaw together.
    replace('world_camera.inc','#if ML_WORLD_STYLE_ENHANCED\n/* MOT155 training','static void world_camera_begin(', '')
    replace('world_camera.inc','    WFollow *job=world_follow+7;', '    unsigned direction=world_direction', '''    float p[3];
    if(!mix_follow_point(a,&std_iai_anchor,p))return 0;
    float v[3],distance=0;
    for(unsigned k=0;k<3;++k){v[k]=p[k]-real(a,0x40+4*k);distance+=v[k]*v[k];}
    if(!(distance>2500)||!(v[0]*v[0]+v[2]*v[2]>.000001f))return 0;
''')
    patch('world_camera.inc',[
        ('static void world_camera_begin(void *a)', '''static unsigned mix_view_yaw;
static void world_camera_begin(void *a)'''),
        ('    if(!valid)world_camera_active=0;', '''    if(valid)mix_view_yaw=u16(camera,0x9e4);
    if(!valid)world_camera_active=0;'''),
        ('#if ML_WORLD_STYLE_ENHANCED\n    rise_iai_camera_turn(camera);\n#endif\n',''),
        ('    unsigned valid=local_guild(a)&&world_camera_actor==(u32)(uptr)a&&',
         '    unsigned valid=a&&world_camera_actor==(uptr)a&&world.move==W_BIG&&world_bound&&local_guild(a)&&')])

def playback(c,patch,replace,scene=False):
    # Keep the Rise mixer, with one additional SRQR in the same core archive.
    adapter = 'world_adapter.inc'
    audio = 'world_audio.inc'
    replace(audio,'#include "world_audio_events.h"','#if ML_WORLD_PRESENTATION && ML_WORLD_STYLE_ENHANCED','')
    # Keep the three Rise arc cues on the original bind-scoped cursor.
    # Both modes already confirm once at contact through Iceborne EPV 25510.
    patch(audio,[
        ('if(world.move==W_BIG && accepted){','if(world.move==W_BIG && !world.world_iai && accepted){'),
        ('            {18,RISE_SE_PARRY_CONFIRM,443736745u},\n','')])
    replace(audio,'    if(accepted&&((world.move==W_FORESIGHT','if(world.move==W_SACRED&&world.source==W_SACRED_FINAL','    ')
    patch(audio,[('    rise_weapon_branch_audio(a);','''    rise_weapon_branch_audio(a);
    if(world.actor==(uptr)a&&world_bound&&u16(a,MOTION)==0x500+world.slot&&
       (world.move==W_BIG||(world.move>=W_THRUST&&world.move<=W_LAND)))return;''')])
    text=(c/audio).read_text(encoding='utf8')
    patch(audio,[(text[text.index('#if ML_WORLD_AUDIO_PROBE\nstatic volatile unsigned world_audio_probe_command;'):],
                  '#include "mix_audio.inc"\n#endif\n')])
    replace(adapter,'static void world_audio_epv(', '#if ML_WORLD_STYLE_ENHANCED','''static void mix_sound(void *,unsigned,const float *);
static void mix_helm_contact(void *,const float *,unsigned,unsigned);
''')
    replace(adapter,'#if ML_WORLD_PRESENTATION && WORLD_AUDIO_GROUND\n', '        if(d.move==W_RISE){','')
    replace(adapter,'#if ML_WORLD_PRESENTATION && WORLD_AUDIO_GROUND && ML_WORLD_STYLE_ENHANCED','#if ML_WORLD_STYLE_ENHANCED\n    rise_sacred_dust_emitted=0;','')
    patch('world_detector.inc',[('        world_audio_epv(a,25510,(const float *)((uptr)a+0x40));','''    {
        if(world.move==W_FORESIGHT)
            __atomic_store_n(&std_foresight_owner,(u32)(uptr)a,__ATOMIC_RELAXED);
        mix_sound(a,25510,(const float *)((uptr)a+0x40));
    }
    else if(world.move==W_SMALL)
        rise_extra_play(a,RISE_SE_PARRY_CONFIRM,443736745u);''')])
    replace('world_follow.inc','#if ML_WORLD_PRESENTATION && !ML_WORLD_STYLE_ENHANCED\n    if(!own && byte(attack,0xb4)', '    /* Query returns once per actual target', '')
    patch('world_follow.inc',[('#if ML_WORLD_PRESENTATION\nstatic unsigned world_iai_contact;\n#endif\n','')])
    if not scene:
        fx=(c/'world_simple_fx.inc').read_text(encoding='utf8')
        patch('world_simple_fx.inc',[
            ('#include "world_helm_iai_fx.inc"\n',''),
            (fx[fx.index('    world_helm_stroke_tick(a);'):],'}\n')])
    patch(adapter,[('static void world_helm_impact(void *,const float *);\n','')])
    if scene:return
    # World style uses straight trails and the existing two-layer native ribbon.
    patch('std_effects.inc',[
        ('        samples=sv.round.line[id!=STD_ICE_CORE];',
         '''        if(mix_iai_strip(id,particle,path))samples=path;
        else samples=sv.round.line[id!=STD_ICE_CORE];'''),
        ('static void std_tick(void *a){','#include "mix_strokes.inc"\nstatic void std_tick(void *a){'),
        ('    if(sv.pre_spend)sv.pre_spend--;','''    /* Let native Spirit I start on press. Hold only its debit cue until
       an overlapping X can no longer convert the opening into a thrust. */
    unsigned checking=act==16&&world.keys.opening&&
        ((world.keys.waiting&ML_R)||world.keys.ready==(ML_R|ML_X));
    if(sv.pre_spend&&!checking)sv.pre_spend--;'''),
        ('    if(!active&&sv.pre_spend&&act==sv.spend_action','    if(!active&&!checking&&sv.pre_spend&&act==sv.spend_action'),
        ('    if(active)std_special(a,b,cog,f,tier,yaw);','''    if(active){
        std_special(a,b,cog,f,tier,yaw);
        if((world.move==W_BIG&&world.world_iai)||(world.move>=W_THRUST&&world.move<=W_LAND))
            mix_strokes(a,b,cog,f);
    }''')])
    patch('std_effects.inc',[
        ('    }else if(world.move==W_BIG){','    }else if(world.move==W_BIG&&!world.world_iai){')])
