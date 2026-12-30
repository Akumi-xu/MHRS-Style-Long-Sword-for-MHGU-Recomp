import sys,shutil
from pathlib import Path
from profile_ls import profile,pose_count,RELEASE,checked_stage,THREAD_FRAMES
scene='--scene-runtime' in sys.argv
if scene:sys.argv.remove('--scene-runtime')
features,version=profile(sys.argv[1:])
if scene and '--release12' not in sys.argv:raise ValueError('Scene requires the ordinary release profile')
here=Path(__file__).resolve().parent
root=here.parents[2]
sources=here.parent/'rise_sources'
src=sources/'ls-sdk12/std'
dest=checked_stage(root)
c=dest/'plugin/c'
old=here.parent/'iai_stock_f50'
# This private mode stages the gameplay, audio, camera and target adapters
# only. The Relink compositor owns all weapon visuals.
omit=['target','*.nro']
if scene:
 omit.extend(['world_simple_fx*','world_helm_iai_fx.inc','world_rise_fx.inc',
              'world_thrust_foresight_fx.inc','world_particle_dynamics.inc','world_effects.inc',
              'rise_ls_epv.inc','rise_ls_effect_data.h','rise_travel_feedback.inc','world_harvest_outline.inc'])
shutil.copytree(src,dest,dirs_exist_ok=True,ignore=shutil.ignore_patterns(*omit))
if scene:
 shutil.copyfile(here.parent/'runtime/scene_actor.inc',c/'std_effects.inc')
if not scene:
 for name in ['body_sacred','body_iai']:
  shutil.copy2(old/(name+'.inc'),c)
 for name in ['body_iai_keys.h','body_sacred_data.h']:
  shutil.copy2(sources/'vfx_inputs/iai_body_stock'/name,c)
def patch(name,edits):
 p=c/name
 s=p.read_text(encoding='utf8')
 for before,after in edits:
  assert s.count(before)==1,(name,before,s.count(before))
  s=s.replace(before,after)
 p.write_text(s,encoding='utf8')
if version:
 suffix=' preview' if version.startswith('1.1.') and version!='1.1.0' else ''
 patch('../src/lib.rs',[('Rise LS V1.0 standard native-fx compat-1212',f'Rise LS V{version} standard native-fx Recomp{suffix}')])
 patch('../Cargo.toml',[('version = "0.1.0"',f'version = "{version}"')])
 patch('gu_adapter.c',[('if(logs>=12000)return;', 'if(logs>=1024)return;')])
if not scene:
 guest=(old/'guest.inc').read_text()
 guest=guest[:guest.index('    if (big && frame>=18')]+guest[guest.index('    if (big && frame>=50'):]
 guest=guest.replace('iai_f50','rise_ls_vfx_std').replace('world_fx_begin','std_begin').replace('world_fx_tick','std_iai_tick')
 guest=guest.replace('        iai_bind_model(r);','        std_bind(r);\n        iai_bind_model(r);')
 guest=guest.replace('    if (iai_handle && manager == iai_manager) return 1;', '''    if (iai_handle && manager == iai_manager) return 1;
     if(iai_manager!=manager){iai_handle=0;iai_manager=0;}''')
 guest=guest.replace('iai_models[92]','iai_models[4*92]').replace('unsigned area, serial, frozen','unsigned area, serial, tier, frozen')
 guest=guest.replace('    unsigned end=sizeof("effect/rise_ls/f50_e")', """    if(name[13]=='r' && name[14]>='1' && name[14]<='3'){
         unsigned rank=name[14]-'0';
         for(unsigned i=0;i<3;i++){
             char path[]="effect/lsstd/r1f50_00_p";
             path[14]=name[14];path[16]=iai_layers[i].path[16];path[17]=iai_layers[i].path[17];
             if(name[19]<'0'||name[19]>'5'||name[20]<'0'||name[20]>'9')break;
             path[19]=name[19];path[20]=name[20];
             unsigned age=10*(name[19]-'0')+name[20]-'0';
             if(age<iai_layers[i].life && world_resource_path(name,path)){
                 iai_models[rank*92+iai_layers[i].first_model+age].resource=resource;
                 return;
             }
         }
     }
     unsigned end=sizeof("effect/rise_ls/f50_e")""")
 guest=guest.replace('iai_models+layer->first_model+age','iai_models+cast->tier*92+layer->first_model+age')
 guest=guest.replace('iai_emit(actor,layer->first_uid+age,','iai_emit(actor,layer->first_uid+age+(cast->tier?0x2000+cast->tier*256:0),')
 guest=guest.replace('.owner=actor,.area=area,.serial=iai_serial','.owner=actor,.area=area,.serial=iai_serial,.tier=std_cast_tier')
 if version==RELEASE:
  # Keep the ranked Sunbreak arc and use the quest-owned split bank.
  guest=guest[:guest.index('static int iai_bank_ready(')]+'#include "std_quest_bank.inc"\n'+guest[guest.index('static uptr iai_emit('):]
  guest=guest.replace('    log_event(first?"iai_stock_emit":"iai_stock_age",','    if(first)log_event("rise_iai_arc",')
 (c/'std_iai.inc').write_text('#define IAI_STOCK_BODY 1\n#define IAI_STOCK_SACRED 1\n'+guest)
 shutil.copy2(here/'effects.inc',c/'std_effects.inc')
 shutil.copy2(here/'moves.inc',c/'std_moves.inc')
 # Both the generated resource indices and the pose array use this profile.
 defines=''.join('#define STD_'+flag[2:].upper().replace('-','_')+' 1\n' for flag in features[1:])
 poses=pose_count(features)
 if version==RELEASE:
  defines+='#define STD_ORBIT 1\n'
  poses+=7+THREAD_FRAMES+2
 patch('std_effects.inc',[('enum { STD_COUNT=184 };',defines+'enum { STD_COUNT=%d };'%poses)])
 for flag,name in [('--detail','details'),('--spirit-body','spirit_body'),('--shared-spirit','shared_spirit'),
                   ('--veil','veil'),('--aura','aura'),('--azure','azure')]:
  if flag in features:
   shutil.copy2(here/(name+'.inc'),c/('std_'+name+'.inc'))
 if '--spirit-body' in features:
  # Reuse the calibrated shared tracks without flooding the release log on every combo.
  patch('body_iai.inc',[
   ('stock_body_emit(actor,key->uid,point,0)', 'stock_body_emit(actor,run->shared==2 ? 0x6200+key->uid-0x4300 : key->uid,point,0)'),
   ('if (!world_resource_path(name,path)) return;', '''if (!world_resource_path(name,path)) {
            static unsigned drawn;
            char spirit[]="effect/lsstd/spbody00_00";
            for(unsigned i=0;i<5;++i)spirit[pos+i]=path[pos+i];
            if(!world_resource_path(name,spirit))return;
            unsigned t=10*(name[pos]-'0')+name[pos+1]-'0';
            if(t<IAI_BODY_TRACKS && !(drawn&(1u<<t)) && word(g,0xb0)){
                drawn|=1u<<t;
                log_event("std_aura_draw",t,iai_body_tracks[t].entry,10*(name[pos+3]-'0')+name[pos+4]-'0',0);
            }
            return;
        }'''),
   ('    iai_body_drawn=0;', '    if(shared!=2)iai_body_drawn=0;'),
   ('if (proof && !(run->origin_logged', 'if (proof && run->shared!=2 && !(run->origin_logged')])
 if '--shared-spirit' in features:
  # On a paid Sacred entry FRAME can still be the outgoing close clip.
  # Start the first EPV key now, then age that cast across the handoff.
  patch('body_sacred.inc',[
   ('static void sacred_body_paid', 'static void *std_first_charge;\nstatic void sacred_body_paid'),
   ('if(tier==1)stock_iai_body_start(a);','if(tier==1)std_first_charge=a;')])
  patch('body_iai.inc',[
   ('iai_body_begin(actor,0,1)', 'iai_body_begin(actor,real(actor,FRAME),1)'),
   ('run->shared==2 ? 0x6200+key->uid-0x4300 : key->uid','0x6200+key->uid-0x4300')])
# The old projected ring was drawn in ImGui over actors. Only remove this
# pass in the staged ordinary plugin. Keep the scroll HUD and field physics.
hud=(c/'rise_item_runtime.inc').read_text(encoding='utf8')
begin=hud.index('        extern unsigned ml_harvest_outline(')
end=hud.index('        draw_scroll_icon(draw,font,view);',begin)
assert 'ImDrawList_AddTriangleFilled' in hud[begin:end]
patch('rise_item_runtime.inc',[(hud[begin:end],'')])
patch('world_adapter.inc',[
 ('#include "world_harvest_outline.inc"',''),
 ('    harvest_outline_color=harvest_sample_outline(a);',''),
 ('        world_redirection_actor=0;', '        if(sv.actor==a){sv.page=world.swap_page;sv.aiki=automatic?15:0;}\n        world_redirection_actor=0;'),
 ('#include "world_follow.inc"','static void std_blossom(void *,unsigned);\nstatic void std_hit(void *,const float *,unsigned);\nstatic void std_helm_hit(void *,const float *,unsigned,unsigned);\n#include "world_follow.inc"'),
 ('#include "world_simple_fx.inc"','#include "world_simple_fx.inc"\n#include "std_effects.inc"'),
 ('world_fx_begin(a);','world_fx_begin(a);std_begin(a);'),
 ('world_fx_tick(a);','world_fx_tick(a);std_tick(a);'),
 ('world_sacred_charge_audio(a,world.sacred_charge);','world_sacred_charge_audio(a,world.sacred_charge);\n            sacred_body_paid(a,world.sacred_charge);')])
patch('world_follow.inc',[
 ('unsigned shell,request,kind,helm_impact;', 'unsigned shell,request,kind,helm_impact,fx_rank,fx_index;'),
 ('.request=word(shell,0x136c),.kind=job->kind,','.request=word(shell,0x136c),.kind=job->kind,.fx_rank=job->tier,.fx_index=job->emitted,'),
 ('static unsigned rise_contact_shell(void *);','static unsigned rise_contact_shell(void *,unsigned *,unsigned *);'),
 ('static unsigned rise_contact_shell(void *attack)','static unsigned rise_contact_shell(void *attack,unsigned *tier,unsigned *index)'),
 ('0x136c))return p->kind;','0x136c)){*tier=p->fx_rank;*index=p->fx_index;return p->kind;}'),
 ('unsigned kind=rise_contact_shell(attack);','unsigned tier_fx=0,index_fx=0;\n            unsigned kind=rise_contact_shell(attack,&tier_fx,&index_fx);\n            if(kind==W_KICK_HELM_SHELL&&point)std_helm_hit(hunter,point,tier_fx,index_fx);'),
 ('if(kind==RISE_IAI_SHELL&&point)','if(point&&(kind==RISE_IAI_SHELL||kind==W_SAKURA_FIRST_SHELL||kind==W_SAKURA_SECOND_SHELL||kind==W_HARVEST_SHELL))std_hit(hunter,point,kind);\n            if(kind==RISE_IAI_SHELL&&point)'),
 ('if(world.move!=W_DOWN&&world.move!=W_LAND)','if(point && world_owns_weapon_hit(attack) && (world.move==W_FORESIGHT||world.move==W_SACRED||world.move==W_SMALL||(world.move==W_SILK&&(world_hit==W_TEMPERED_HIT||world_hit==W_SERENE_HIT))))std_hit(hunter,point,0);\n            if(world.move!=W_DOWN&&world.move!=W_LAND)')])
shutil.copy2(here/'iai_contact.inc',c/'std_iai_contact.inc')
patch('world_adapter.inc',[('/* MOT155 success and failure share the same motion clock. */','std_iai_path(a,frame);')])
patch('world_detector.inc',[
 ('static u32 world_attack_shapes(void *manager)','static void *std_shape_manager;\nstatic u32 world_attack_shapes(void *manager)'),
 ('u32 result=world_original_attack_shapes(manager);','u32 result=world_original_attack_shapes(manager);\n    std_shape_manager=manager;')])
patch('world_follow.inc',[
 ('static void world_follow_clear(void)', '#include "std_iai_contact.inc"\nstatic void world_follow_clear(void)'),
 ('    world_helm_tier=0;', '    std_iai_anchor.live=0;\n    world_helm_tier=0;'),
 ('    u32 result=world_original_monster_query(manager,attack,target);','    u32 result=std_iai_query(manager,attack,target,own);'),
 ('    if(helm){\n        int other=', '    if(helm||world.counter_success||world_counter_seen){\n        int other='),
 ('    if(!helm)bone=world_nearest_bone(target,a);','    int std_hurt=bone;\n    if(!helm)bone=world_nearest_bone(target,a);'),
 ('int hurt=(int16_t)u16(part,0);','int hurt=std_hurt;'),
 ('                    ++segment;', '                    if(!segment&&!std_iai_anchor.live)std_iai_anchor=*next;\n                    ++segment;')])
if not scene:
 patch('std_iai.inc',[
   ('    ++iai_serial;', '    std_iai_anchor.live=0;\n    ++iai_serial;'),
   ('            if (frame>=57) {','            std_iai_center(actor,cast->pose.point);\n            if (frame>=57) {')])
 anchor='    if(!resource || (resource!=travel_efl'
 patch('rise_travel_feedback.inc',[(anchor,'''    if(resource && std_draw(i,g,effect,resource))return;
'''+anchor)])


patch("gu_adapter.c",[("ml_ls_common_stop(a);travel_fx_clear(a);","ml_ls_common_stop(a);if(travel_fx.a==a)travel_fx_clear(a);if(sv.actor==a)sv.actor=0;")])

if version==RELEASE:
 # The retail bank is loaded and released as a unit at quest boundaries.
 if not scene:
  shutil.copy2(here/'quest_bank.inc',c/'std_quest_bank.inc')
 def replace_block(name,begin,end,replacement):
  text=(c/name).read_text(encoding='utf8')
  start=text.index(begin)
  patch(name,[(text[start:text.index(end,start)],replacement)])
 from standard_runtime import install
 install(here,c,patch,replace_block,scene=scene)
 patch('../src/lib.rs',[('#[forge::entry]', '''unsafe extern "C" {fn ml_std_after_update();}
#[unsafe(no_mangle)]
pub extern "C" fn forge_onUpdate(_dt: f32) {
    if BASE.load(Ordering::Relaxed) != 0 {unsafe {ml_std_after_update();}}
}

#[forge::entry]''')])
 if not scene:
  patch('std_effects.inc',[
   ('static void std_tick(void *a){','''void ml_std_after_update(void){
    if(!iai_arc && !std_media && !iai_failed && !sv.actor && !std_core_active){
        /* The input layer sees the selected hunter during the loading
           screen. Queue dependencies on the game thread, before the first
           playable movement update. Do nothing on the title or in town. */
        if(rise_ls_control_mode && std_quest_stage()==2 && world_scroll_actor() && std_can_release()){
            std_core_part(STD_ATTACK);
            std_bank_part(&std_media,&std_media_cursor,"arc/forge/rise_ls_vfx_data",STD_MEDIA_COUNT,0);
        }
        return;
    }
    unsigned stage=std_quest_stage();
    if(stage==2 || stage==1)return;
    /* The return countdown and its live hunter may still use the effects. */
    if(stage!=0 && world_scroll_quest_actor())return;
    sv.actor=0;
    __atomic_store_n(&std_dry_owner,0,__ATOMIC_RELAXED);
    __atomic_store_n(&std_mix_owner,0,__ATOMIC_RELAXED);
    std_release_bank(stage);
}
static void std_tick(void *a){''')])
 shutil.copy2(here/'gait_audio.inc',c/'std_gait_audio.inc')
 patch('rise_item_runtime.inc',[
  ('static Word ls_item_actor;', '''static Word ls_item_actor;
unsigned ml_ls_motion_source_slot(Word,unsigned);
#include "std_gait_audio.inc"'''),
  ('        install_field_slope();', '        std_gait_audio_install();\n        install_field_slope();')])
 # Only the standard build replaces these wrist tracks. Keep the shared inputs intact.
 from left_grips import stage_grips
 stage_grips(sources/'ls-armor-input/rise_silk_hands.h', c/'std_silk_hands.h')
 patch('gu_adapter.c',[
  ('#include "rise_silk_hands.h"', '#include "std_silk_hands.h"'),
  ('selected=grip==link?1:2;*closed=0;', '''selected=(grip==link || (silk && std_left_grip(grip->slot)))?1:2;*closed=0;'''),
  ('if(ground->slot==WORLD_ROUND_SLOT&&frame<70.f){mount=1;selected=1;}',
   '''if((ground->slot==WORLD_ROUND_SLOT&&frame<70.f) ||
               ground->slot==WORLD_SACRED_DIVIDING_LINK_SLOT ||
               ground->slot==LS_FIELD_JUMP || ground->slot==LS_FIELD_SPIRIT_LOW ||
               ground->slot==LS_FIELD_SPIRIT_RED || ground->slot==LS_FIELD_MID_LAND){
                mount=1;selected=1;
            }'''),
  ('if(*closed)mount=1;', '''if(*closed || (role==9 && motion==0x500+WORLD_SACRED_FIRST_SLOT+6))mount=1; /* MOT172 */''')])
 # Dividing Slash -> Spirit Reckoning uses the same buffered 30 degree
 # aim as Foresight -> Spirit Reckoning. Apply once on the incoming bind.
 patch('rise_ground_driver.inc',[
  ('if(r->dest==RISE_ROLL||r->dest==RISE_SHEATHE||state==147||rise_landing_turn(r)){',
   'if(r->dest==RISE_ROLL||r->dest==RISE_SHEATHE||r->dest==RISE_RECKON||state==147||rise_landing_turn(r)){'),
  ('''    case RISE_RECKON:
        return w_silk_native(s,WORLD_RECKONING_ACTION,46,b->heading,0,10);''',
   '''    case RISE_RECKON: {
        WDecision finish=w_silk_native(s,WORLD_RECKONING_ACTION,46,w_rise_aim(&landing_aim,30),0,10);
        finish.preserve_heading=1;
        return finish;
    }''')])
 # MOT350 already supplies the rising slash startup. GU draw-upper 7 would
 # insert another 22 frames of prep116 and briefly switch the blade hand.
 patch('world_scroll_swap.inc',[
  ('''        const unsigned action=source==W_SWAP_UPPER_START?7:(b->gauge>=15?16:17);
        return w_swap_native(s,action,s->heading);''',
   '''        if(source==W_SWAP_UPPER_START){
            WDecision upper=w_swap_native(s,25,s->heading);
            upper.source=W_SWAP_UPPER_START;upper.motion_contract=1;
            upper.slot=37;upper.start=18;upper.blend=8;
            return upper;
        }
        return w_swap_native(s,b->gauge>=15?16:17,s->heading);''')])
 patch('gu_adapter.c',[
  ('if(swap_draw||swap_fade){',
   '''const unsigned evade_attack=from>=0x500+w_clip(W_SWAP_EVADE_FORWARD)->slot&&
            from<=0x500+w_clip(W_SWAP_EVADE_LEFT)->slot&&u16(a,STATE)==16&&
            (to==0x521||to==0x524);
        if(swap_draw||swap_fade||evade_attack){'''),
  ('        if(from_iai&&(to==0x520||to==0x501)){',
   '''        if(swap_attack && to==0x525)
            rise_capture_mount_at_root(a,to,1,start,8.f,1);
        if(from_iai&&(to==0x520||to==0x501)){''')])
 # Action 25 normally uses the spirit combo row. This transition is the
 # ordinary uppercut, so retain its original row for this animation only.
 patch('rise_ground_hits.inc',[
  ('    RiseGroundHit hit=rise_ground_hits[row];',
   '''    if(row==6 && u16(a,ACTION)==25 && (u16(a,MOTION)==0x525 || u16(a,MOTION)==0x56b) &&
       world_thrust_route.actor==a && world_thrust_route.source==W_SWAP_UPPER_START &&
       world_thrust_route.area==byte(a,AREA) && bind_actor==a &&
       world_thrust_route.bind==bind_generation)row=5;
    RiseGroundHit hit=rise_ground_hits[row];''')])
 # Apply only the Water Moon blade multiplier, once when its hit is created.
 patch('world_adapter.inc',[('''        *(uint16_t *)((uptr)a+0x3058)=u16(a,0x30bc);''','''        *(uint16_t *)((uptr)a+0x3058)=u16(a,0x30bc);
    if(world.move==W_SILK && world.source==W_SERENE_STRIKE && e->hit==W_SERENE_HIT){
        /* world.rank is captured before the spirit level drops. Keep GU's common modifiers. */
        unsigned rank=world.rank;
        unsigned rate=rank==3?5:rank==2?3:rank==1?2:1;
        *(uint16_t *)((uptr)a+0x3058)=(uint16_t)(u16(a,0x3058)*rate);
    }''')])
 # Keep the native end pose and the input windows of both opening clips.
 patch('world_adapter.inc',[('''        return 1.0f;
    }
    if(world.move==W_SHEATHE_END)''','''        float hold=world.slot==WORLD_IAI_SHEATHE_FAST_SLOT?63.f:129.f;
        /* rise_ground_driver exits at hold + 142. Stretch only the wait to 4.5 s. */
        return frame>=hold?142.f/(4.5f*60.f):1.f;
    }
    if(world.move==W_SHEATHE_END)''')])
 # hit_success is reset on entry, not on the MOT170 -> MOT172 transition.
 patch('world_follow.inc',[('''        world_original_monster_damage(manager,attack,target,point,v1,v2,part,shape);return;
    }
#if ML_WORLD_STYLE_ENHANCED
    world_helm_id_used=1;''','''        if(world.move==W_SACRED && world.sacred_charge==3 && !world.hit_success &&
           target && point && world_owns_weapon_hit(attack) && world_attack_actor==world.actor &&
           world_hit>=W_SACRED_FIRST_HIT && world_hit<=W_SACRED_THIRD_HIT &&
           local_guild((void *)(uptr)world.actor)){
            void *owner=(void *)(uptr)world.actor;
            unsigned before=word(owner,0x2780);
            world.hit_success=1;
            world_original_gauge_gain(owner,30,0,0);
            log_event("sacred_release_gain",world_hit,world_attack_id,before,word(owner,0x2780));
        }
        world_original_monster_damage(manager,attack,target,point,v1,v2,part,shape);return;
    }
#if ML_WORLD_STYLE_ENHANCED
    world_helm_id_used=1;''')])

patch('world_silk_follow.inc',[('    unsigned segment=0;', '''    if(kind==W_SAKURA_FIRST_SHELL||kind==W_SAKURA_SECOND_SHELL)std_blossom(a,kind);
    unsigned segment=0;''')])

shutil.copy2(here/'follow_clock.inc',c/'std_follow_clock.inc')
patch('world_adapter.inc',[
 ('static void world_timers(void *a)','static void std_follow_reaction(void *);\nstatic void world_timers(void *a)'),
 ('if(keep_gauge)set_real(a,0x3328,decay);','if(keep_gauge)set_real(a,0x3328,decay);\n    if(u16(a,STATE)==64)std_follow_reaction(a);'),
 ('static unsigned world_update(void *a,const MLObservation *b)','#include "std_follow_clock.inc"\nstatic unsigned world_update(void *a,const MLObservation *b)'),
 ('if(o.alive&&o.resources_ready)world_follow_tick(a,dt);','if(o.alive&&o.resources_ready)std_follow_once(a,dt);')])

# Only the staged ordinary plugin uses this post-pass.
shutil.copy2(here/'kick_camera.inc',c/'std_kick_camera.inc')
shutil.copy2(here/'shake.inc',c/'std_shake.inc')
patch('rise_pad.inc',[
 ('static void rise_pad_contact(', 'static void shake_contact(void *,void *,int,unsigned);\nstatic void rise_pad_contact('),
 ('        /* MOT112:', '        shake_contact(actor,attack,hit,slot);\n        /* MOT112:')])
patch('world_adapter.inc',[('    rise_pad_motion_tick(a);','    rise_pad_motion_tick(a);\n    shake_frame(a);')])
patch('world_camera.inc',[
 ('static void world_sacred_camera_update(void *camera)','#include "std_kick_camera.inc"\n#include "std_shake.inc"\nstatic void world_sacred_camera_update(void *camera)'),
 ('if(!world_sacred_camera.actor){world_original_sacred_camera_update(camera);return;}',
  'if(!world_sacred_camera.actor){world_original_sacred_camera_update(camera);std_kick_camera(camera);shake_camera(camera);return;}'),
 ('    world_sacred_camera.scope=0;', '    world_sacred_camera.scope=0;\n    std_kick_camera(camera);shake_camera(camera);')])

if '--veil' in features:
 shutil.copy2(here/'spirit_mix.inc',c/'std_mix.inc')
 patch('gu_adapter.c',[
  ('static void world_scroll_voice_mix(void *voice)', '#include "std_mix.inc"\nstatic void world_scroll_voice_mix(void *voice)'),
  ('if(RISE_LS_COMMON_AUDIO)world_scroll_voice_install();','if(RISE_LS_COMMON_AUDIO)world_scroll_voice_install();else std_mix_install();'),
  ('if(sv.actor==a)sv.actor=0;', 'if(sv.actor==a){sv.actor=0;__atomic_store_n(&std_mix_owner,0,__ATOMIC_RELAXED);}')])
 if not scene:
  patch('std_effects.inc',[
   ('{sv.actor=0;return;}', '''{sv.actor=0;__atomic_store_n(&std_mix_owner,0,__ATOMIC_RELAXED);return;}
    u32 sound_owner=rise_ls_extra_request?(u32)(uptr)a:0;
    __atomic_store_n(&std_mix_owner,sound_owner,__ATOMIC_RELAXED);
    __atomic_store_n(&std_dry_owner,u16(a,STATE)==16&&u16(a,ACTION)==21?sound_owner:0,__ATOMIC_RELAXED);''')])
 patch('world_audio.inc',[('        unsigned playback_request=request;', '''        /* Keep WEL swings on Spirit branches. The debit owns its one EPV cue. */
        if(rise_ls_extra_request&&u16(a,STATE)==16 &&
           (motion==0x568||motion==0x56a||motion==0x56c||motion==0x57f||motion==0x529||
            motion==0x582||motion==0x583||motion==WORLD_RECKONING_MOTION||
            (raw>=0x560&&raw<=0x562)||motion==0x599||motion==0x59b||motion==0x59d||
            action==20||action==21||action==WORLD_DIVIDING_ACTION||
            (action==254&&(world.source==W_DIVIDING_LINK_STILL||world.source==W_DIVIDING_LINK_STEP||
                           world.source==W_SPIRIT_UPPER_DIVIDING||world.source==W_SPIRIT_UPPER_DIVIDING_STEP))||
            w_rise_air_landing(action,motion)) &&
           (bank!=world_rise_audio_request||!((request>=10&&request<=13)||
            request==23||request==27||request==28)))continue;
        unsigned playback_request=request;''')])
 if version!=RELEASE:
  patch('body_sacred.inc',[
  ('if(!close || bind_generation!=e->binding || frame>=140.f){','''int holding=world_bound&&world.actor==(uptr)a&&world.epoch==byte(a,AREA)&&
            world.move==W_SACRED&&u16(a,STATE)==16&&u16(a,MOTION)==0x500+world.slot&&
            (world.source==W_SACRED_CHARGE||world.source==W_SACRED_CHARGE_LOOP||w_sacred_is_step(world.source));
        if(!holding&&(!close || bind_generation!=e->binding || frame>=140.f)){'''),
  ('if(close && !sb_state.close_started', '''if(active && world.source==W_SACRED_CHARGE && fresh){
            unsigned pending=0;
            for(unsigned i=0;i<8;i++)pending|=sb_state.event[i].group==16000&&!sb_state.event[i].stopped;
            if(!pending){
                /* At the first payment the outgoing close can lose its
                   rank one update before the charge binding arrives. */
                for(unsigned i=0;i<8;i++){
                    SacredBodyEvent *e=sb_state.event+i;
                    if(e->group==16000&&e->stopped&&(world_elapsed-e->begin)*60.f-e->stop<=2.f){
                        e->stopped=0;e->binding=bind_generation;pending=1;break;
                    }
                }
                if(!pending)sb_begin(a,16000);
            }
        }
        if(close && !sb_state.close_started''')])

 # Group contiguous EPV tracks once when binding the particle bank.
 if not scene:
  patch('body_sacred.inc',[
   ('static void sacred_body_bind(void *resource)', '''static unsigned sb_group_index(unsigned);
static unsigned sb_first[8],sb_end[8];
static void sacred_body_bind(void *resource)'''),
   ('        for(unsigned age=0;age<t->life;++age){','''        unsigned bin=sb_group_index(t->group);
        if(!sb_end[bin])sb_first[bin]=i;
        sb_end[bin]=i+1;
        for(unsigned age=0;age<t->life;++age){'''),
   ('''    for(unsigned i=0;i<SB_TRACK_COUNT;++i){
        const typeof(*sb_tracks) *t=sb_tracks+i;
        if(t->group!=e->group''','''    unsigned bin=sb_group_index(e->group);
    for(unsigned i=sb_first[bin];i<sb_end[bin];++i){
        const typeof(*sb_tracks) *t=sb_tracks+i;
        if(t->group!=e->group''')])


if '--azure' in features:
 # First charge already has the new blue lock pulse and the white hold.
 if not scene:
  patch('body_sacred.inc',[('if(tier==1)std_first_charge=a;', 'if(tier==1)return;')])
 # Private, staged copy only. Preserve GU steering and the slope solver.
 patch('../../shared-items/field_gait.inc',[
  ('    unsigned source, alias, entry_action, entry_blend;', '''    unsigned source, alias, entry_action, entry_blend;
    bool sheathe_entry;
    bool idle_start;
    float idle_first;'''),
  ('    field_gait.carry_step_actor = 0;\n    request_action(actor, 2, action);',
   '    field_gait.carry_step_actor = 0;\n    field_gait.sheathe_entry = false;\n    request_action(actor, 2, action);'),
  ('    bool skip_start = false;', '    bool skip_start = false, sheathe_stride = false;'),
  ('            mix = field_gait.entry_blend;\n            skip_start = true;',
   '''            mix = field_gait.entry_blend;
            sheathe_stride = field_gait.sheathe_entry;
            skip_start = true;'''),
  ('    Word result = original_movement(actor, b, c, d);\n    if (!field_gait_bound(actor)) return result;', '''    Word result = original_movement(actor, b, c, d);
    if (!field_gait_bound(actor)) return result;
    /* GU may have queued another action while the outgoing clip is still
       visible. Never advance that clip or write its phase into the new action. */
    unsigned phase=FIELD(uint8_t,actor,5);
    if (!phase || (FIELD(uint8_t,actor,DRAWN)&1) || FIELD(uint8_t,actor,PHYSICS_MODE))
        return result;
    unsigned action=FIELD(uint16_t,actor,ACTION_NO);
    if (action==FIELD_STOP_ACTION) {
        /* The native stop waits for a non-looping clip to finish. A stale
           running loop cannot signal completion. Rebuild the idle command table. */
        if (!field_stopping(field_gait.source) || phase!=1) {
            request_action(actor,1,0);
            return result;
        }
    } else if (field_run_loop_bound(actor) &&
               FIELD(uint16_t,actor,STICK_MAGNITUDE)<FIELD_STICK_MIN &&
               ls_gait_input(actor) && FIELD(float,actor,0x2798)<=0.f && FIELD(float,actor,0x24e4)<=0.f) {
        /* The native start delay expired and GU left the loop active on
           neutral. Use its normal stop instead of carrying stale root motion. */
        request_action(actor,2,FIELD_STOP_ACTION);
        return result;
    }'''),
  ('    unsigned alias = private_motion_slot(actor, source);\n    field_gait.actor = actor;', '''    unsigned alias = private_motion_slot(actor, source);
    unsigned old_clip = FIELD(uint16_t, actor, MAIN_MOTION);
    field_gait.idle_start = (field_stopping(previous) ||
        (!previous && (old_clip==1 || old_clip==63 || old_clip==65))) &&
        (action<=FIELD_DASH_ACTION || action==FIELD_LIGHT_WALK_ACTION) &&
        (field_start_family(source)<4 || field_gait_loop(source));
    if (field_gait.idle_start) {
        /* Skip the near-stationary lead-in only for fresh directional starts. */
        if (first==0.f && field_start_family(source)<4) first=5.f;
        /* Native weapon-off cleanup can briefly publish idle. A moving
           sheathe already supplied its own stride phase and blend. */
        if (mix>6 && !sheathe_stride) mix=6;
    }
    field_gait.idle_first=first;
    field_gait.actor = actor;''')])
 patch('rise_item_runtime.inc',[
  ('    ls_native_sheathe_finish(actor,0,4,0,0);','''    /* Sample before the native finish replaces the outgoing root cursor. */
    bool carry_stow=(action==FIELD_RUN_ACTION || action==FIELD_DASH_ACTION) &&
        capture_field_gait_step(actor,64.f,1.f);
    ls_native_sheathe_finish(actor,0,4,0,0);'''),
  ('        enter_field_gait(actor,action,start,blend);','''        enter_field_gait(actor,action,start,blend);
        if(field_gait.entering==actor && (action==FIELD_RUN_ACTION || action==FIELD_DASH_ACTION))
        {
            field_gait.sheathe_entry=true;
            if(carry_stow)field_gait.carry_step_actor=actor;
        }''')])
 patch('gu_adapter.c',[
  ('static unsigned rise_moving_sheathe_bound(void *actor);','''static unsigned rise_moving_sheathe_bound(void *actor);
unsigned ml_ls_stow_bound(u32 actor){
    return rise_moving_sheathe_bound((void *)(uptr)actor);
}''')])
 patch('../../shared-items/field_slope.inc',[
  ('    extern float ml_ls_sacred_evade_scale(Word actor);','''    extern float ml_ls_sacred_evade_scale(Word actor);
    extern unsigned ml_ls_stow_bound(Word actor);
    /* A fresh moving Y bind has no preceding root sample. Feed only the
       horizontal first stride to GU, keeping terrain and collision native. */
    static Word stow_first;
    float stow_frame=FIELD(float,actor,FIELD_DRAW_FRAME);
    if(stow_first==actor && stow_frame!=0.f)stow_first=0;
    if(stow_frame==0.f && stow_first!=actor && is_action(actor,1,3) &&
       !FIELD(uint8_t,actor,PHYSICS_MODE) && FIELD(uint16_t,actor,STICK_MAGNITUDE)>=50 &&
       combat_active(actor) && ml_ls_stow_bound(actor)){
        Word cursor=FIELD(Word,actor,FIELD_ROOT_CURSOR);
        float dt=FIELD(float,actor,0x1c);
        if(cursor && sample_field_track && FIELD(uint8_t,cursor,0)==3 &&
           FIELD(uint8_t,cursor,1)==4 && dt>0.f && dt<=2.f){
            struct FieldTrackValue first=field_sample_track(cursor,0.f);
            struct FieldTrackValue step=field_sample_track(cursor,dt);
            for(unsigned i=0;i<3;i+=2)
                FIELD(float,actor,FIELD_PREVIOUS_ROOT+4*i)=first.axes[i]-.75f*(step.axes[i]-first.axes[i]);
            stow_first=actor;
            if(FIELD(Word,actor,0x4bc)&1u)return apply_starting_root(actor,b,c,d);
            return original_field_root(actor,b,c,d);
        }
    }'''),
  ('    struct FieldTrackBlend start;\n    bool turning = field_start_mix(actor, &start);\n    float side', '''    /* The idle and stop carriers can suppress the first steps. Release only
       the bound start, with the same native root evaluator used for drawn movement. */
    float elapsed=FIELD(float,actor,FIELD_DRAW_FRAME)-field_gait.idle_first;
    if(elapsed>3.05f || (elapsed>=0.f && !(FIELD(Word,actor,0x4bc)&1u)))
        field_gait.idle_start=false;
    bool starting=field_gait.idle_start && elapsed>=0.f && FIELD(uint16_t,actor,STICK_MAGNITUDE)>=FIELD_STICK_MIN &&
        !(FIELD(uint8_t,actor,DRAWN)&1) && combat_active(actor);
    struct FieldTrackBlend start;
    bool turning = field_start_mix(actor, &start);
    float side'''),
  ('        return original_field_root(actor, b, c, d);\n    unsigned end = turning', '''        return starting ? apply_starting_root(actor,b,c,d) : original_field_root(actor,b,c,d);
    unsigned end = turning'''),
  ('    Word result = original_field_root(actor, b, c, d);\n    *cursor = saved;', '''    Word result = starting ? apply_starting_root(actor,b,c,d) : original_field_root(actor,b,c,d);
    *cursor = saved;''')])


if not scene:
 if version==RELEASE:
  # The retail renderer needs the native endpoint update, not per-track coordinate dumps.
  body=(c/'body_iai.inc').read_text(encoding='utf8')
  start=body.index('            uptr proof=stock_body_emit(actor,')
  end=body.index('        e->next=age+1;',start)
  assert body[start:end].count('stock_body_emit(')==1 and 'iai_body_position' in body[start:end]
  # Keep the actual request expression from the selected feature profile.
  emit=body[start:body.index(';',start)+1].replace('uptr proof=','')
  patch('body_iai.inc',[(body[start:end],emit+'\n        }\n')])
  assert 'iai_body_draw_xyz' not in body
if '--release12' in sys.argv:
 import world_iai
 world_iai.apply(patch, legacy_pages=False)
 # Use the authored body lights and shake waveform (both Normal).
 import skill_menu
 skill_menu.apply(patch,c)
 import scroll_tiles, world_mix
 scroll_tiles.install(sources/'ls-armor-input',dest/'shared-items',patch,here/'frost_hud.png')
 world_mix.apply(here,c,patch,replace_block,scene=scene)
 # Let GU act first. Only a still-bound sheathed roll may link or move.
 shutil.copy2(here/'roll_follow.inc',c/'std_roll_follow.inc')
 patch('gu_adapter.c',[
  ('static u32 update(void *a,u32 b,u32 c,u32 d,NativeCall original)',
   '#include "std_roll_follow.inc"\nstatic u32 update(void *a,u32 b,u32 c,u32 d,NativeCall original)'),
  ('    u32 result=original(a,b,c,d);\n    world_dividing_hit_tick(a);',
   '''    u32 result=original(a,b,c,d);
    if(original==original_common1 && o.native_action==6)std_roll_follow(a,&o);
    world_dividing_hit_tick(a);''')])
 patch('gu_adapter.c',[
  ('    world_scroll_request(a,2-world_scroll.blue,from);','''    if(from==SCROLL_FROM_IDLE){
        unsigned raw=u16(a,MOTION);
        log_event("rise_pre_swap_gait",(u16(a,STATE)<<16)|u16(a,ACTION),
            (byte(a,0x2505)<<24)|(byte(a,5)<<16)|u16(a,0x1410),
            (raw<<16)|(raw>=0x500?ml_ls_motion_source_slot((u32)(uptr)a,raw):0),
            word(a,0x2798));
    }
    world_scroll_request(a,2-world_scroll.blue,from);'''),
  ('    MLObservation o=observe(a,1);\n    if(seen_actor', '''    MLObservation o=observe(a,1);
    /* Check before command dispatch, independently of the cached animation alias.
       Only a released stick on a grounded, sheathed locomotion loop qualifies. */
    static struct {unsigned actor,area,bind;float age;} neutral;
    if(u16(a,STATE)!=2 || (o.native_action>2 && o.native_action!=9) ||
       !pad_valid || u16(a,0x1410)>=50 || (byte(a,DRAWN)&1) || byte(a,0x2505) ||
       (word(a,AIR)&0x400) || world.move || (int16_t)u16(a,HP)<=0 ||
       world_scroll_menu_open() || forge_graphics_isMenuOpen()){
        neutral.age=0;
    }else{
        if(neutral.actor!=o.actor || neutral.area!=o.epoch || neutral.bind!=o.bind_generation)
            neutral=(typeof(neutral)){o.actor,o.epoch,o.bind_generation,0};
        if(o.simulation_delta>0.f && o.simulation_delta<=6.f)neutral.age+=o.simulation_delta;
        if(neutral.age>=30.f){
            neutral.age=0;
            unsigned source=ml_ls_motion_source_slot(o.actor,o.motion);
            if(source==315 || source==364 || source==365 || source==366 || source==395){
                log_event("rise_neutral_exit",o.native_action,source,o.phase,word(a,0x2798));
                virtual_request(a,1,0,0);
                --update_depth;
                return 0;
            }
        }
    }
    if(seen_actor''')])
 patch('rise_item_runtime.inc',[
  ('unsigned ml_ls_finish_moving_sheathe(','''unsigned ml_ls_roll_ready(Word actor)
{
    return !(FIELD(uint8_t,actor,DRAWN)&1) && !FIELD(uint8_t,actor,PHYSICS_MODE) &&
        ml_ls_motion_source_slot(actor,FIELD(uint16_t,actor,MAIN_MOTION))==432 &&
        combat_active(actor) && !weapon_commands_suppressed(actor) &&
        !scroll_menu_open() && !forge_graphics_isMenuOpen();
}

void ml_ls_roll_walk(Word actor)
{
    unsigned stick=FIELD(uint16_t,actor,STICK_MAGNITUDE);
    if(stick<FIELD_STICK_MIN)return;
    unsigned action=stick>=FIELD_STICK_RUN?ml_ls_sheathe_run(actor):FIELD_WALK_ACTION;
    request_action(actor,2,action);
}

unsigned ml_ls_finish_moving_sheathe(''')])
 patch('world_adapter.inc',[
  ('    ((void (*)(void *,u32,u32,u32))(main_base+0x2b7240))(a,0,hit->hit,0);',
   '''    /* Carry native Critical Draw through Sacred release. Only the opening
     * HDP row has the signed marker for Punishing Draw / Sheath Control. */
    unsigned draw=(world.move==W_SMALL && e->hit==84) ||
        (world.move==W_BIG && (e->hit==86 || e->hit==87)) ||
        (world.move==W_SACRED && e->hit>=W_SACRED_UNCHARGED_HIT && e->hit<=W_SACRED_THIRD_HIT);
    uint8_t *weapon=(uint8_t *)((uptr)a+DRAWN);
    unsigned mark=draw && !(*weapon&8);
    if(mark)*weapon|=8;
    ((void (*)(void *,u32,u32,u32))(main_base+0x2b7240))(a,0,hit->hit,0);
    if(mark)*weapon&=~8u;
    if(draw || world.move==W_SACRED)log_event("rise_iai_draw_chain",e->hit,u16(a,0x30b0),byte(a,0x3076),byte(a,0x3079));'''),
  ('    world_bound=1;world_bound_action=w_action(world.move);world_bound_actor=(u32)(uptr)a;',
   '''    world_bound=1;world_bound_action=w_action(world.move);world_bound_actor=(u32)(uptr)a;
    /* Check Challenge Sheath once on entry, as GU does on action 1:2. */
    if((world.move==W_SHEATHE || (world.move==W_SACRED && world.source==W_SACRED_CLOSE)) &&
       u16(a,STATE)==16 && u16(a,MOTION)==0x500+world.slot)
        ((void (*)(void *))(main_base+0x2ac990))(a);'''),
  ('        {0x2a309c,','        {0x2ac990,0xe92d4010u,0xe1a04000u},\n        {0x2a309c,')])
 shutil.copy2(here/'hunter_voice.inc',c/'std_hunter_voice.inc')
 replace_block('rise_pad.inc','static void rise_swing_voice(', 'static void rise_pad_motion_tick(',
               '#include "std_hunter_voice.inc"\n\n')
 patch('rise_pad.inc',[
  ('unsigned area,slot,bind,played;', 'unsigned area,slot,bind,played;float previous;'),
  ('track=(typeof(track)){actor,area,slot,rise_audio_generation,0};',
   'track=(typeof(track)){actor,area,slot,rise_audio_generation,0,-1.f};'),
  ('''            if(rise_audio_native_motion==5000u+raw-0x500u&&
               rise_audio_start>rise_pad_motion[slot].frame)track.played=1;''',
   '''            if(rise_audio_native_motion==5000u+raw-0x500u){
                if(rise_audio_start>rise_pad_motion[slot].frame)track.played=1;
                track.previous=rise_audio_start-.01f;
            }'''),
  ('    if(track.played||slot>=', '''    float now=real(actor,FRAME);
    if(now>track.previous){
        hunter_motion_voice(actor,slot,track.previous,now);
        track.previous=now;
    }
    if(track.played||slot>='''),
  ('    rise_swing_voice(actor,slot);\n','')])
 patch('world_adapter.inc',[
  ('if(world.source==W_TEMPERED)rise_pad_play(a,13,PAD_COUNTER);',
   '''if(world.source==W_TEMPERED){
                    rise_pad_play(a,13,PAD_COUNTER);
                    rise_hunter_voice(a,2); /* Valor Spirit I GP, 5131 F36 -> F38 */
                }'''),
  ('if(e->hit==W_KICK_HELM_CONTACT&&!rise_helm_shouted)',
   'if((helm||e->hit==W_KICK_HELM_CONTACT)&&!rise_helm_shouted)'),
  ('if(world.move==W_SILK&&world.source==W_KICK_HELM_RISE)rise_helm_shouted=0;',
   'if(world.move==W_RISE||(world.move==W_SILK&&world.source==W_KICK_HELM_RISE))rise_helm_shouted=0;')])
 # Only the Rise counter owns the F40 body cue and the detached F50 cast.
 # Keep advancing existing tails and shared Spirit effects on other moves.
 if not scene:
  for file in ('std_iai.inc','body_iai.inc'):
   patch(file,[('int big=world_bound && world.move==W_BIG &&','int big=world_bound && world.move==W_BIG && !world.world_iai &&'),
               ('u16(actor,ACTION)==248','u16(actor,ACTION)==w_action(W_BIG)')])
  replace_block('body_iai.inc','        /* Keep both moving filaments.', '        IaiBodyEmitter *e=run->emit+t;', '''        if(run->shared==2){
            /* Two 32-frame arcs (last four keys clear), then a delayed
             * plume using the spare part of track 3. No extra wrist trails. */
            if(t>=5||(t==4&&age>=14)||(t==2&&age>=21))continue;
            if(t==3){
                if(age>=42)continue;
                age+=21;
            }
        }else if(track->entry!=4&&age>=(track->entry==1?24u:track->entry==3?14u:track->entry==5?22u:21u))continue;
#endif
''')
  patch('body_iai.inc',[
   ('if(track->entry==1||t==2){','if(track->entry==1||t==2||(run->shared==2&&t==3)){'),
   ('    if (frame>=125) { run->owner=0;return; }',
    '''    if (frame>=125) { run->owner=0;return; }
    /* Share live matrices only inside this emitter step. Each tail keeps
       its own last valid basis across cancels and motion transitions. */
    const float *joints[2]={0};'''),
   ('        const float *bone=running?world_bone(actor,track->entry==5?8:0):e->basis;',
    '''        unsigned hand=track->entry==5;
        if(running&&!joints[hand])joints[hand]=world_bone(actor,hand?8:0);
        const float *bone=running?joints[hand]:e->basis;''')])
  # Rotate only the downward Sword Dance request, avoiding a second mesh.
  patch('std_iai.inc',[('set_real(request,56,0);','set_real(request,56,uid==0x700a?-90.f:0.f);')])
 import skill_runtime
 skill_runtime.install(here,c,patch)
 import wire_input
 wire_input.apply((lambda name,pairs: None if name=="../src/lib.rs" else patch(name,pairs)) if scene else patch)
 import shared_travel
 shared_travel.install(here,c,patch)
