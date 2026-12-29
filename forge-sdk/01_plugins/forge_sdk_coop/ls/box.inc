/* Leave all style rows, set storage and confirmations with the SDK. X in
 * the equipped sword's style selector temporarily borrows the six GU rows. */
static Word box_tick(Word box, Word b, Word c, Word d){
    if(!installed || !box || box!=box_controller)return original_tick(box,b,c,d);
    Word menu=word(box,4),pad=word(main_base,0x188c670);
    if(!menu || !word(box,8) || word(box,128)!=1 || word(menu,100)!=7){
        editing_settings=BOOK_CLOSED;
        return original_tick(box,b,c,d);
    }
    if(editing_settings){
        if(!world_style_selected())close_settings(box);
        else if(pad)update_settings(box,pad);
        return 1;
    }
    if(pad && (word(pad,27644)&MENU_X) && world_style_selected() &&
       *(uint16_t *)(box+32)>=7 &&
       gu_native_mod_settings_v1(WORLD_SETTINGS_COUNT,0,0)==WORLD_SETTING_COUNT){
        edit_book=pick_row=0;
        show_settings_page(box,BOOK_PAGE,0);
        native(0x54f260,0,1,0,0);
        return 1;
    }
    return original_tick(box,b,c,d);
}
