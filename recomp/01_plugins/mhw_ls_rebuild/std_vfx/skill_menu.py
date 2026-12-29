"""Shared five-skill page. Applied to the ordinary build after world_iai."""

from pathlib import Path

# (ini, enum, combat bit, Chinese label/help, English label/help).
SHEATHE = (
    ("sacred_quick_sheathe_level", "SACRED_QUICK_SHEATHE_LEVEL", 17,
     "神威居合", "调整神威居合的入鞘与蓄力起手速度。两项都关闭时释放技能位。",
     "Sacred Sheathe", "Adjusts sheathing and charge startup.\\nTurn both off to free the slot."),
    ("special_quick_sheathe_level", "SPECIAL_QUICK_SHEATHE_LEVEL", 19,
     "特殊纳刀", "调整特殊纳刀的入鞘速度。两项都关闭时释放技能位。",
     "Special Sheathe", "Adjusts Special Sheathe speed.\\nTurn both off to free the slot."),
)
SKILLS = (
    ("sacred_evade_extender", "SACRED_EVADE_EXTENDER", 22,
     "神威蓄力回避距离", "增加神威居合蓄力时四向垫步的距离。",
     "Sacred Step Range", "Extends all four steps while charging Sacred Sheathe."),
    ("frostcraft", "FROSTCRAFT", 24,
     "寒气炼成", "纳刀时积蓄寒气。攻击命中时消耗寒气，提高威力。",
     "Frostcraft", "Sheathe to build frost.\\nHits spend frost for extra damage."),
    ("wind_mantle", "WIND_MANTLE", 27,
     "风绕", "发动铁虫丝技后加快翔虫回复。连续命中进一步强化，普通纳刀解除。",
     "Wind Mantle", "Silkbinds speed up Wirebug recovery.\\nLand hits to boost it. Sheathing normally ends it."),
    ("charge_master", "CHARGE_MASTER", 29,
     "蓄力大师", "提升神威居合蓄力斩的属性伤害和异常状态累积值。",
     "Charge Master", "Boosts element and status buildup on charged\\nSacred Sheathe attacks."),
)
SETTINGS = SHEATHE + SKILLS
LIMIT = 3


def apply(patch, c):
    def section(name, begin, end):
        text = (c / name).read_text(encoding="utf8")
        i = text.index(begin)
        return text[i:text.index(end, i)]

    patch("world_settings.h", [
        (section("world_settings.h", "    WORLD_SACRED_QUICK_SHEATHE_LEVEL,", "\n};"),
         "    " + ", ".join("WORLD_" + row[1] for row in SETTINGS) + """,
    WORLD_IAI_MODE, WORLD_SPLIT_DASH_WEAPON, WORLD_SETTING_COUNT,
    WORLD_WIREBUG_WHISPERER=0xff""")
    ])

    rs = "../src/settings.rs"
    edits = [
        ("KEYS: [&str; 16]", "KEYS: [&str; 18]"),
        (section(rs, '    "sacred_quick_sheathe_level"', "\n];"),
         "    " + ", ".join(f'"{row[0]}"' for row in SETTINGS) + ', "world_iai", "split_dash_weapon",'),
        ("const SACRED_LEVEL: usize = 10;", f"""const SACRED_LEVEL: usize = 10;
const SPECIAL_LEVEL: usize = 11;
const SKILL_END: usize = SACRED_LEVEL + {len(SETTINGS)};
const MAX_ACTIVE: usize = {LIMIT};"""),
        ("17, 19, 21, 22, 24, 26];", ", ".join(str(row[2]) for row in SETTINGS) + ", 26, 21];"),
        (section(rs, "fn parse_values(", "pub fn initialize()"), PARSE),
        ("    if next == old {", """    if active_skills(next) > MAX_ACTIVE {
        return false;
    }
    if next == old {"""),
        ("        READ if i < ITEMS.len()", """        // Hidden, read-only Wirebug Whisperer. Never a skill slot.
        READ if i == 0xff => 3,
        READ if i < ITEMS.len()"""),
    ]
    menu = "world_style_menu.c"
    rows = []
    for lang, start, split, iai, hints in (
        ("zh", "神威居合纳刀术", "分开冲刺与气刃键", "大居合机制", "显示按键提示"),
        ("en", "Sacred Sheathe: Quick Sheathe", "Separate Dash and Spirit", "Iai Spirit Slash", "Button Hints"),
    ):
        def marker(label):
            return f'    Setting::new(c"{label}"'

        offset = 3 if lang == "zh" else 5
        split_line = section(rs, marker(split), "\n")
        iai_line = section(rs, marker(iai), "\n")
        items = []
        controls = section(menu, '    {"' + hints + '"', "    {\"神威蓄力回避距离\"" if lang == "zh" else '    {"Sacred Sheathe Evade"')
        rows.append(f"static const struct BookRow common_rows_{lang}[]={{")
        rows.append(
            '    {"纳刀术","分别设置特殊纳刀和神威居合的速度。\\n两项可同时启用，共占一个技能位。",BOOK_SHEATHE_GROUP,4,{"关闭","仅特殊纳刀","仅神威居合","两项开启"}},'
            if lang == "zh" else
            '    {"Quick Sheathe","Set Special and Sacred Sheathe separately.\\nEither or both use one slot.",BOOK_SHEATHE_GROUP,4,{"Off","Special","Sacred","Both"}},')
        levels = []
        for skill in SETTINGS:
            label, help_text = skill[offset:offset + 2]
            title = label
            if skill in SHEATHE:
                title += "纳刀速度" if lang == "zh" and skill == SHEATHE[0] else "速度" if lang == "zh" else " Speed"
            items.append(f'    Setting::new(c"{title}", c"{help_text}", 0, 3, 1, 0),')
            choices = ['"关闭"' if lang == "zh" else '"Off"'] + [f'"{label} Lv{level}"' for level in range(1, 4)]
            levels.append(f'    {{"{label}","{help_text}",WORLD_{skill[1]},4,{{' + ",".join(choices) + "}},")
        edits.append((section(rs, marker(start), "\n];"), "\n".join(items + [iai_line, split_line])))
        link = ('    {"太刀技能","两书共用。五项技能中最多开启三项。\\n选择等级可预览效果，按 A 保存。",0,0,{0}},'
                if lang == "zh" else
                '    {"LS Skills","Equip up to three skills on both scrolls.\\nPreview a level and press A to save.",0,0,{0}},')
        rows += levels[2:] + [controls.rstrip(), section(menu, '    {"' + iai + '"', "\n};"),
                              link, levels[1], levels[0], "};"]
    patch(rs, edits)
    details = Path(__file__).with_name("skill_details.inc").read_text(encoding="utf8")
    patch(menu, [
        ('"太刀共用设置","设置纳刀速度、翔虫使、回避距离及操作。"',
         '"太刀设置","设置两书共用的操作、按键提示、\\n大居合机制和太刀技能。"'),
        ("Set sheathing, Wirebugs, evasion and controls.", "Set controls, button hints, Iai mode\\nand skills for both scrolls."),
        ('"Shared Settings"', '"LS Settings"'),
        (section(menu, "static const struct BookRow common_rows_zh", "#define common_rows"), "\n".join(rows) + "\n"),
        (section(menu, '    {"Special Sheathe Speed", LS_LEVELS}', '    {"Button Hints",'),
         '    {"Quick Sheathe", {"Off","Special","Sacred","Both"}},\n' +
         "".join(f'    {{"{skill[5]}", LS_LEVELS}},\n' for skill in SKILLS)),
        ('    {"Sacred Step Range", LS_LEVELS},\n    {"Wirebug Whisperer", LS_LEVELS},\n', ''),
        ('    {"Iai Spirit Slash", {"Rise","World"}},', """    {"Iai Spirit Slash", {"Rise","World"}},
    {"LS Skills", {0}},
    {"Special Sheathe", LS_LEVELS},
    {"Sacred Sheathe", LS_LEVELS},"""),
        ("BOOK_PAGE, BOOK_COMMON, BOOK_PICKER", "BOOK_PAGE, BOOK_COMMON, BOOK_SKILLS, BOOK_SHEATHE, BOOK_PICKER"),
        ("BOOK_HINTS_SETTING=WORLD_SETTING_COUNT", "BOOK_HINTS_SETTING=WORLD_SETTING_COUNT, BOOK_SHEATHE_GROUP"),
        ("static unsigned editing_settings,", f"""enum {{ SKILL_ROWS={1+len(SKILLS)}, SKILL_LIMIT={LIMIT}, SHEATHE_FIRST=COMMON_ROW_COUNT-2,
       SETUP_ROWS=SHEATHE_FIRST-SKILL_ROWS, SKILL_LINK=SETUP_ROWS-1,
       NODE_CAP=sizeof(settings_nodes)/sizeof(settings_nodes[0]) }};
_Static_assert(SKILL_ROWS<=NODE_CAP && SETUP_ROWS<=NODE_CAP && BOOK_ROW_COUNT<=NODE_CAP,"Equipment box overflow");
static unsigned common_start(unsigned view)
{{
    return view==BOOK_COMMON?SKILL_ROWS:view==BOOK_SHEATHE?SHEATHE_FIRST:0;
}}
static unsigned editing_settings,"""),
        ("view==BOOK_COMMON?common_rows+row:book_rows+row", "view==BOOK_PAGE?book_rows+row:common_rows+common_start(view)+row"),
        ("view==BOOK_COMMON?COMMON_ROW_COUNT:BOOK_ROW_COUNT",
         "view==BOOK_PAGE?BOOK_ROW_COUNT:view==BOOK_COMMON?SETUP_ROWS:view==BOOK_SKILLS?SKILL_ROWS:2"),
        ("    if(index==BOOK_HINTS_SETTING)", """    if(!setting->count)return 0;
    if(index==BOOK_SHEATHE_GROUP){
        unsigned special=gu_native_mod_settings_v1(WORLD_SETTINGS_READ,WORLD_SPECIAL_QUICK_SHEATHE_LEVEL,0);
        unsigned sacred=gu_native_mod_settings_v1(WORLD_SETTINGS_READ,WORLD_SACRED_QUICK_SHEATHE_LEVEL,0);
        return (special!=0)+2*(sacred!=0);
    }
    if(index==BOOK_HINTS_SETTING)"""),
        ("view==BOOK_COMMON?0:edit_book", "view==BOOK_PAGE?edit_book:0"),
        ("const char *ml_ls_book_label(", details + "\nconst char *ml_ls_book_label("),
        ("set_text(down,3,2,skill->help);", "set_text(down,3,2,skill_detail(skill,value));"),
        ("(editing_settings==BOOK_PAGE || editing_settings==BOOK_COMMON)", "(editing_settings && editing_settings!=BOOK_PICKER)"),
        ("view==BOOK_COMMON?common_summary_en:book_summary_en", "view==BOOK_PAGE?book_summary_en:common_summary_en+common_start(view)"),
        (section(menu, "    const char *heading=view==BOOK_COMMON", "    for(unsigned i=0;i<count;++i)"),
         """    const char *heading=picker?picker->title:view==BOOK_SKILLS?skill_heading():
        view==BOOK_SHEATHE?common_rows[0].title:view==BOOK_COMMON?book_rows[BOOK_COMMON_ROW].title:book_names[edit_book];
    set_text(menu,5,3,heading);
"""),
        ("picker?picker->choices[i]:(summary?summary[i].title:setting->title)",
         """picker?picker->choices[i]:
            view==BOOK_COMMON && i==SKILL_LINK?skill_heading():(summary?summary[i].title:setting->title)"""),
        ("set_text(menu,settings_nodes[i],3,summary?summary[i].choices[choice]:setting->choices[choice]);",
         """const char *value=summary?summary[i].choices[choice]:setting->choices[choice];
                if(!english && setting->first_setting==WORLD_SACRED_EVADE_EXTENDER){
                    static const char *const levels[]={"关闭","Lv1","Lv2","Lv3"};
                    value=levels[choice];
                }
                set_text(menu,settings_nodes[i],3,value);"""),
        ("X 共用设置", "X 太刀设置"),
        ('view==BOOK_COMMON?LS_TEXT("A 选择  B 返回","A Select   B Back"):LS_TEXT("A 确定  B 返回","A Confirm   B Back")',
         '''!picker?LS_TEXT("A 选择  B 返回","A Select   B Back"):
        skill_full(picker_parent,pick_row)?full_hint():LS_TEXT("A 确定  B 返回","A Confirm   B Back")'''),
        ("        else if(editing_settings==BOOK_COMMON)show_settings_page", """        else if(editing_settings==BOOK_SHEATHE)show_settings_page(box,BOOK_SKILLS,0);
        else if(editing_settings==BOOK_SKILLS)show_settings_page(box,BOOK_COMMON,SKILL_LINK);
        else if(editing_settings==BOOK_COMMON)show_settings_page"""),
        ("            picker_parent=editing_settings;", """            if(editing_settings==BOOK_COMMON && row==SKILL_LINK){
                show_settings_page(box,BOOK_SKILLS,0);
                native(0x54f260,0,1,0,0);
                return;
            }
            if(editing_settings==BOOK_SKILLS && row==0){
                show_settings_page(box,BOOK_SHEATHE,0);
                native(0x54f260,0,1,0,0);
                return;
            }
            picker_parent=editing_settings;"""),
        ("                unsigned index=setting->first_setting+(picker_parent==BOOK_COMMON?0:edit_book);",
         """                if(row && skill_full(picker_parent,pick_row)){
                    native(0x54f260,0,3,0,0);
                    set_text(word(box,8),3,2,full_hint());
                    return;
                }
                unsigned index=setting->first_setting+(picker_parent==BOOK_PAGE?edit_book:0);"""),
    ])


PARSE = '''fn sheathe_slot(values: u32) -> usize {
    usize::from(value_at(values, SACRED_LEVEL) != 0 || value_at(values, SPECIAL_LEVEL) != 0)
}

fn active_skills(values: u32) -> usize {
    sheathe_slot(values) + (SPECIAL_LEVEL+1..SKILL_END).filter(|&i| value_at(values, i) != 0).count()
}

fn parse_values(text: &str) -> u32 {
    let mut values = DEFAULT;
    let (mut quick, mut sacred, mut special, mut legacy) = (None, None, None, None);
    for line in text.lines() {
        let Some((key, value)) = line.split_once('=') else { continue };
        let Ok(value) = value.trim().parse::<u32>() else { continue };
        match key.trim() {
            "quick_sheathe_level" if value <= 3 => quick = Some(value),
            "special_quick_sheathe_level" if value <= 3 => special = Some(value),
            "sacred_quick_sheathe_level" if value <= 3 => sacred = Some(value),
            "sacred_quick_sheathe3" if value <= 1 => legacy = Some(value * 3),
            key => {
                let Some(i) = KEYS.iter().position(|name| *name == key) else { continue };
                if value <= ITEMS[i].max as u32 {
                    values = replace_value(values, i, value);
                }
            }
        }
    }
    // Preserve both speeds. A single shared level only fills missing keys.
    if let Some(level) = sacred.or(legacy).or(quick) {
        values = replace_value(values, SACRED_LEVEL, level);
    }
    if let Some(level) = special.or(quick) {
        values = replace_value(values, SPECIAL_LEVEL, level);
    }
    // Hand-edited over-limit files keep the first three in menu order.
    let mut used = sheathe_slot(values);
    for i in SPECIAL_LEVEL+1..SKILL_END {
        if value_at(values, i) != 0 {
            used += 1;
            if used > MAX_ACTIVE { values = replace_value(values, i, 0); }
        }
    }
    values
}

'''
