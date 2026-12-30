/* GU 1.4.0: the shared C4 virtual points at a one-instruction tail branch.
 * Keep that branch intact. Never patch or call an unfamiliar virtual.
 * When AQ054 registered first, recognize both of its entries together,
 * checking their relative placement and heads via mapped guest reads. */
enum { LS_PLAY_LAYER = 0x2a1d8c, LS_ACTOR_VT = 0x174cf64, LS_GET_STYLE = 0x268818 };
static int carrier_hook;
/* AQ054 can own a request to +268818 and return a neutral 0 without
 * delegating. An old Rise save tag cannot distinguish that from Guild.
 * This last AROUND handler only acknowledges the same hunter's pending
 * query in our own ARM block. The chain arguments and result stay intact. */
static void observe_carrier(RmCallHandle *call,const RmHostApi *api,void *user) {
    uint32_t actor,probe=base_arm+ENTRY_ls_carrier_probe;
    int pending=!api->call_arg(api,call,0,&actor) && actor>1 && LD32(probe)==actor;
    if(!api->call_next(api,call) && pending)ST32(probe,1);
}
static int install_carrier(void) {
    const char *version=host->mod_version(host,"4200-HS-Blade");
    if(!version)return 1;
    uint32_t site=host->game_base(host)+LS_GET_STYLE;
    if(strcmp(version,"0.54.0") || LD32(site)!=0xe30113c4 || LD32(site+4)!=0xe7900001 ||
       host->hook_add_addr(host,site,RM_HOOK_AROUND,-1000000,observe_carrier,NULL,0,&carrier_hook))
        return 0;
    if(host->guest_write_u32(host,base_arm+ENTRY_ls_carrier_probe,1)){
        host->hook_remove(host,carrier_hook);
        carrier_hook=0;
        return 0;
    }
    return 1;
}
static int layer_preflight(void) {
    #include "layer_signatures.inc"
    uint32_t code[12],base=host->game_base(host);
    if(transfer(base+LS_PLAY_LAYER,code,sizeof gu,0)||memcmp(code,gu,sizeof gu))return 0;
    uint32_t layer=LD32(base+LS_ACTOR_VT+0xc4),equip=LD32(base+0x17520b0);
    if(layer==base+LS_PLAY_LAYER && equip==base+0x3077f0)return 1;
    if(!host->mod_loaded(host,"4200-HS-Blade") ||
       !layer || (layer&3u) || equip<=layer || equip-layer!=0x7b58 ||
       transfer(layer,code,sizeof hs_layer,0)||memcmp(code,hs_layer,sizeof hs_layer)||
       transfer(equip,code,sizeof hs_equip,0)||memcmp(code,hs_equip,sizeof hs_equip))return 0;
    host->log(host,1,"Rise LS: recognized HS4200 AQ054 layer and equipment slots");
    return 1;
}
