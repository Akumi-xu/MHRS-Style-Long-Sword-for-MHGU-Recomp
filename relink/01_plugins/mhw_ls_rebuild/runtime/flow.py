"""Integrate only in the staged Runtime tree, after std_vfx and mixed guards."""
from pathlib import Path
import shutil
here=Path(__file__).resolve().parent
def project_windows(c):
    """Bind Switch timing to existing, validated GU commands in the staging tree.

    Do not invent a destination for an unknown edge. Preserve the GU carrier,
    gauge, success, and area-specific guards. Distinct X windows on the two
    bridges, the two A choices on back roll, and the two Foresight cancels
    share their button masks, so check all copies before replacing anything.
    """
    import csv
    f=c/'rise_ground_commands.inc'
    lines=f.read_text(encoding='utf8').splitlines()
    candidates={}
    for i,line in enumerate(lines):
        row=line.strip()
        if not row.startswith('{') or not row.endswith('},') or 'LEDGE' in row:continue
        fields=row[1:-2].split(',')
        button=''.join(sorted(word[-1] for word in fields[1].split('|')))
        candidates.setdefault((fields[0],button),[]).append((i,fields))
    windows={}
    with (here/'flow_windows.csv').open(encoding='utf8',newline='') as stream:
        for r in csv.DictReader(stream):
            key=r['carrier'],r['buttons']
            windows.setdefault(key,[]).append(r)
    count=0
    for key,edges in windows.items():
        targets=candidates.get(key,[])
        if len(targets)!=len(edges):raise ValueError(('LS window count',key,edges,targets))
        for (idx,fields),r in zip(sorted(targets,key=lambda x:int(x[1][3])),
                                  sorted(edges,key=lambda x:int(x['open']))):
            if len(edges)>1 and int(fields[3])!=int(r['open']):
                raise ValueError(('ambiguous LS route',key,fields,r))
            fields[3:6]=[r[part] for part in ('open','pre','end')]
            if not all(0<=int(v)<256 for v in fields[3:6]):raise ValueError(fields)
            lines[idx]=' {'+','.join(fields)+'},'
            count+=1
    if count!=203:raise ValueError(('LS graph changed',count))
    f.write_text('\n'.join(lines)+'\n',encoding='utf8')
    print('Long Sword graph:',count,'projected windows')

def rise_iai(transform):
    """Remove the alternate Iai payload from the private Runtime build.

    The donor templates are also used outside this build. Keep the shared
    Helm Breaker, Sakura and Harvest Moon slots and their numbering intact.
    """
    transform('world_settings.h',[
        ('WORLD_IAI_MODE, WORLD_SPLIT_DASH_WEAPON, WORLD_SETTING_COUNT,',
         'WORLD_SPLIT_DASH_WEAPON, WORLD_SETTING_COUNT,'),
        ('enum { WORLD_SETTINGS_COUNT=0,',
         '_Static_assert(WORLD_SETTING_COUNT==17 && WORLD_SPLIT_DASH_WEAPON==16,"LS settings layout");\n'
         'enum { WORLD_SETTINGS_COUNT=0,')])
    transform('rise_ground_hits.inc',[
        (('    if(world.move==W_BIG && world.world_iai && world.rank<=3){',
          'if(rank>=1 && rank<=3)scaled='),'    ')])
    transform('world_silk_follow.inc',[
        ('type==HARVEST_IAI&&!world.world_iai&&!world.rank_paid','type==HARVEST_IAI&&!world.rank_paid')])
    transform('world_follow.inc',[
        ('typedef struct {unsigned shell,request,kind,helm_impact,fx_rank,fx_index;',
         'typedef struct {unsigned shell,request,kind,helm_impact,fx_rank,fx_index,owner,area,attack_id;'),
        ('            return p->helm_rate;', '''        {
            void *owner=(void *)(uptr)p->owner;
            if(owner && p->owner==world.actor && p->area==world.epoch &&
               p->attack_id==u16(collider,0x34))
                return p->helm_rate*ls_gu_air_rate(owner,collider);
            return p->helm_rate;
        }'''),
        ('    for(unsigned i=0;i<32;++i)if(!world_shell_positions[i].shell||world_shell_positions[i].until<world_elapsed){',
         '''    WShellPosition *lease=0;
    for(unsigned i=0;i<32;++i)if(!world_shell_positions[i].shell||world_shell_positions[i].until<world_elapsed){
        lease=world_shell_positions+i;'''),
        ('    put(collider,0x88,shape);','''    if(lease){
        lease->owner=(u32)(uptr)a;
        lease->area=byte(a,AREA);
        lease->attack_id=u16(collider,0x34);
    }
    put(collider,0x88,shape);'''),
        (' * World source timing: first helm0.4s, interval0.05s, seven; big Iai0.5s.',
         ' * Thrust finisher: seven hits. Iai counter: three target-local contacts.'),
        ('static void mix_iai_contact(void *,const float *);\n',''),
        (('#if ML_WORLD_STYLE_ENHANCED\n    if(world.move==W_BIG && point && world_owns_weapon_hit(attack))',
          '    unsigned contact_only='),''),
        (('    if(!helm&&world.world_iai){','        if(!world.counter_success&&!world_counter_seen)return;'),
         '''    const float *m=std_target_bone(target,bone);
    if(!m||!world_inverse(m,hit,record.point)){HELM_CAPTURE_REJECT(5,(u32)bone);return;}
    record.kind=helm?1:RISE_IAI_SHELL;
    record.local=1;
    if(!helm){
        if(!std_iai_anchor.live)std_iai_anchor=record;
'''),
        (('    unsigned source=(job->kind==1?', '    for(unsigned i=0;i<sizeof(world_hits)'),
         '    unsigned source=job->kind==1?(job->emitted==6?1020:1000)+job->tier:job->kind,hit=0,shape=0;\n'),
        (('    /* Row 110 is repurposed','    if(job->kind==RISE_IAI_SHELL)shape='),''),
        ('.helm_impact=job->kind==1?1:(job->kind==2||job->kind==3)?2:0,','.helm_impact=job->kind==1,'),
        (('    /* The unused World Iai shells', '    /* Both source delayed shell SHLPs'),''),
        (('    if(job->kind==2||job->kind==3){\n        static const uint16_t normal',
          '#if ML_WORLD_STYLE_ENHANCED\n    if(job->kind==1||job->kind==W_KICK_HELM_SHELL)'),''),
        ('    if(job->kind==3)set_real(collider,0x98,real(collider,0x98)*1.3f);\n',''),
        (('        /* Source2125860 retains a pending Iai shell','        void *target=std_follow_target(job);'),''),
        ('and still process Iai at 7.', 'and process the other slots.'),
        ('World still requires a level.', 'Thrust still requires a level.')])
    transform('world_audio.inc',[
        ('if(world.move==W_BIG && !world.world_iai && accepted)', 'if(world.move==W_BIG && accepted)')])
    transform('mix_audio.inc',[
        (('enum { MIX_IAI_LONG=', 'static void mix_sound('),
         '''enum { MIX_IAI_LONG=8 };
static struct {
    void *owner;
    unsigned area,played,helm_ring,helm_impact;
} mix_se;
'''),
        ('mix_se.played=mix_se.hit_mask=0;', 'mix_se.played=0;'),
        (('            if(world.world_iai){', 'if(std_iai_anchor.live&&!tracked)return;'),'            '),
        ('"world_mix_line",world.rank,world.world_iai,tracked','"world_mix_line",world.rank,0,tracked'),
        (('/* The native damage callback routes only the hunter', 'static void mix_helm_contact('),'')])

def install(c):
    project_windows(c)
    shutil.copyfile(here/'flow_skills.inc',c/'flow_skills.inc')
    for name in ['flow_skeleton.inc','flow_hit.h','flow_pose.inc','flow_graph.h','flow_ground.inc','flow_keys.inc','flow_recovery.h','flow_adapter.inc','flow_cleanse.inc','flow_motion.h','flow_dash.h','flow_dash.inc','flow_stride.inc','flow_follow.inc']:
        shutil.copyfile(here/name,c/name)
    shutil.copyfile(here.parents[1]/'base_movement/terrain.inc',c/'ls_terrain.inc')
    def transform(file,edits):
        f=c/file
        src=f.read_text(encoding='utf8')
        marker='/* ls-flow-v2 */'
        if src.startswith(marker):
            if f.stat().st_mtime_ns < Path(__file__).stat().st_mtime_ns:
                raise ValueError('flow.py changed. Regenerate a clean --stage tree before building.')
            return
        for old,new in edits:
            if isinstance(old,tuple):
                first,end=old
                begin=src.index(first)
                old=src[begin:src.index(end,begin+len(first))]
            if src.count(old)!=1:raise ValueError((file,old[:75],src.count(old)))
            src=src.replace(old,new)
        f.write_text(marker+'\n'+src,encoding='utf8')
    transform('world_core.h',[
        ('unsigned world_iai,iai_counter_hit,', 'unsigned iai_counter_hit,'),
        ('    float sacred_follow_ready;',''),
        ('unsigned opening,gauge,debit;', 'unsigned opening,gauge,debit,bind,motion,heading,magnitude,press_sample,spirit_pair,recovery_spent,recovery_sample; float origin;'),
        ('unsigned rise_window_bind,','unsigned flow_state,iai_sample,iai_bind; float iai_age; unsigned rise_window_bind,'),
        ('unsigned native_state,turn_heading,','unsigned flow_steer, native_state,turn_heading,'),
        ('unsigned air_spirit_landing;', 'unsigned flow_idle,flow_blocked; unsigned air_spirit_landing;')])
    transform('world_core.c',[
        ('#include "world_core.h"', '#include "world_core.h"\n#include "flow_motion.h"'),
        ('#include "world_sacred.inc"', '#include "flow_follow.inc"\n#include "world_sacred.inc"'),
        ('#include "mix_input.inc"','#include "flow_keys.inc"'),
        ('if(!s->move){s->controls=(WControls){0};return d;}', 'flow_forget(s,b);if(!s->move){s->controls=(WControls){0};return d;}'),
        ('w_keys_tick(&s->keys,b);\n    if(s->move&&!w_private', '''if(o->flow_blocked)flow_forget(s,b);
    else w_keys_tick(&s->keys,b);
    if(s->move&&!w_private'''),
        # The Rise entry already applies the Iai aim. Do not steer a second time.
        ('    if(s->move!=W_BIG&&(s->move<W_THRUST||s->move>W_LAND)){',
         '    if(s->move==W_BIG)return 0;\n    if(s->move<W_THRUST||s->move>W_LAND){'),
        ('else if(s->move==W_SMALL||s->move==W_BIG){minimum=', 'else if(s->move==W_SMALL){minimum='),
        (('    /* Native cIaigiriH::exit', '    if(s->helm_cost_pending&&s->rank)'),
         '    /* A native interrupt may arrive between the blade callback and w_step. */\n'
         '    if(s->move==W_BIG&&s->iai_counter_hit&&!s->rank_paid&&s->rank<3)d.rank_delta=1;\n'),
        ('s->world_iai=s->iai_counter_hit=0;', 's->iai_counter_hit=0;'),
        ('    s->world_iai=move==W_BIG ? ((o->setting_changes>>26)&1) : 0;\n',''),
        ('if(!s->world_iai&&s->move==W_BIG&&s->iai_counter_hit', 'if(s->move==W_BIG&&s->iai_counter_hit'),
        (('        if(s->world_iai&&s->move==W_BIG&&frame>=37', '        if(s->move==W_LAND&&s->helm_cost_pending&&new_sample'),''),
        ('s->source!=W_DRAWN_RUN_SPIRIT))return 0;', '''s->source!=W_DRAWN_RUN_SPIRIT&&s->source!=W_DRAWN_RUN_ATTACK&&
              s->source!=W_TEMPERED_THRUST_UPPER&&s->source!=W_TEMPERED_THRUST_SPIRIT&&
              s->source!=W_IAI_REDRAW)&&s->move!=W_DRAW_DOUBLE)return 0;'''),
        ('    /* Reach the new aim over the source entry blend. */','''    if(s->move==W_SHEATHE||s->move==W_SILK||s->move==W_DRAW_DOUBLE){
        int amount=ls_flow_entry(s->turn_delta,frame-(s->move==W_SILK?s->turn_age:0.f));
        *heading=(s->turn_origin+amount)&65535u;
        if(amount==s->turn_delta)s->turn_duration=0;
        return 1;
    }
    /* Foresight return and Sacred Sheathe keep their own easing. */'''),
        ('s->move=s->bound=s->queued=0;s->source=', 's->rise_pending=s->keys.ready=s->rise_chord_first=0;s->flow_state=0;\n    s->move=s->bound=s->queued=0;s->source=')])
    rise_iai(transform)
    transform('rise_ground_driver.inc',[
        (('/* Rise follow-ups specify','static unsigned rise_follow_start'),''),
        (('static unsigned rise_walk_input_pending','static WDecision rise_ground_step'),'#include "flow_ground.inc"\n'),
        (('    if(s->rise_window_bind!=','    unsigned climb_exit='),'''    WDecision flow=flow_input(s,o,state,pressed,frame,climbing);
    if(flow.kind||s->rise_pending||s->keys.waiting)return flow;
'''),
        ('unsigned open=front?50:back?84:40;', 'unsigned open=front?LS_FRONT_RUN:back?LS_BACK_RUN:state==RISE_LEFT_EVADE_NODE?LS_SIDE_L_RUN:LS_SIDE_R_RUN;'),
        ('d.start=front?0:back?48:44;', 'd.start=front?LS_FRONT_RUN_ENTRY:back?LS_BACK_RUN_ENTRY:LS_SIDE_L_RUN_ENTRY;'),
        ('d.blend=front?20:back?16:18;', 'd.blend=front?LS_FRONT_RUN_BLEND:back?LS_BACK_RUN_BLEND:LS_SIDE_L_RUN_BLEND;'),
        ('b->magnitude>=50&&!s->rise_chord_first','b->magnitude>=50&&frame>=LS_ROUND_RUN&&!s->rise_chord_first'),
        ('b->native_action==4?110:', 'b->native_action==4?LS_POKE_RUN:'),
        ('b->native_action==8?88:', 'b->native_action==8?LS_FADE_RUN:'),
        ('(state==113||state==114)&&(b->native_action==28||b->native_action==29)?86:0;', '(state==113||state==114)&&(b->native_action==28||b->native_action==29)?(state==113?LS_LEFT_RUN:LS_RIGHT_RUN):0;'),
        ('if(r->state==RISE_DRAWN_RUN_NODE)aim.magnitude=0;', '/* A free roll follows the lever. Attack cancels use directional roots. */'),
        ('o->drawn_walk_stopping?RISE_DRAWN_STOP_NODE:', '(o->drawn_walk_stopping||o->flow_idle)?RISE_DRAWN_STOP_NODE:'),
        ('rise_walk_input_pending(s,b)', 'flow_walk_key(s,b)'),
        (('        case W_SHEATHE:{', '        }\n        /* The final step'),
            '        case W_SHEATHE:return flow_iai_step(s,o,fresh);\n'),
        ('    if(s->move==W_SHEATHE_END&&(b->motion_finished', '''    if(s->move==W_SHEATHE_END&&o->grounded&&!o->flow_blocked){
        if((fresh&ML_B)&&b->held==ML_B&&o->stamina>=150.f){
            WDecision roll=world_recovery_roll(s,b);
            roll.source=W_ROUTE_COMMON_ROLL;roll.slot=RISE_ROLL_FRONT_SLOT;roll.blend=10;
            roll.heading=b->magnitude>=50?b->input_heading:b->heading;
            return roll;
        }
        if(b->magnitude>=50&&frame>=LS_STOW_RUN){
            WDecision run=w_swap_native(s,b->magnitude>=110?1:0,b->input_heading);
            run.native_state=2;return run;
        }
    }
    if(s->move==W_SHEATHE_END&&(b->motion_finished''')])
    transform('world_adapter.inc',[
        ('static unsigned rise_normal_sheathe(void *a,unsigned motion)',
         '#include "flow_skills.inc"\nstatic unsigned rise_normal_sheathe(void *a,unsigned motion)'),
        ('    const float rate=WORLD_RISE_QUICK_SHEATHE_3;',
         '    const float rate=ls_gu_sheathe(a,WORLD_RISE_QUICK_SHEATHE_3);'),
        ('''        set_real(a,0x50c,WORLD_RISE_QUICK_SHEATHE_3);
        set_real(a,0x14b0,WORLD_RISE_QUICK_SHEATHE_3);''',
         '''        float stow=ls_gu_sheathe(a,WORLD_RISE_QUICK_SHEATHE_3);
        set_real(a,0x50c,stow);
        set_real(a,0x14b0,stow);'''),
        (('        /* The MOT151 A node applies generic Quick Sheathe', '    }\n    if(world.move==W_SHEATHE_END)'),
         '        return ls_gu_special_rate(a,world.slot==WORLD_IAI_SHEATHE_FAST_SLOT,world.sheathe_level,frame);\n'),
        ('''        return frame>=WORLD_SACRED_QUICK_FRAME
            ?world_sacred_close_rate(world.sheathe_level):1.0f;''',
         '        return ls_gu_sacred_close(a,world.sheathe_level,frame);'),
        ('    float scale=world_original_attack_scale(collider);',
         '''    float scale=world_original_attack_scale(collider);
    if(ls_air_cut && collider && world_owns_weapon_hit(collider))
        scale*=ls_gu_air_rate((void *)(uptr)world_attack_actor,collider);'''),
        ('    world_attack_owned=0;world_hit=-1;', '    ls_air_cut=0;world_attack_owned=0;world_hit=-1;'),
        ('    if(mark)*weapon&=~8u;', '''    if(mark)*weapon&=~8u;
    ls_gu_jump_type((void *)((uptr)a+0x3020),e->hit);
    ls_air_cut=ls_gu_air_cut(e->hit,world.source);'''),
        ('    typedef void (__attribute__((pcs("aapcs-vfp"))) *Stamina)(void *,float);',
         '    typedef void (__attribute__((pcs("aapcs-vfp"))) *EscapeCost)(void *,unsigned,float);'),
        ('    ((Stamina)(main_base+0x2a5ce4))(a,-cost);',
         '    ((EscapeCost)(main_base+0x2a5ebc))(a,0,-cost);'),
        ('static void world_cleanup(void *a,unsigned keep_hit)', '''#include "flow_cleanse.inc"
static void world_cleanup(void *a,unsigned keep_hit)'''),
        ('    world_bound=0;', '    ls_escape_reset();\n    world_bound=0;'),
        ('    world_detector_begin(a);', '    ls_escape_enter(a);\n    world_detector_begin(a);'),
        ('static void world_commit(void *a,WDecision d)', '''extern unsigned ml_ls_common_landing_draw(void *,unsigned,unsigned);
extern unsigned ml_ls_wire_chord_pending(void *);
#include "flow_adapter.inc"
static void world_commit(void *a,WDecision d)'''),
        ('MLObservation raw=observe(a,0);w_keys_tick(&world.keys,&raw);','MLObservation raw=observe(a,1);w_keys_tick(&world.keys,&raw);'),
        ('    if(world_floor_depth&&world_air_owner(a)&&state==64', '''    if(state==64||state==4||state==8){
        ls_escape_tick(a);
        if(!world_impact_armor_depth){world.keys.waiting=world.keys.ready=world.keys.recovery_sample=world.rise_pending=0;ls_steer.actor=0;}
    }
    if(world_floor_depth&&world_air_owner(a)&&state==64'''),
        ('    /* Native stick+B uses side rolls', '''    /* GU can request walking between the first free pad sample and the
     * weapon VM. Give immediate commands this one idle update only. */
    if(state==2&&!action&&ls_flow_before_walk(&world,sample_sequence,real(a,0x13e0))&&
       u16(a,0x2508)==64&&!byte(a,0x31e0)&&flow_idle(a)&&world_ready(a))return 1;
    if((attack||(state==1&&(action==6||action==13||action==14)))&&flow_idle(a)&&world_ready(a))return 1;
    /* Native stick+B uses side rolls'''),
        ('!o->alive||world_scroll_menu_open()||world_scroll.request_epoch',
         '!o->alive||ls_input_blocked()||world_scroll.request_epoch'),
        ('    unsigned x=b->held&ML_X;', '''    unsigned blocked=ls_input_blocked();
    if(blocked)world_iai_put_away.redraw=0;
    unsigned x=b->held&ML_X;'''),
        ('if(grounded&&b->held==ML_X&&!world_iai_put_away.x_held',
         'if(!blocked&&grounded&&b->held==ML_X&&!world_iai_put_away.x_held'),
        ('if(frame>=60.f)moving_sheathe_input.wire=kind+1;',
         'if(frame>=60.f&&!ls_input_blocked())moving_sheathe_input.wire=kind+1;'),
        ('    if(moving_sheathe_input.sample!=b->sample_sequence){','''    unsigned blocked=ls_input_blocked();
    if(blocked){
        moving_sheathe_input.pending=moving_sheathe_input.wire=0;
        moving_sheathe_input.held=b->held;
        moving_sheathe_input.sample=b->sample_sequence;
    }else if(moving_sheathe_input.sample!=b->sample_sequence){'''),
        ('unsigned move=b->magnitude>=50,button=moving_sheathe_input.pending',
         'unsigned move=!blocked&&b->magnitude>=50,button=moving_sheathe_input.pending'),
        ('if(!move&&!wire&&button!=ML_B&&rise_chord.actor==a',
         'if(!blocked&&!move&&!wire&&button!=ML_B&&rise_chord.actor==a'),
        ('    WDecision d=w_step(&world,&o);','''    o.flow_blocked=ls_input_blocked();
    o.flow_idle=flow_idle(a);
    ls_escape_tick(a);
    WDecision d=w_step(&world,&o);'''),
        ('    world_loop_heading(a);\n#if ML_WORLD_AUDIO_PROBE','    world_loop_heading(a);ls_steer_step(a);\n#if ML_WORLD_AUDIO_PROBE'),
        ('        virtual_request(a,state,d.native_action,flags);','''        virtual_request(a,state,d.native_action,flags);
        if(d.flow_steer&&state==16&&u16(a,STATE)==16&&u16(a,ACTION)==d.native_action)
            ls_steer=(typeof(ls_steer)){a,byte(a,AREA),d.native_action,d.slot,d.turn_heading,sample_sequence,d.start};'''),
        ('    if(defer_heading&&ground_sheathe_entry){','''    if(!defer_heading&&d.kind==W_ENTER&&d.move==W_SHEATHE&&d.heading!=u16(a,HEADING)){
        world.turn_origin=u16(a,HEADING);
        world.turn_delta=ml_heading_delta(world.heading,world.turn_origin);
        world.turn_duration=16.f;
        d.heading=world.turn_origin;
    }
    if(defer_heading&&ground_sheathe_entry){'''),
        ('if((d.native_action==16||d.native_action==17)&&(u16(a,MOTION)==0x569', 'if(!d.preserve_heading&&(d.native_action==16||d.native_action==17)&&(u16(a,MOTION)==0x569'),
        ('if(frame<66||b->magnitude<50||!grounded)', 'if(blocked||frame<LS_PUT_RUN||b->magnitude<50||!grounded)'),
        ('++submitting;virtual_request(a,1,0,0);--submitting;\n    return u16(a,ACTION)!=2||u16(a,STATE)!=1;', '''++submitting;virtual_request(a,2,b->magnitude>=110?ml_ls_sheathe_run(b->actor):0,0);--submitting;
    return u16(a,ACTION)!=2||u16(a,STATE)!=1;''')])
    transform('rise_item_runtime.inc',[
        ('static Word ls_item_actor;', 'static Word ls_item_actor;\n#include "flow_skeleton.inc"'),
        ('        install_evade_step_pose();', '        install_evade_step_pose();\n        ls_install_pose();')])
    transform('../../shared-items/field_slope.inc',[
        ('static Word evaluate_field_root(', '#include "flow_dash.inc"\nstatic Word evaluate_field_root('),
        ('    /* The idle and stop carriers can suppress', '''    if(field_slope.rate==.5f && field_slope.root_side==0.f &&
       ls_dash_step(actor,FIELD(Word,actor,FIELD_ROOT_CURSOR)))
        return original_field_root(actor,b,c,d);
    /* The idle and stop carriers can suppress'''),
        ('        field_slope.root_side = side;', '''        field_slope.root_side = side;
        /* The slope mixer has already set the wrap baseline. Keep its
           row active until GU records the blended sample for next tick. */
        ls_dash_step(actor,expected);'''),
        ('    Word result = native(actor, b, c, d);\n    for (unsigned i = 1;', '    ls_mixed_support(actor,rows,cursors,frame);\n    Word result = native(actor, b, c, d);\n    for (unsigned i = 1;'),
        ('static Word evaluate_field_pose(', '#include "flow_pose.inc"\nstatic Word evaluate_field_pose('),
        ('    if (!field_gait_bound(actor) || FIELD(uint8_t, actor, PHYSICS_MODE))\n        return native(actor, b, c, d);\n    struct FieldTrackBlend mix;',
         '''    if(ls_pose_ready(actor))return ls_pose(native,actor,b,c,d);
    if (!field_gait_bound(actor) || FIELD(uint8_t, actor, PHYSICS_MODE))
        return native(actor, b, c, d);
    struct FieldTrackBlend mix;''')])
    transform('gu_adapter.c',[
        ('rise_normal_sheathe(a,0x500+motion-5000))speed=WORLD_RISE_QUICK_SHEATHE_3;',
         'rise_normal_sheathe(a,0x500+motion-5000))speed=ls_gu_sheathe(a,WORLD_RISE_QUICK_SHEATHE_3);'),
        ('static PublicPatch patches[12];','static PublicPatch patches[13];'),
        ('    if(!rise_ls_install_input()){restore();return 0;}',
            '    if(!rise_ls_install_input()||!ls_install_water_query(vt)){restore();return 0;}'),
        ('#include "rise_side_grip.inc"', '#include "rise_side_grip.inc"\n#include "flow_hit.h"'),
        ('    if((motion>>8)!=5||!(frame>=0&&frame<10000))return 0;', '''    if(role==9&&u16(a,STATE)==64&&(byte(a,DRAWN)&1)&&rise_ls_control_mode){
        unsigned m=*(const uint16_t *)((uptr)a+MOTION);
        if((m>>8)==5)m=0x500+ml_ls_motion_source_slot((u32)(uptr)a,m);
        if(ls_grip_hit(u16(a,ACTION),m,byte(a,5),byte(a,0x2505),u16(a,0x2508)==64?u16(a,0x250c):0)){
            for(unsigned i=0;i<3;++i)out[i]=side_grip[0][i];
            out[3]=out[11]=0;
            for(unsigned i=0;i<4;++i)out[i+4]=side_grip[0][i+3];
            out[8]=out[9]=out[10]=1;*joint=12;*closed=0;return 1;
        }
    }
    if((motion>>8)!=5||!(frame>=0&&frame<10000))return 0;'''),
        (('        if(motion==1011&&from!=0x10b','        if(motion==1018&&from!=0x112'),'''        /* GU tests the end of the long recovery, but short roar tests F76. */
        if(motion==1012&&from==267&&u16(a,STATE)==64&&ls_ear(u16(a,ACTION))&&
           !byte(a,0x2505)&&rise_ls_control_mode&&local_guild(a)){
            uptr resource=word(a,0xf18),bank=resource?word((const void *)resource,0x64):0;
            unsigned slot=(byte(a,DRAWN)&1)?403:404;
            if(world_silk_slot_ready(bank,slot,71)){
                motion=5000+ml_ls_private_motion((u32)(uptr)a,slot);
                flags|=0x81u;blend=6.f;
            }
        }
'''),
        ('#include "rise_ls_chords.inc"', 'static void flow_reaction_poll(void *,unsigned);\n#include "rise_ls_chords.inc"'),
        ('    if(!pad_valid)return;', '''    if(!pad_valid){
        /* No poll on this sample. Expire the LS discriminator here,
           without touching the native item map or legacy L replay. */
        if(rise_ls_control_mode){
            rise_chord.single=rise_chord.solo_zl=0;
            rise_chord.recovery.remaining=0.f;
            world_scroll.pending=0;
        }
        return;
    }'''),
        ('    if(rise_ls_wire_chords(a,map,slot,raw))return;', '    flow_reaction_poll(a,raw);\n    if(rise_ls_wire_chords(a,map,slot,raw))return;'),
        ('#include "std_roll_follow.inc"',''),
        ('    ++sample_sequence;ml_pad_read();', '''    /* Refreshing the item map is not a second hunter input sample. */
    if(pad_address&&(uptr)object==pad_address+0x6b98)++sample_sequence;
    ml_pad_read();'''),
        ('    if(world_update(a,&o)){--update_depth;return 0;}', '''    if(original==original_common1&&flow_roll(a,&o)){--update_depth;return 0;}
    if(world_update(a,&o)){--update_depth;return 0;}'''),
        ('    if(original==original_common1 && o.native_action==6)std_roll_follow(a,&o);','')])


    transform('../../shared-items/drawn_walk.inc',[
        ('#include "rise_evade_gait.h"', '#include "rise_evade_gait.h"\n#include "flow_graph.h"\n#include "flow_motion.h"\n#include "flow_dash.h"'),
        ('RISE_EVADE_WALK_FORWARD_SLOT,63,63,26,0','RISE_EVADE_WALK_FORWARD_SLOT,63,LS_BRIDGE_F,LS_BRIDGE_F_ENTRY,LS_BRIDGE_F_BLEND'),
        ('RISE_EVADE_WALK_BACK_SLOT,   57,57,26,0','RISE_EVADE_WALK_BACK_SLOT,57,LS_BRIDGE_B,LS_BRIDGE_B_ENTRY,LS_BRIDGE_B_BLEND'),
        ('    int16_t entry_yaw;','    int16_t entry_yaw;\n    uint16_t intent;bool redirected;'),
        ('    drawn_walk.entry_yaw=', '''    drawn_walk.redirected=false;
    drawn_walk.intent=input_heading(actor);
    drawn_walk.entry_yaw='''),
        (('    /* The left and right run starts assume a quarter turn.', '    apply_root_turn(actor,drawn_walk.turn,origin,frame);'),'''    if(drawn_walk.gait==DRAWN_STEP_LEFT||drawn_walk.gait==DRAWN_STEP_RIGHT){
        uint16_t start=drawn_walk.origin+drawn_walk.entry_yaw;
        int delta=(int16_t)(drawn_walk.intent-start);
        if(delta==-32768&&drawn_walk.gait==DRAWN_STEP_LEFT)delta=32768;
        face_heading(actor,start+ls_flow_side(delta,frame-drawn_walk.entry_frame));
        return;
    }
    uint16_t origin=drawn_walk.origin;
'''),
        (('static int ls_turn_step(','static Word update_drawn_walk('),'#include "flow_stride.inc"\n\n'),
        (('    if (moving && steer && (gait == DRAWN_WALK_LOOP','    bool axe_pivot'),'''    uint16_t aim=moving&&steer?input_heading(actor):heading;
    if (moving && gait != DRAWN_WALK_STOP) {
        Word result = original_movement(actor, b, c, d);
        if (!has_drawn_walk(actor)||drawn_walk.gait!=gait||
            FIELD(uint8_t,actor,PHYSICS_MODE)) return result;
    }
    /* TDB71 / 100:4 stays bound on a continuous 180-degree reversal.
       Side starts 100:6/7 belong to idle and stop -> run, not this loop. */
    set_drawn_walk_rate(actor);
    if(gait!=DRAWN_WALK_STOP){
        ls_stride_update(actor,gait,heading,aim,frame,moving&&steer);
        heading=FIELD(uint16_t,actor,HEADING);
    }
'''),
        ('motion->loop_frame,motion->loop_blend,input_heading(actor)','motion->loop_frame,motion->loop_blend,heading')])
    transform('../../shared-items/field_gait.inc',[
        ('    bool sheathe_entry;', '    bool sheathe_entry,reversing;\n    LsPivot pivot;\n    LsDashPivot dash;'),
        ('    field_gait.actor = actor;', '    field_gait.dash=(LsDashPivot){0};\n    field_gait.pivot.age=0.f;\n    field_gait.actor = actor;'),
        ('static void set_field_gait_rate(Word actor)', 'static void set_field_gait_rate(Word actor, float pace)'),
        ('    float speed = field_loop_rate(actor);', '    float speed = field_loop_rate(actor)*pace;'),
        ('    set_field_gait_rate(actor);', '''    bool pivot_ok=guide && previous_source==FIELD_RUN_LOOP && source==FIELD_RUN_LOOP &&
        action==FIELD_RUN_ACTION && field_gait_bound(actor) && !field_gait.turn &&
        !field_gait.continuous_start && !field_gait.idle_start && !field_sprint_held() &&
        FIELD(uint16_t,actor,STICK_MAGNITUDE)>=FIELD_STICK_RUN &&
        FIELD(float,actor,0x1084)>=.999f && FIELD(float,actor,0x1084)<=1.001f;
    float pace=ls_pivot_rate(&field_gait.pivot,old,aim,FIELD(float,actor,0x1c),pivot_ok);
    bool dash_ok=guide && previous_source==FIELD_DASH_LOOP && source==FIELD_DASH_LOOP &&
        action==FIELD_DASH_ACTION && field_gait_bound(actor) && !field_gait.turn &&
        !field_gait.continuous_start && !field_gait.idle_start && field_sprint_held() &&
        FIELD(uint16_t,actor,STICK_MAGNITUDE)>=FIELD_STICK_RUN &&
        ls_dash_level(FIELD(float,actor,0x1084));
    ls_dash_tick(&field_gait.dash,old,aim,FIELD(float,actor,0x1c),dash_ok);
    set_field_gait_rate(actor,pace);'''),
        ('    if (source != previous) {', '    if (source != previous) {\n        field_gait.reversing=false;'),
        ('    if (field_gait_bound(actor) && FIELD(uint8_t,actor,5) && ls_gait_free(actor) &&', '''    bool guide=false;
    if (field_gait_bound(actor) && FIELD(uint8_t,actor,5) && ls_gait_free(actor) &&'''),
        ('                ls_assist_turn(actor);','                guide=ls_gait_input(actor);'),
        ('    Word result = original_movement(actor, b, c, d);\n    if (!field_gait_bound(actor)) return result;', '''    unsigned previous_source=field_gait.source;
    uint16_t old=FIELD(uint16_t,actor,HEADING);
    uint16_t aim=guide?input_heading(actor):old;
    Word result = original_movement(actor, b, c, d);
    if (!field_gait_bound(actor)) return result;
    if(guide&&field_gait.source==previous_source&&!FIELD(uint8_t,actor,PHYSICS_MODE)&&
       !(FIELD(uint8_t,actor,DRAWN)&1)&&!field_gait.turn&&!field_gait.continuous_start){
        bool loop=field_gait_loop(previous_source);
        int remaining=(int16_t)(aim-old);
        if(loop&&ls_flow_reverse(old,aim))field_gait.reversing=true;
        if(remaining>=-2086&&remaining<=2086)field_gait.reversing=false;
        /* Cmd15 goes through a pivot in the field graph. The current LS
           resource bank shares the running clip. Use the quicker pivot
           turn until the forward sector, then return to AngleSpeed 0. */
        float rate=loop?(field_gait.reversing?.20f:.09f):.20f;
        face_heading(actor,old+ls_flow_turn(old,aim,FIELD(float,actor,0x1c),rate));
    }''')])
    transform('world_sacred.inc',[
        ('    s->sacred_follow_keys=0;\n    return (WDecision){.kind=W_MOTION', '''    s->sacred_follow_keys=s->rise_chord_first=0;s->rise_chord_time=0;
    return (WDecision){.kind=W_MOTION'''),
        ('    unsigned physical=b->held;', '''    w_rise_chord_tick(s,b);
    unsigned physical=0;'''),
        ('        unsigned pre=0;\n        switch(physical){', '''        physical=flow_partner(s,b,ML_X|ML_A|ML_R);
        unsigned pre=0;
        switch(physical){'''),
        ('            unsigned solo=!(physical&(physical-1));',''),
        ('            s->sacred_follow_ready=s->sacred_frame+(solo&&pose>=r->open?WORLD_CHORD_GRACE:0);',''),
        ('(!ending&&s->sacred_frame<s->sacred_follow_ready)','(!ending&&flow_follow_waiting(s,keys))'),
        ('    s->consumed|=keys;\n    unsigned heading=b->heading;', '''    s->consumed|=keys&b->held;
    s->rise_chord_first=0;
    MLObservation aim_at_exit=*b;
    if(b->magnitude<50&&s->sacred_follow_magnitude>=50){
        aim_at_exit.input_heading=s->sacred_follow_direction;
        aim_at_exit.magnitude=s->sacred_follow_magnitude;
    }
    b=&aim_at_exit;
    unsigned heading=b->heading;'''),
        ('    if(keys==ML_B){\n        MLObservation aim=*b;', '''    if(keys==ML_B){
        if(o->stamina<150.f)return (WDecision){0};
        MLObservation aim=*b;'''),
        ('    d=combine(d,w_leave(s));\n    d.kind=W_IDLE;\n    return d;', '    return combine(d,flow_end_to_gait(s,o));')])
    transform('world_silk.inc',[
        (('    if(!pressed||!o->grounded)return;','    unsigned pre=0,open=w_silk_recovery_open(s,keys,&pre);'),'''    if(!(pressed&~s->consumed)||!o->grounded)return;
    unsigned keys=flow_partner(s,b,ML_R|ML_A|ML_X|ML_B);
    s->queued_mask=0;
    if(s->rise_chord_first){
        const unsigned pairs[]={ML_R|ML_A,ML_R|ML_B,ML_X|ML_A};
        s->rise_chord_first=0;
        for(unsigned i=0;i<sizeof(pairs)/sizeof(*pairs);++i){
            if(!(pairs[i]&keys))continue;
            unsigned pre=0,open=w_silk_recovery_open(s,pairs[i],&pre);
            if(open&&b->animation_frame+WORLD_CHORD_GRACE+pre>=open){
                s->rise_chord_first=keys;break;
            }
        }
    }
'''),
        ('if(open&&b->animation_frame>=open-pre&&','if(open&&b->animation_frame+pre>=open&&'),
        ('s->rise_chord_first==s->queued_mask&&!(kick_landing&&done)','flow_follow_waiting(s,s->queued_mask)&&!done'),
        ('    if(done){\n        WDecision end=w_leave(s);end.kind=W_IDLE;return combine(d,end);\n    }', '''    if(done){
        if(timed_recovery)return combine(d,flow_end_to_gait(s,o));
        WDecision end=w_leave(s);end.kind=W_IDLE;return combine(d,end);
    }''')])
    transform('world_silk_input.inc',[
        ('!o->resources_ready || o->scroll_target || world_scroll_menu_open() ||',
         '!o->resources_ready || o->scroll_target || ls_input_blocked() ||')])
    transform('rise_ls_chords.inc',[
        ('    unsigned faces=raw&SCROLL_PAD_FACE;', '''    /* Active LS uses ZL for swap. Leave L and the item map intact.
       Returning zero here would invoke legacy L replay. */
    if(raw&SCROLL_PAD_L){
        rise_chord.single=rise_chord.solo_zl=0;
        rise_chord.recovery.remaining=0.f;
        rise_chord.previous=world_scroll.previous=raw;
        rise_ls_blocked_faces=0;
        world_scroll.owned=world_scroll.chord_owned=world_scroll.chord.face=0;
        world_scroll.chord_mask=world_scroll.replay_face=world_scroll.replay_l=0;
        world_scroll.pending=0;
        return 1;
    }
    unsigned faces=raw&SCROLL_PAD_FACE;'''),
        ('    if(claimed || u16(actor,STATE)==64){', '''    /* Keep a short tap alive through the scroll chord discriminator.
       A new motion or sheathe cannot inherit a previous wire cast. */
    if(rise_chord.single&&(rise_chord.binding!=bind_generation||
       rise_chord.request_drawn!=(byte(actor,DRAWN)&1)))rise_chord.single=0;
    if(claimed || u16(actor,STATE)==64){'''),
        ('wire&&fresh&&faces==SCROLL_PAD_FACE&&','wire&&fresh&&(faces|rise_chord.single)==SCROLL_PAD_FACE&&'),
        ('(!wire||!(faces&rise_chord.single)||rise_chord.elapsed>=WORLD_CHORD_GRACE-.01f)','(!wire||rise_chord.elapsed>=WORLD_CHORD_GRACE-.01f)')])
    # The private SDK12 snapshot supplies the LS air dodge. Refuse a
    # future source sync that would pay it both here and in the helper.
    wire=(c/'../../shared-items/wiredash.inc').read_text(encoding='utf8').lower()
    if '0x2a645c' in wire:raise ValueError('Review LS Air dodge ownership')
    transform('../../shared-items/wirefall_flight.inc',[
        ('    if ((!ground_loop || !grounded) && dash_airborne(actor) &&', '''    bool blocked=(held&PAD_L)||scroll_menu_open()||radial_owns_input(actor)||forge_graphics_isMenuOpen();
    if(blocked)wiredash.follow=0;
    if (!blocked && (!ground_loop || !grounded) && dash_airborne(actor) &&'''),
        ('!weapon_commands_suppressed(actor) && !scroll_menu_open()', '!weapon_commands_suppressed(actor)')])
    # The LS donor has its own copy of both escapes. Shared wirefall is
    # imported separately by shared_travel.py. Leave running.inc untouched.
    escape_cost=[
        ('*Stamina)(Word, float);', '*EscapeCost)(Word, Word, float);'),
        ('((Stamina)(uintptr_t)(base + 0x2a5ce4))(actor, -150.f);',
         '((EscapeCost)(uintptr_t)(base + 0x2a5ebc))(actor, 0, -150.f);')]
    transform('../../shared-items/swap.inc',escape_cost)
    transform('../../shared-items/wiredash.inc',[
        *escape_cost,
        ('''    if(ls_wire_edge_actor==actor){
        pressed |= ls_wire_edges;
        held = ls_wire_held;
    }''','''    if(!pad){
        /* Drop commands, not the flight clock, landing or steering. */
        wiredash.follow=wiredash.attack=wiredash.pending_wire=0;
        wiredash.pending_swap=wiredash.evade=false;
    }else if(ls_wire_edge_actor==actor){
        pressed |= ls_wire_edges;
        held = ls_wire_held | (held & PAD_L);
    }
    ls_wire_held=0;'''),
        ('''    if (wiredash.phase != DASH_CAST && dash_airborne(actor) &&
        !weapon_commands_suppressed(actor) && !scroll_menu_open() &&
        update_wire_air_commands(actor, frame, pressed, held, pull)) return;''','''    bool ls_dodge_origin = wiredash.phase == DASH_PULL || wiredash.phase == DASH_FALL ||
        wiredash.phase == DASH_HANG;
    bool ls_air_blocked=(held&PAD_L)||scroll_menu_open()||radial_owns_input(actor)||forge_graphics_isMenuOpen();
    if(ls_air_blocked){
        wiredash.attack=0;wiredash.evade=false;
    }
    if (!ls_air_blocked && wiredash.phase != DASH_CAST && dash_airborne(actor) &&
        !weapon_commands_suppressed(actor) &&
        update_wire_air_commands(actor, frame, pressed, held, pull)) {
        /* LS 461 is MOT20 / Air F0. The LS snapshot has a separate
           wiredash. Both steering paths return here after a paid bind. */
        if (ls_dodge_origin && wiredash.phase == DASH_EVADE && dash_airborne(actor)) {
            extern void ml_ls_native_cleanse(Word, unsigned);
            ml_ls_native_cleanse(actor, 0);
        }
        return;
    }'''),
        ('    wiredash.pending_wire = kind + 1;', '''    wiredash.follow=0;
    wiredash.pending_swap=false;
    wiredash.pending_wire = kind + 1;'''),
        (('    bool commands = !weapon_commands_suppressed(actor) && !scroll_menu_open();','    if (commands && motion->roll && frame >= motion->roll &&'),'''    bool blocked=(held&PAD_L)||scroll_menu_open()||radial_owns_input(actor)||forge_graphics_isMenuOpen();
    bool commands=!blocked&&!weapon_commands_suppressed(actor);
    apply_root_turn(actor,find_root_turn(current_blade_slot(actor)),wiredash.land_basis,frame);
    if(blocked){
        wiredash.follow=wiredash.pending_wire=0;wiredash.pending_swap=false;
    }else if(frame>=(float)motion->wire-motion->swap_pre&&scroll_chord(actor,true)){
        wiredash.pending_swap=true;wiredash.follow=wiredash.pending_wire=0;
    }else if(commands){
        unsigned next=0;
        if(frame>=(float)motion->draw-motion->draw_pre){
            if(sheathed_axe_pressed(pressed))next=WIRE_FOLLOW_AXE;
            else if(pressed&PAD_X)next=WIRE_FOLLOW_SWORD;
        }
        if(motion->roll&&frame>=(float)motion->roll-motion->roll_pre&&(pressed&PAD_B)){
            next=WIRE_FOLLOW_ROLL;wiredash.evade_heading=input_heading(actor);
        }
        if(next){
            wiredash.follow=next;wiredash.pending_swap=false;wiredash.pending_wire=0;
        }
    }
''')])
