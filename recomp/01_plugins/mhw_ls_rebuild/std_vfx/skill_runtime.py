"""Install only in the ordinary Recomp build. No changes to shared base inputs."""
import shutil


def install(here,c,patch):
    for name in ('skills','skill_tick','skill_damage','frost_hud'):
        shutil.copy2(here/(name+'.inc'),c/('std_'+name+'.inc'))
    patch('world_wire.inc',[
        ('static void world_wire_tick(','''#include "std_skills.inc"
#include "std_skill_tick.inc"
typedef struct {void *collider;unsigned id,percent;} LsSkillScale;
static LsSkillScale ls_skill_scale;
static void world_wire_tick('''),
        ('        world_harvest.actor=0;', '''        ls_sk=(LsSkills){0};
        world_harvest.actor=0;'''),
        ('    world_wire.sample=sample_sequence;', '''    world_wire.sample=sample_sequence;
    ls_skills_tick(actor,delta);'''),
        ('    const unsigned level=gu_native_mod_settings_v1(WORLD_SETTINGS_READ,WORLD_WIREBUG_WHISPERER,0);',
         """    extern unsigned ml_ls_common_hanging(void *);
    if(world_scroll_menu_open() || ml_ls_common_hanging(actor))return;
    const float wind=ls_wind_rate(&ls_sk);"""),
        ('const float ground_rate=level>=3&&byte(actor,0x2505)==0&&!(word(actor,AIR)&0x400)?1.2f:1.f;',
         'const unsigned grounded=byte(actor,0x2505)==0 && !(word(actor,AIR)&0x400);'),
        ('level>=2&&(world_wire.wirefall_mask&(1u<<i))?1.25f:1.f;',
         'rise_wire_speed(grounded,world_wire.wirefall_mask&(1u<<i));'),
        ('-delta*ground_rate*rate;', '-delta*rate*wind;'),
        ('    return world_wire_consume(actor,count,recast,0);','''    if(!world_wire_consume(actor,count,recast,0))return 0;
    if(ls_sk.actor==actor)ls_wind_start(&ls_sk);
    return 1;''')])
    patch('std_effects.inc',[('    std_release_bank(stage);',
        '    ls_sk=(LsSkills){0};\n    world_wire.actor=world_harvest.actor=0;\n    std_release_bank(stage);')])
    patch('gu_adapter.c',[('ml_ls_common_stop(a);',
        'if(ls_sk.actor==a)ls_sk=(LsSkills){0};\n        if(world_wire.actor==a)world_wire.actor=0;\n        if(world_harvest.actor==a)world_harvest.actor=0;\n        ml_ls_common_stop(a);')])
    patch('world_adapter.inc',[
        ('    float scale=world_original_attack_scale(collider);','''    float scale=world_original_attack_scale(collider);
    if(collider && collider==ls_skill_scale.collider && ls_skill_scale.percent>100 &&
       u16(collider,0x34)==ls_skill_scale.id)scale*=(float)ls_skill_scale.percent/100.f;''')])
    dispatch='world_original_monster_damage(manager,attack,target,point,v1,v2,part,shape);'
    patch('world_follow.inc',[
        ('    void *hunter=(void *)(uptr)world.actor;', '    unsigned skill_shell=0;\n    void *hunter=(void *)(uptr)world.actor;'),
        ('unsigned kind=rise_contact_shell(attack,&tier_fx,&index_fx);','unsigned kind=rise_contact_shell(attack,&tier_fx,&index_fx);skill_shell=kind;'),
        ('static void world_monster_damage(', '#include "std_skill_damage.inc"\nstatic void world_monster_damage('),
        ('            '+dispatch+'\n            if(u16(attack,0x34)==id)',
         '            '+dispatch.replace('world_original_monster_damage(','ls_skill_damage(skill_shell,')+'\n            if(u16(attack,0x34)==id)'),
        ('        '+dispatch+'return;', '        '+dispatch.replace('world_original_monster_damage(','ls_skill_damage(skill_shell,')+'return;')])
    patch('rise_item_runtime.inc',[
        ('void ml_ls_draw_overlay(unsigned visible)', '#include "std_frost_hud.inc"\nvoid ml_ls_draw_overlay(unsigned visible)'),
        ('        draw_scroll_icon(draw,font,view);','''        draw_scroll_icon(draw,font,view);
        extern unsigned ml_ls_skill_hud(unsigned);
        unsigned skill=ml_ls_skill_hud(ls_item_actor);
        if(skill){
            float unit=view->size.y/1080.f;
            float x=view->pos.x+view->size.x*.5f;
            float y=view->pos.y+1046.f*unit;
            unsigned cap=(skill>>8)&255, fill=skill&255, stage=skill>>16;
            if(cap && scroll_texture)ls_draw_frost_hud(draw,view,fill,cap);
            for(unsigned i=0;i<stage;++i){
                float dx=x+(93.f+12.f*i)*unit;
                ImDrawList_AddTriangleFilled(draw,(Vec2){dx,y-10*unit},(Vec2){dx+9*unit,y-5*unit},
                    (Vec2){dx,y},0xff8effad);
            }
        }''')])
