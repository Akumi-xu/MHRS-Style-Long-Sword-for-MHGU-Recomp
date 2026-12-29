/* GU box: saved levels in the overview, highlighted level in the picker.
 * Only the two independent Quick Sheathe settings share an active slot. */
static unsigned active_skills(void)
{
    unsigned n=0;
    for(unsigned i=0;i<SKILL_ROWS;++i)n+=selected_choice(BOOK_SKILLS,i)!=0;
    return n;
}

static unsigned skill_full(unsigned parent,unsigned row)
{
    if(parent==BOOK_SHEATHE)row=0;
    else if(parent!=BOOK_SKILLS)return 0;
    return !selected_choice(BOOK_SKILLS,row) && active_skills()>=SKILL_LIMIT;
}

static const char *full_hint(void)
{
    return LS_TEXT("已选满 3 项，请先关闭一项。","3 skills active. Turn one off first.");
}

static const char *skill_heading(void)
{
    static const char *const titles[2][SKILL_LIMIT+1]={
        {"太刀技能 0/3","太刀技能 1/3","太刀技能 2/3","太刀技能 3/3"},
        {"LS Skills 0/3","LS Skills 1/3","LS Skills 2/3","LS Skills 3/3"}
    };
    unsigned n=active_skills();
    return titles[!!ml_ls_use_english()][n>SKILL_LIMIT?SKILL_LIMIT:n];
}

static const char *skill_detail(const struct BookRow *skill,unsigned level)
{
    static const char *const effects[2][WORLD_CHARGE_MASTER-WORLD_SACRED_QUICK_SHEATHE_LEVEL+1][3]={
        {
            {"神威居合入鞘后段速度提高 50%。\n蓄力起手速度提高 10%。",
             "神威居合入鞘后段速度提高 125%。\n蓄力起手速度提高 20%。",
             "神威居合入鞘后段速度提高 200%。\n蓄力起手速度提高 40%。"},
            {"特殊纳刀入鞘速度提高 10%。\n不影响神威居合。",
             "特殊纳刀入鞘速度提高 20%。\n不影响神威居合。",
             "特殊纳刀使用最快的专用入鞘动作。\n不影响神威居合。"},
            {"神威居合蓄力时，四向垫步距离增加 50%。",
             "神威居合蓄力时，四向垫步距离增加 75%。",
             "神威居合蓄力时，四向垫步距离增加 100%。"},
            {"纳刀积蓄寒气，命中时消耗。上限 45。\n寒气达到 15，物理和属性伤害提高 5%。",
             "纳刀积蓄寒气，命中时消耗。上限 80。\n寒气达到 15、45 时，物理和属性伤害\n分别提高 5%、20%。",
             "纳刀积蓄寒气，命中时消耗。上限 100。\n寒气达到 15、45、80 时，物理和属性伤害\n分别提高 5%、20%、30%。"},
            {"发动铁虫丝技后，翔虫回复速度提高 5%。\n命中 10、20 次后增至 10%、20%。\n命中刷新 15 秒时限，普通纳刀解除。",
             "发动铁虫丝技后，翔虫回复速度提高 7%。\n命中 10、20 次后增至 15%、30%。\n命中刷新 15 秒时限，普通纳刀解除。",
             "发动铁虫丝技后，翔虫回复速度提高 10%。\n命中 10、20 次后增至 20%、40%。\n命中刷新 15 秒时限，普通纳刀解除。"},
            {"神威居合蓄力斩的属性伤害和\n异常状态累积值提高 10%。",
             "神威居合蓄力斩的属性伤害和\n异常状态累积值提高 20%。",
             "神威居合蓄力斩的属性伤害和\n异常状态累积值提高 30%。"}
        },{
            {"Sacred Sheathe late entry +50%.\nCharge startup speed +10%.",
             "Sacred Sheathe late entry +125%.\nCharge startup speed +20%.",
             "Sacred Sheathe late entry +200%.\nCharge startup speed +40%."},
            {"Special Sheathe entry speed +10%.\nSacred Sheathe is unchanged.",
             "Special Sheathe entry speed +20%.\nSacred Sheathe is unchanged.",
             "Uses the fastest Special Sheathe.\nSacred Sheathe is unchanged."},
            {"Sacred Sheathe steps travel 50%\nfarther in all four directions.",
             "Sacred Sheathe steps travel 75%\nfarther in all four directions.",
             "Sacred Sheathe steps travel 100%\nfarther in all four directions."},
            {"Sheathe to build frost, up to 45.\nHits spend frost. Raw and element\nrise by 5% at 15 frost.",
             "Sheathe to build frost, up to 80.\nHits spend frost. Raw and element\nrise by 5% / 20% at 15 / 45 frost.",
             "Sheathe to build frost, up to 100.\nHits spend frost. At 15 / 45 / 80,\nraw and element gain 5% / 20% / 30%."},
            {"Silkbinds boost Wirebug recovery\nby 5%, then 10% / 20% at 10 / 20 hits.\nHits refresh 15s. Sheathing ends it.",
             "Silkbinds boost Wirebug recovery\nby 7%, then 15% / 30% at 10 / 20 hits.\nHits refresh 15s. Sheathing ends it.",
             "Silkbinds boost Wirebug recovery\nby 10%, then 20% / 40% at 10 / 20 hits.\nHits refresh 15s. Sheathing ends it."},
            {"Charged Sacred Sheathe slashes gain\n10% element and status buildup.",
             "Charged Sacred Sheathe slashes gain\n20% element and status buildup.",
             "Charged Sacred Sheathe slashes gain\n30% element and status buildup."}
        }
    };
    unsigned index=skill->first_setting;
    if(index<WORLD_SACRED_QUICK_SHEATHE_LEVEL || index>WORLD_CHARGE_MASTER || !level || level>3)
        return skill->help;
    return effects[!!ml_ls_use_english()][index-WORLD_SACRED_QUICK_SHEATHE_LEVEL][level-1];
}

