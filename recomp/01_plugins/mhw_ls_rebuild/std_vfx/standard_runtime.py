"""Apply the retail core archive and draw-path changes to the staged GU sources."""
import os
import shutil


def install(here, c, patch, replace_block, scene=False):
    # Opt in to the old overlay only for renderer comparisons.
    gu_moon = os.environ.get('RISE_LS_GU_MOON', '1') != '0'
    if not gu_moon and not scene:
        shutil.copy2(here/'forge_moon.inc', c/'std_forge_moon.inc')
        patch('std_effects.inc', [('#include "std_moves.inc"', '#include "std_forge_moon.inc"\n#define STD_FORGE_MOON 1\n#include "std_moves.inc"'),
                                  ('    sv.orbit.air=0;', '    moon_fx.count=moon_fx.ready=0;\n    sv.orbit.air=0;')])
        patch('rise_item_runtime.inc', [('    if (!ls_item_actor || !visible || !scroll_hud) return;',
            """    extern void ml_moon_draw(Word,void *,float,float,float,float);
        const Viewport *moon_view=igGetMainViewport();
        if(moon_view && moon_view->size.y>=100.f)
            ml_moon_draw(ls_item_actor,igGetForegroundDrawList_Nil(),moon_view->pos.x,moon_view->pos.y,
                         moon_view->size.x,moon_view->size.y);
        if (!ls_item_actor || !visible || !scroll_hud) return;""")])
    if not scene:
        # Only the standard build's own requests. Skip before construction so
        # a declined effect needs no destructor and never alters GU's pool.
        shutil.copy2(here/'fx_budget.inc', c/'std_fx_budget.inc')
        patch('world_adapter.inc', [('#include "world_wire.inc"',
                                     '#include "world_wire.inc"\n#include "std_fx_budget.inc"')])
        label = 'GU Moon Cached Rim' if gu_moon else 'Forge Moon GU Rim'
        patch('../src/lib.rs', [('Rise LS standard installed', f'Rise LS standard installed (FX reserve, {label})')])
        for name, private_uid, decline in (
            ('std_iai.inc', 'uid', 'return 0;'),  # Private PEL, including Harvest Moon
            ('std_effects.inc', '0', 'return 0;'),  # W07 edge
            ('world_simple_fx.inc', '0', 'return 0;'),
            ('world_adapter.inc', '0', 'return;'),  # Sacred Sheathe step dust
            ('rise_travel_feedback.inc', '0', 'return;'),
        ):
            patch(name, [
                ('((void (*)(void *))(main_base+0x40b10))(request);',
                 f'if(!std_fx_begin(request,{private_uid})){decline}'),
                ('put(request,8,2);', ''),
            ])

    # Resolve the ledge motion and its table row together. Only steering
    # and the return to walking also need the direction slot.
    step = 'static const struct LsEvadeStep *rise_evade_step(void *actor,unsigned *direction)'
    patch('gu_adapter.c', [('static unsigned rise_evade_step_slot(void *actor);', step+';')])
    patch('world_adapter.inc', [('rise_evade_step_slot(a)', 'rise_evade_step(a,0)')])
    patch('rise_ls_field_bind.inc', [
        ('static unsigned rise_evade_step_slot(void *actor)', step),
        ('return ls_evade_step_row(slot)?slot:0;', '''if(direction)*direction=slot;
    return ls_evade_step_row(slot);'''),
        ('ls_evade_step_row(rise_evade_step_slot(actor))', 'rise_evade_step(actor,0)'),
        ('unsigned slot=rise_evade_step_slot(actor);\n    if(slot!=', '''unsigned slot;
    const struct LsEvadeStep *row=rise_evade_step(actor,&slot);
    if(!row||slot!='''),
        ('    const struct LsEvadeStep *row=ls_evade_step_row(slot);\n    float frame=', '    float frame='),
        ('unsigned slot=rise_evade_step_slot(actor);\n    if(!slot||', '''unsigned slot;
    const struct LsEvadeStep *row=rise_evade_step(actor,&slot);
    if(!row||'''),
        ('    const struct LsEvadeStep *row=ls_evade_step_row(slot);\n    unsigned back=', '    unsigned back='),
    ])
    if not scene:shutil.copy2(here/'core_bank.inc', c/'std_core_bank.inc')
    replace_block('world_audio.inc', 'static void *world_native_audio_request(',
                  '/* MOT160 EPV', '#include "std_core_bank.inc"\n\n')
    patch('world_audio.inc', [
        ('static void *archive,*request,*owner,*sound_manager;', 'static void *request,*owner,*sound_manager;'),
        ('static void *rise_ls_extra_archive,*rise_ls_extra_request;', 'static void *rise_ls_extra_request;'),
        ('static void *world_rise_audio_archive,*world_rise_audio_request;', 'static void *world_rise_audio_request;'),
        ('static void *world_sacred_sound_archive,*world_sacred_sound_request;', 'static void *world_sacred_sound_request;'),
        ('world_native_audio_request(&archive,"arc/forge/rise_harvest_audio",', 'std_sound_request(STD_FIELD,'),
        ('world_native_audio_request(&rise_ls_extra_archive,\n        "arc/forge/rise_ls_extra",', 'std_sound_request(STD_EXTRA,'),
        ('world_native_audio_request(&world_sacred_sound_archive,\n            "arc/forge/rise_sacred_charge",', 'std_sound_request(STD_CHARGE,'),
        ('world_native_audio_request(&world_rise_audio_archive,\n            "arc/forge/rise_longsword",', 'std_sound_request(STD_ATTACK,'),
        ('        if(!world_rise_audio_request)return;',
         '        if(!world_rise_audio_request && !(std_core_failed&(1u<<STD_ATTACK)))return;'),
        ('            if(!bank){--world_rise_audio.cursor;break;}\n        }\n        unsigned request=cue->first+r%cue->count;',
         '''        }
        /* Don't let a missing EXTRA cue pin the cursor ahead of working
           ATTACK cues. Retry a pending request only near its own key. */
        if(!bank){
            if((std_core_failed&(1u<<STD_EXTRA)) || frame>=cue->frame+2.f ||
               !world_rise_audio_request)continue;
            --world_rise_audio.cursor;
            break;
        }
        unsigned request=cue->first+r%cue->count;'''),
    ])
    if scene:return
    replace_block('world_simple_fx.inc','    if(!world_sfx_archive){','        void *pel=0;', '''    if(world_sfx_ready && !std_slot_owned(world_sfx_manager,world_sfx_handle,
                                           std_landing_pel,std_landing_index))world_sfx_ready=0;
    if(!world_sfx_ready){
        world_sfx_handle=world_sfx_manager=std_landing_pel=0;
        void **objects=std_core_part(STD_LANDING);
        if(!objects)return;
        unsigned n=4;
''')
    patch('world_simple_fx.inc', [
        ('static void *world_sfx_archive,*world_sfx_handle,','static void *world_sfx_handle,'),
        ('''world_sfx_handle=((void *(*)(void *,void *))(main_base+0x3268d8))(manager,pel);
        if(!world_sfx_handle||word(world_sfx_handle,4)>=word(manager,0x5c)){world_sfx_failed=1;return;}''',
         '''world_sfx_handle=std_acquire_pel(manager,pel,&std_landing_index);
        if(!world_sfx_handle){world_sfx_failed=1;return;}
        std_landing_pel=pel;'''),
    ])
    replace_block('rise_travel_feedback.inc','    if(travel_failed || (travel_handle','    void *pel=0;', '''    if(travel_failed || (travel_manager==manager &&
       std_slot_owned(manager,travel_handle,std_wire_pel,std_wire_index)))return;
    travel_handle=travel_manager=std_wire_pel=0;
    if(!manager||*(void **)(main_base+0x188a0d4)!=manager||word(manager,0)!=main_base+0x1731534)return;
    void **objects=std_core_part(STD_WIRE);
    if(!objects)return;
    unsigned count=14;
''')
    patch('rise_travel_feedback.inc', [
        ('static void *travel_archive,*travel_manager,','static void *travel_manager,'),
        ('''travel_handle=((void *(*)(void *,void *))(main_base+0x3268d8))(manager,pel);
    if(!travel_handle||word(travel_handle,4)>=word(manager,0x5c)){travel_failed=1;return;}''',
         '''travel_handle=std_acquire_pel(manager,pel,&std_wire_index);
    if(!travel_handle){travel_failed=1;return;}
    std_wire_pel=pel;'''),
        ('    void *effect=(void *)(uptr)word(g,8);', '''    if(!std_core_active){draw(g,b,c,d);return;}
    void *effect=(void *)(uptr)word(g,8);'''),
    ])
    shutil.copy2(here/'core_exit.inc', c/'std_core_exit.inc')
    patch('gu_adapter.c', [('#include "rise_travel.inc"', '#include "rise_travel.inc"\n#include "std_core_exit.inc"')])
    # Non-line keys now all resolve to the calibrated spbody track. Bind
    # btrail slots once and retain the pointer check in the draw callback.
    replace_block('body_iai.inc','    if (kind==1) {','        void *particle=(void *)(uptr)word(g,0xb0);\n        unsigned off=', '''    const char *name=(const char *)resource+8;
    if(kind==1){
        static unsigned drawn;
        char path[]="effect/lsstd/spbody00_00";
        unsigned pos=sizeof(path)-6;
        unsigned track=10u*(name[pos]-'0')+name[pos+1]-'0';
        if(track>=IAI_BODY_TRACKS || (drawn&(1u<<track)) || !word(g,0xb0))return;
        for(unsigned j=0;j<5;j++)if(j!=2){
            if((unsigned)(name[pos+j]-'0')>9)return;
            path[pos+j]=name[pos+j];
        }
        if(!world_resource_path(name,path))return;
        drawn|=1u<<track;
        log_event("std_aura_draw",track,iai_body_tracks[track].entry,10*(name[pos+3]-'0')+name[pos+4]-'0',0);
        return;
    }
    if(kind!=2)return;
    {
        unsigned pos=sizeof("effect/rise_ls/btrail00")-3;
        unsigned i=10u*(name[pos]-'0')+name[pos+1]-'0';
        if(i>=IAI_BODY_SEGMENTS)return;
        IaiBodyLine *line=iai_body_lines+i;
        if(line->resource!=resource)return;
''')
