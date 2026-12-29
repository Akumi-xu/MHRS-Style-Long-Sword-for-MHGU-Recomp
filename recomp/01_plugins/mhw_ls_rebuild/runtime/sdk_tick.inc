static Word box_tick(Word box, Word b, Word c, Word d)
{
    if(!installed || box!=box_controller)return original_tick(box,b,c,d);
    unsigned state=word(box,128);
    Word menu=word(box,4),pad=word(main_base,0x188c670);
    if(state==1 && editing_settings){
        if(pad)update_settings(box,pad);
        return 1;
    }
    unsigned row=ls_row(box),page=ls_page(box),rise=row==WORLD_ROW;
    if(state==1 && pad){
        unsigned pressed=word(pad,27644);
        if(rise && ls_equipped(menu) && (pressed&(MENU_A|MENU_X)) &&
           gu_native_mod_settings_v1(WORLD_SETTINGS_COUNT,0,0)==WORLD_SETTING_COUNT){
            show_settings_page(box,BOOK_PAGE,0);
            native(0x54f260,0,1,0,0);
            return 1;
        }
        if((pressed&MENU_A) && (rise || (row==0 && world_style_selected()))){
            begin_confirmation(box);
            return 1;
        }
    }
    /* Never pass the extra row to GU's apply routine. Reset the page as well
     * as the local slot so the SDK also sees Guild and clears its selection. */
    if(state==3 && rise)native(0x557d90,box+12,0,0,0);
    Word result=original_tick(box,b,c,d);
    unsigned next=word(box,128);
    if(state==3 && next==4)world_style_select(rise);
    if((state==2 || state==1) && next==5)world_style_select(0);
    if(state==4 && next==5 && ls_equipped(menu) && word(menu,100)==7){
        native(0x548f94,box,1,0,0);
        show_settings_page(box,BOOK_PAGE,0);
        return result;
    }
    if(next==1){
        if(state!=1)extend_list(box,state==2 && rise ? LS_CANCEL_RISE : 0);
        else{
            if(ls_page(box)!=page)ls_page_labels(box);
            if(!rise && ls_row(box)==WORLD_ROW)ls_details(box);
        }
        art_panel(menu,rise_row>=7 || ls_row(box)==WORLD_ROW);
    }else if(next==5 && state!=5){
        art_panel(menu,0);
        label_current(menu);
    }
    if(!next)box_controller=0;
    return result;
}
