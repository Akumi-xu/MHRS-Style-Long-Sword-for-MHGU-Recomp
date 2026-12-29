def apply(patch, *, legacy_pages=True):
    """Optional Iceborne Iai Spirit Slash for the ordinary Rise build only."""
    patch('../src/settings.rs', [
        ('KEYS: [&str; 15]', 'KEYS: [&str; 16]'),
        ('"wirebug_whisperer",','"wirebug_whisperer", "world_iai",'),
        ('21, 22, 24];','21, 22, 24, 26];'),
        ('];\nstatic ITEMS_EN:', '''    Setting::new(c"大居合机制", c"关闭为崛起。开启后反击增伤保刃，失败降一刃。", 0, 1, 1, BOOL),
];
static ITEMS_EN:'''),
        ('Wirebugs are permanent.", 0, 3, 1, 0),','''Wirebugs are permanent.", 0, 3, 1, 0),
    Setting::new(c"Iai Spirit Slash", c"Off: Rise. On: stronger World counters, lose one level on failure.", 0, 1, 1, BOOL),''')])
    patch('world_settings.h',[('WORLD_WIREBUG_WHISPERER, WORLD_SETTING_COUNT',
                              'WORLD_WIREBUG_WHISPERER, WORLD_IAI_MODE, WORLD_SETTING_COUNT')])
    patch('world_style_menu.c',[
        ('"翔虫使 Lv3"}},','''"翔虫使 Lv3"}},
    {"大居合机制","世界模式按起手刃色计算伤害。反击成功保刃，失败或空挥降一刃。",WORLD_IAI_MODE,2,{"崛起","世界"}},'''),
        ('"Wirebug Whisperer Lv3"}},','''"Wirebug Whisperer Lv3"}},
    {"Iai Spirit Slash","World uses the starting spirit level.\\nKeep it on a counter. Lose one on failure.",WORLD_IAI_MODE,2,{"Rise","World"}},'''),
        ('{"Wirebug Whisperer", LS_LEVELS},','''{"Wirebug Whisperer", LS_LEVELS},
    {"Iai Spirit Slash", {"Rise","World"}},''')])
    if legacy_pages:
        _legacy_pages(patch)
    patch('world_core.h',[('unsigned iai_counter_hit,','unsigned world_iai,iai_counter_hit,')])
    patch('world_core.c',[
        ('s->iai_counter_hit=0;', 's->world_iai=s->iai_counter_hit=0;'),
        ('s->move=move;s->rank=o->rank;', '''s->world_iai=move==W_BIG ? ((o->setting_changes>>26)&1) : 0;
    s->move=move;s->rank=o->rank;'''),
        ('#if !ML_WORLD_STYLE_ENHANCED\n    /* Native cIaigiriH', '    /* Native cIaigiriH'),
        ('if(s->move==W_BIG&&!s->rank_paid&&!s->counter_success&&s->rank)d.rank_delta=-1;\n#endif',
         '''if(s->move==W_BIG&&!s->rank_paid){
        if(s->world_iai){if(!s->counter_success&&s->rank)d.rank_delta=-1;}
        /* A native interrupt can exit after the hit callback, before w_step. */
        else if(s->iai_counter_hit&&s->rank<3)d.rank_delta=1;
    }'''),
        ('if(s->move==W_BIG&&s->iai_counter_hit', 'if(!s->world_iai&&s->move==W_BIG&&s->iai_counter_hit'),
        ('#if !ML_WORLD_STYLE_ENHANCED\n        if(s->move==W_BIG&&frame>=37', '        if(s->world_iai&&s->move==W_BIG&&frame>=37'),
        ('#endif\n        if(s->move==W_LAND&&s->helm_cost_pending','        if(s->move==W_LAND&&s->helm_cost_pending')])
    patch('world_silk_follow.inc',[('if(type==HARVEST_IAI&&!world.rank_paid','if(type==HARVEST_IAI&&!world.world_iai&&!world.rank_paid')])
    patch('rise_ground_hits.inc',[('if(rank>=1 && rank<=3)scaled=', '''if(world.move==W_BIG && world.world_iai && world.rank<=3){
        /* Rise row 101 is the accepted counter. Colourless Iai has no shell. */
        static const unsigned char normal[]={32,19,31,39},counter[]={100,28,31,39},pct[]={100,105,110,120};
        hit.power=(row==101?counter:normal)[world.rank];
        scaled=hit.power*pct[world.rank]/100;
        log_event("world_iai_blade",world.rank,hit.power,scaled,world.counter_success);
    }else if(rank>=1 && rank<=3)scaled=''')])
    patch('world_follow.inc',[
        ('if(!helm && (world.counter_success||world_counter_seen)){','if(!helm && !world.world_iai && (world.counter_success||world_counter_seen)){'),
        ('if(job->kind==2||job->kind==3){\n                /* Original delayed','if(!world.world_iai && (job->kind==2||job->kind==3)){\n                /* Original delayed'),
        ('if(job->kind==RISE_IAI_SHELL)shape=10;', '''/* Row 110 is repurposed for Rise's 17-MV slash. Use the intact
     * World yellow shell as the template for the white follow-up. */
    if(job->kind==2||job->kind==3){
        if(job->tier==1)hit=111;
    }
    if(job->kind==RISE_IAI_SHELL)shape=10;'''),
        ('float active=30.f;', '''float active=30.f;
    if(job->kind==2||job->kind==3){
        static const uint16_t normal[]={0,55,72,86},counter[]={0,80,84,86};
        unsigned power=(job->kind==3?counter:normal)[job->tier];
        *(uint16_t *)((uptr)collider+0x38)=power;
        *(uint16_t *)((uptr)collider+0x9c)=power;
        log_event("world_iai_follow",job->tier,power,job->kind,hit);
    }''')])


def _legacy_pages(patch):
    # The native equipment box only has six label/value nodes.
    patch('world_style_menu.c',[
        ('static unsigned editing_settings,', '''enum { COMMON_SPLIT=4, NODE_CAP=sizeof(settings_nodes)/sizeof(settings_nodes[0]) };
_Static_assert(COMMON_SPLIT<=NODE_CAP && COMMON_ROW_COUNT-COMMON_SPLIT<=NODE_CAP && BOOK_ROW_COUNT<=NODE_CAP,"Equipment box overflow");
static unsigned common_offset;
static unsigned editing_settings,'''),
        ('?common_rows+row:', '?common_rows+common_offset+row:'),
        ('?COMMON_ROW_COUNT:BOOK_ROW_COUNT;', '?(common_offset?COMMON_ROW_COUNT-COMMON_SPLIT:COMMON_SPLIT):BOOK_ROW_COUNT;'),
        ('?common_summary_en:book_summary_en;', '?common_summary_en+common_offset:book_summary_en;'),
        ('?LS_TEXT("太刀共用设置","Long Sword Settings"):book_names', '''?(common_offset?LS_TEXT("太刀共用设置 2/2","Long Sword Settings 2/2"):LS_TEXT("太刀共用设置 1/2","Long Sword Settings 1/2")):book_names'''),
        ('view==BOOK_COMMON?LS_TEXT("A 选择  B 返回","A Select   B Back")','view==BOOK_COMMON?LS_TEXT("L/R 翻页  A 选择  B 返回","L/R Page   A Select   B Back")'),
        ('        show_settings_page(box,BOOK_COMMON,0);','''        common_offset=0;
        show_settings_page(box,BOOK_COMMON,0);
        native(0x54f260,0,1,0,0);
    }else if(editing_settings==BOOK_COMMON && (pressed&(MENU_L|MENU_R))){
        common_offset=common_offset?0:COMMON_SPLIT;
        clear_values(word(box,4));
        show_settings_page(box,BOOK_COMMON,0);''')])
