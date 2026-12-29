/* The controller cursor has a logical index (557d78) and eight physical
 * widgets. A ninth entry is page 2, widget 0, never a ninth GU node. */
static const unsigned ls_widgets[]={7,8,9,10,0x46,0x47,0x4e,0x4f};
extern unsigned ls_choice_available(void);
static unsigned ls_appendable(unsigned total)
{
    /* Leave single-row extension weapons, unknown layouts and occupied
     * save locations untouched. */
    return total>=6 && total<=8 && ls_choice_available();
}
static unsigned ls_row(Word box)
{
    return native(0x557d78,box+12,0,0,0);
}
static unsigned ls_page(Word box)
{
    return *(uint16_t *)(box+28);
}
static unsigned ls_equipped(Word menu)
{
    return word(menu,104)==0 && world_style_selected();
}
static void label_current(Word menu)
{
    unsigned active=ls_equipped(menu);
    if(active)set_text(menu,0x55,1,world_name());
    if(word(box_controller,128)!=1)return;
    unsigned first=ls_page(box_controller)*8;
    /* GU refreshes only the six retail widgets on return from the scroll
     * editor. Clear a previous SDK equip icon on the same page, too. */
    if(!first && active)
        for(unsigned i=0;i<WORLD_ROW && i<8;++i)
            native(0x56e530,menu,ls_widgets[i],1,0);
    if(first==WORLD_ROW/8*8)
        native(0x56e530,menu,ls_widgets[WORLD_ROW%8],1,active);
}
static void ls_page_labels(Word box)
{
    Word menu=word(box,4);
    unsigned first=ls_page(box)*8;
    if(first>WORLD_ROW)return;
    if(WORLD_ROW>=8)
        set_text(menu,5,3,first?LS_TEXT("选择风格  2/2   左右翻页","Style  2/2   Left / Right"):
                                  LS_TEXT("选择风格  1/2   左右翻页","Style  1/2   Left / Right"));
    if(WORLD_ROW-first<8){
        native(0x5c5500,word(menu,88),WORLD_ROW-first+1,0,0);
        set_text(menu,ls_widgets[WORLD_ROW-first],2,world_name());
    }
    label_current(menu);
}
static void ls_details(Word box)
{
    /* Use an in-range slot for GU's six-entry description tables. */
    Word down=word(box,8);
    original_description(down,0,0,0);
    set_text(down,2,2,world_name());
    set_text(down,3,2,ls_equipped(word(box,4))?
        LS_TEXT("按 A 设置替换技。","Press A to choose Switch Skills."):
        LS_TEXT("装备崛起风格后可设置朱之书和苍之书的替换技。","Equip Rise Style to edit both scrolls."));
}
enum { LS_CANCEL_RISE = 2 };
static void extend_list(Word box,unsigned restore_selection)
{
    Word cursor=box+12,menu=word(box,4);
    unsigned row=ls_row(box),total=WORLD_ROW+1;
    /* On cancel the SDK has already clamped our extra row to Alchemy. */
    if(restore_selection==LS_CANCEL_RISE || (restore_selection && ls_equipped(menu)))row=WORLD_ROW;
    if(row>=total)row=0;
    native(0x54edec,cursor,total>8?8:total,1,0);
    native(0x54ee34,cursor,total,3,0);
    native(0x557d90,cursor,row,0,0);
    ls_page_labels(box);
    if(row==WORLD_ROW)ls_details(box);
    else if(row<6)native(0x548e24,box,0,0,0);
}
