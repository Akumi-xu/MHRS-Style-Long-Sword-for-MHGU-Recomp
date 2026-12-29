"""Install the optional SDK adapter into the private Runtime build only."""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent


def install(c):
    for name in ('sdk_registry.inc', 'sdk_menu.inc', 'sdk_tick.inc', 'sdk_save.inc'):
        shutil.copyfile(HERE / name, c / name)

    def edit(name, changes):
        path = c / name
        src = path.read_text(encoding='utf8')
        marker = '/* LS SDK menu v4 */\n'
        if src.startswith(marker):
            return
        for start, end, replacement in changes:
            if src.count(start) != 1 or (end and src.count(end) != 1):
                raise ValueError(('Review staged LS source', name, start, end))
            first = src.index(start)
            last = src.index(end, first + len(start)) if end else first + len(start)
            src = src[:first] + replacement + src[last:]
        path.write_text(marker + src, encoding='utf8', newline='\n')

    edit('world_art_books.inc', [
        # Preserve the downstream SP observers even for empty Arts slots.
        ('return rise_art_id(eq,slot)?art_native_sp(eq,slot):0;', None,
         'unsigned sp=art_native_sp(eq,slot);\n'
         '    return sp && rise_art_id(eq,slot)?sp:0;'),
        ('static unsigned world_art_hooks(unsigned install)', None,
         'static int ls_mixed_entry(unsigned,const uint32_t *,const uint32_t *);\n'
         'static unsigned world_art_hooks(unsigned install)'),
        ('if(!world_shared_handler(hooks[i].offset,entry,(const u32 *)(uptr)entry[1]))return 0;', None,
         'const u32 *handler=(const u32 *)(uptr)entry[1];\n'
         '        if(!world_shared_handler(hooks[i].offset,entry,handler) &&\n'
         '           !ls_mixed_entry(hooks[i].offset,entry,handler))return 0;'),
    ])
    edit('world_style_save.c', [
        ('/* Read the optional public StyleRegistryV3', 'static Box current_box(void)',
         '#include "sdk_registry.inc"\n\n'),
        ('unsigned world_style_selected(void)', 'unsigned world_style_set_selected(unsigned slot)',
         '#include "sdk_save.inc"\n\n'),
        ('record[NATIVE_STYLE] == 0 && world_style_selected()', None,
         'record[NATIVE_STYLE] == 0 && ls_hunter() && world_style_selected()'),
        ('if (applies) world_style_select(', None,
         'if (applies && ls_hunter()) world_style_select('),
        # Another handler may already have moved its tag on return.
        ('    uintptr_t result = original_swap(box,cat,left,right);', '    return result;\n}\n\nstatic uintptr_t reset_box',
         '    unsigned tracked = box && box == current_box() && !cat && left < SET_COUNT && right < SET_COUNT;\n'
         '    unsigned l = tracked && row(box,left)[SET_TAG] == WORLD_SET;\n'
         '    unsigned r = tracked && row(box,right)[SET_TAG] == WORLD_SET;\n'
         '    uintptr_t result = original_swap(box,cat,left,right);\n'
         '    if (l || r) {\n'
         '        mark_set(row(box,left),r);\n'
         '        mark_set(row(box,right),l);\n'
         '    }\n'),
    ])
    edit('world_style_menu.c', [
        # Compact both setup lists and the English summary together. The
        # template derives the skill link and the two sheathe rows from them.
        ('设置两书共用的操作、按键提示、\\n大居合机制和太刀技能。', None,
         '设置两书共用的按键提示、\\n冲刺与气刃键和太刀技能。'),
        ('Set controls, button hints, Iai mode\\nand skills for both scrolls.', None,
         'Set controls, button hints and skills\\nfor both scrolls.'),
        ('    {"大居合机制",', '    {"太刀技能",', ''),
        ('    {"Iai Spirit Slash","World uses', '    {"LS Skills","Equip', ''),
        ('    {"Iai Spirit Slash", {"Rise","World"}},\n', None, ''),
        ('#define WORLD_NODE (0x4e + rise_row - 6)', None, ''),
        ('static void label_current(Word menu)', 'static Word description(Word down,',
         '#include "sdk_menu.inc"\n'),
        ('static void extend_list(Word box, unsigned restore_selection)',
         '#if ML_WORLD_STYLE_ENHANCED\nvoid ml_ls_restore_style_rows', ''),
        ('/* SDK configures its rows', '        box_controller = box;',
         'unsigned total=*(uint16_t *)(box+32);\n'
         '        if(!ls_appendable(total) || word(menu,100)!=7)return result;\n'
         '        rise_row=total;\n'),
        ('art_panel(menu,rise_row==7 || *byte_at(box,25)==WORLD_ROW);', None,
         'art_panel(menu,rise_row>=7 || ls_row(box)==WORLD_ROW);'),
        ('    *byte_at(box,25)=WORLD_ROW;\n    extend_list(box,0);', None,
         '    extend_list(box,1);'),
        ('static Word box_tick(Word box,', 'static Word status_large(Word ui,',
         '#include "sdk_tick.inc"\n'),
    ])
