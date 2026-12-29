/* The LS item driver does not install medicine_pose. Share both skeleton
 * sites through Relink, and leave everyone except this hunter untouched. */
static Call ls_skeleton[2];
static Word ls_eval(unsigned i,Word a,Word b,Word c,Word d){
    Call next=ls_skeleton[i];
    if(!a||a!=ls_item_actor||!ls_skeleton[1]||!sample_field_track||!combat_active(a))
        return next(a,b,c,d);
    return evaluate_field_pose(next,a,b,c,d);
}
static Word ls_primary(Word a,Word b,Word c,Word d){return ls_eval(0,a,b,c,d);}
static Word ls_secondary(Word a,Word b,Word c,Word d){return ls_eval(1,a,b,c,d);}
static void ls_install_pose(void){
    if(!sample_field_track||!morph_weapon_entry(0x955c84,0xe92d4ff0,0xe28db01c)||
       !morph_weapon_entry(0x956aa0,0xe92d4ff0,0xe28db01c))return;
    forge_hook_create((void*)(uintptr_t)(base+0x955c84),(void*)ls_primary,(void**)&ls_skeleton[0]);
    if(ls_skeleton[0])forge_hook_create((void*)(uintptr_t)(base+0x956aa0),(void*)ls_secondary,(void**)&ls_skeleton[1]);
}
