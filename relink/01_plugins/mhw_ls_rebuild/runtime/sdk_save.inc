/* Each GU equipment set has the same unused two bytes at +98. Old Rise LS
 * and Radiant Charge Blade both used row 0. New LS choices use row 1, and
 * existing row-0 LS saves stay readable without a write on load. */
static uint16_t *ls_choice(Box box, unsigned slot)
{
    return (uint16_t *)(row(box,slot)+CURRENT_TAG);
}

unsigned ls_choice_available(void)
{
    Box box=current_box();
    if(!box)return 0;
    uint16_t value=*ls_choice(box,1);
    return !value || value==WORLD_TAG || *ls_choice(box,0)==WORLD_TAG;
}

unsigned world_style_selected(void)
{
    Box box=current_box();
    return box && (*ls_choice(box,1)==WORLD_TAG || *ls_choice(box,0)==WORLD_TAG)
        && !rise_sdk_style();
}

void world_style_select(unsigned enabled)
{
    Box box=current_box();
    if(!box)return;
    uint16_t *legacy=ls_choice(box,0), *choice=ls_choice(box,1);
    if(enabled){
        if(*choice && *choice!=WORLD_TAG)return;
        *choice=WORLD_TAG;
    }else if(*choice==WORLD_TAG)*choice=0;
    if(*legacy==WORLD_TAG)*legacy=0;
}

/* Registration and recall are shared by all weapons. Never associate a
 * Guild-based set belonging to a different weapon with the LS marker. */
static unsigned ls_hunter(void)
{
    uintptr_t mgr=*(uintptr_t *)(game+PLAYER_MANAGER);
    typedef Box (*Record)(uintptr_t);
    Box record=mgr ? ((Record)(game+0x275a30))(mgr) : NULL;
    return record && record[0x4d4]==7;
}
