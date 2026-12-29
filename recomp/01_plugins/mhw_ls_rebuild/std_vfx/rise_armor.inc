/* Sunbreak patch_015 #43, LongSword.motfsm2.43. Only the success branch
 * of WireXReplaceE_MR has HyperArmor (node 2324039990). The F0..19
 * catch is handled separately, before normal damage is dispatched. */
static enum RiseResistance rise_silk_resistance(unsigned source,float frame,unsigned success)
{
    if(source==W_TEMPERED)
        return success && frame>=WORLD_TEMPERED_PARRY_END ? RISE_HEAVY : RISE_LIGHT;
    /* Explicitly exclude route markers, rolls and walking blends. The kick's
     * airborne upgrade still depends on floor contact and actor ownership. */
    if((source>=W_SERENE_WAIT && source<=W_KICK_HELM_GLIDE) ||
       (source>=W_SERENE_LINK_RISING && source<=W_DRAW_DOUBLE_THRUST_LINK) ||
       (source>=W_SPIRIT_ONE_THRUST_LINK && source<=W_EVADE_SPIRIT) ||
       (source>=W_UPPER_FIRST && source<=W_OVERHEAD_FADE))return RISE_LIGHT;
    return RISE_NORMAL;
}

/* Use animation frames, not a wall-clock timer. End the added resistance at
 * each transition to the untagged child. GU skills still run independently. */
enum RiseNativeArmor { ARMOR_UNMAPPED, ARMOR_ACTIVE, ARMOR_EXPIRED };
static enum RiseNativeArmor rise_native_window(unsigned node,unsigned motion,float f,unsigned route)
{
    if(!(f>=0))return ARMOR_UNMAPPED;
    unsigned end;
    switch(node){
    case 101:end=146;break;
    case 102:end=140;break;
    case 103:end=90;break;
    case 104:
        if(route==W_ROUTE_THRUST_COMBO)return ARMOR_ACTIVE;
        end=120;break;
    case 105:end=route==W_ROUTE_UPPER_COMBO?80:100;break;
    case 106:case 107:case 110:case 113:case 114:
    case 201: /* atk_104_1 */
    case 203: /* atk_start / MOT101 */
        return ARMOR_ACTIVE;
    case 108:end=194;break;
    case 109:end=128;break;
    case 111:end=100+w_dividing_recovery_offset(motion);break;
    case 112:end=163;break;
    case 202: /* atk_105_1, unless the bound MOT307 link selected atk_105 */
        end=route==W_TEMPERED_THRUST_UPPER?100:80;break;
    case 204: /* jump -> MOT102 */
    case RISE_LAND_RED_FAR:
        end=146;break;
    case RISE_LAND_LOW:case RISE_LAND_LOW_FAR:
        /* MOT119 F32 continues on the second carrier at F82. */
        end=motion==0x568?129:79;break;
    case RISE_LAND_MID:case RISE_LAND_MID_FAR:case RISE_LAND_RED:
        end=motion==0x566?146:60;break;
    default:return ARMOR_UNMAPPED;
    }
    return f<end ? ARMOR_ACTIVE : ARMOR_EXPIRED;
}

static enum RiseNativeArmor rise_native_armor(void *a)
{
    unsigned action=u16(a,ACTION),motion=u16(a,MOTION);
    float f=real(a,FRAME);
    if(!(f>=0))return ARMOR_UNMAPPED;
    if(action==20 && ml_ls_motion_source_slot((u32)(uptr)a,motion)==LS_FIELD_SPIRIT_DRAW)return ARMOR_ACTIVE;
    if(w_rise_jump_slash(action)&&motion==0x596)return ARMOR_ACTIVE;
    if(((action>=42&&action<=47)||(action>=72&&action<=81)) &&
       (motion==0x599||motion==0x59b||motion==0x59d))return ARMOR_ACTIVE;
    unsigned node=rise_air_spirit_landing(a);
    if(!node)node=w_rise_ground_state(16,action,motion,u16(a,0x250c));
    unsigned route=0;
    if(world_thrust_route.actor==a && world_thrust_route.area==byte(a,AREA) &&
       world_thrust_route.bind==bind_generation && bind_actor==a)
        route=world_thrust_route.source;
    return rise_native_window(node,motion,f,route);
}
