"""Bind the Long Sword effect pass to the *private staging tree* only."""
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
MARK='/* LS-EPV26 */'

def blade_skin(run):
    # Private adaptation of the common helper. The common header remains
    # unmodified. A new shared vertex layout must be reviewed explicitly.
    ref=HERE.parents[2]/'06_tools/re_efx/weapon_rim.h'
    text=ref.read_text(encoding='utf8')
    def adjust(old,new):
        nonlocal text
        if text.count(old)!=1:raise ValueError(('LS rim ABI changed',old))
        text=text.replace(old,new)
    adjust('#include "scene.h"','#include "re_efx/scene.h"')
    adjust('unsigned n,i;','unsigned n,i; bool need_backface;')
    adjust('            ReVec cam=re_vec(re_dot(normal,view->x),re_dot(normal,view->y),re_dot(normal,view->z));\n','')
    adjust('''            re_rim_oct(cam,v.uv);
            if(s->capability!=1){''','''            if(gain>0.f){
                ReVec cam=re_vec(re_dot(normal,view->x),re_dot(normal,view->y),re_dot(normal,view->z));
                re_rim_oct(cam,v.uv);
            }
            if(s->capability!=1||s->need_backface){''')
    adjust('float strength=re_unit(gain*powf(re_unit(1-fabsf(cosine)),power));',
           'float strength=gain>0.f&&s->capability!=1?re_unit(gain*powf(re_unit(1-fabsf(cosine)),power)):0.f;')
    (run/'ls_weapon_rim.h').write_text(text,encoding='utf8',newline='\n')

def install(c,run,fast,prepared=False):
    if c.resolve()!=run/'build/plugin/c' or not (run/'.mhgu-task').is_file():
        raise ValueError(c)
    blade_skin(run)
    # Reuse only this task's derived data. The source package can instead
    # provide the versioned tables baked locally by its owner.
    outputs=('ls_scene_keys.h','ls_scene_data.h','longsword.rgba')
    if prepared:
        # A library-only build is offline. The atlas stays in the local
        # installation payload, not in the editable source archive.
        for f in outputs[:2]:
            shutil.copyfile(run/'build/scene'/f,run/f)
    elif not fast or not all((run/f).is_file() for f in outputs) or min(
            (run/f).stat().st_mtime_ns for f in outputs)<max(
            (HERE/f).stat().st_mtime_ns for f in ('scene_bake.py','scene_source.py','scene_models.py','scene_clips.py','scene_gla.py')):
        from scene_bake import prepare
        prepare(run)
    for f in ('scene_packet.h','scene_guest.inc','scene_moves.inc','scene_paid.inc','scene_audio.inc','scene_travel.inc'):
        shutil.copyfile(HERE/f,c/f)
    shutil.copyfile(run/'ls_scene_keys.h',c/'ls_scene_keys.h')
    if (HERE/'scene_actor.inc').is_file():
        # The ordinary skill generator resets these two game fields at the
        # quest boundary. Reapply that insertion to an incremental actor.
        text=(HERE/'scene_actor.inc').read_text(encoding='utf8')
        end='    std_release_bank(stage);'
        assert text.count(end)==1
        text=text.replace(end,'    ls_sk=(LsSkills){0};\n    world_wire.actor=world_harvest.actor=0;\n'+end)
        (c/'std_effects.inc').write_text(text,encoding='utf8')
    # Incremental builds start with the same effect-free generated view, including
    # flow.py's marker and mixed-hook guards. Do not chain transformations.
    original=run/'ls-scene-base'
    original.mkdir(exist_ok=True)
    def patch(file,*changes):
        dest=c/file
        text=dest.read_text(encoding='utf8')
        pristine=original/file
        if text.endswith(MARK+'\n'):
            text=pristine.read_text(encoding='utf8')
        else:pristine.write_text(text,encoding='utf8')
        for old,new in changes:
            n=text.count(old)
            expected=2 if old=='std_kick_camera(camera);shake_camera(camera);' else 1
            if n!=expected:raise ValueError((file,old,n))
            text=text.replace(old,new)
        dest.write_text(text+'\n'+MARK+'\n',encoding='utf8')

    # The ordinary build has no PEL or particle draw detours. World
    # motion and audio in the ordinary menu still use the same adapters.
    patch('world_camera.inc',
          ('static void world_sacred_camera_update(void *camera)',
           'static void ls_camera(void *);\nstatic void world_sacred_camera_update(void *camera)'),
          ('std_kick_camera(camera);shake_camera(camera);','std_kick_camera(camera);shake_camera(camera);ls_camera(camera);'))
    patch('world_adapter.inc',
          ('#include "world_simple_fx.inc"\n',''),
          ('world_fx_begin(a);std_begin(a);','std_iai_anchor.live=0;'),
          ('world_fx_tick(a);std_tick(a);','std_tick(a);'),
          ('            sacred_body_paid(a,world.sacred_charge);',''),
          ('        if(sv.actor==a){sv.page=world.swap_page;sv.aiki=automatic?15:0;}',''))
    patch('mix_audio.inc',
          ('    std_helm_hit(a,point,tier,index);','    (void)tier;(void)index;'))
    patch('gu_adapter.c',
          ('    if(!travel_fx_install()){restore();return 0;}','    if(!ls_install_w07()){restore();return 0;}'))
    patch('rise_travel.inc',
          ('    travel_load();',''),
          ('#include "rise_travel_feedback.inc"','#include "scene_travel.inc"'))
    patch('world_audio.inc',('#include "std_core_bank.inc"','#include "scene_audio.inc"'))
