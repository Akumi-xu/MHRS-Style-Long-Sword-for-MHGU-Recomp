/* Feed the horizontal delta into GU before its own root solver. Do not
 * touch actor coordinates, ground contact, stamina, commands or yaw. */
/* bound is always the original MOT365 row. On a gentle incline the
 * active cursor instead points at a temporary slope-blended track. */
static bool ls_dash_step(Word actor,Word bound)
{
    LsDashPivot *p=&field_gait.dash;
    if(!p->pending||field_gait.actor!=actor)return false;
    p->pending=0;
    Word row=FIELD(Word,actor,FIELD_ROOT_CURSOR);
    float frame=FIELD(float,actor,FIELD_DRAW_FRAME);
    if(field_gait.source!=FIELD_DASH_LOOP||!is_action(actor,2,FIELD_DASH_ACTION)||
       !FIELD(uint8_t,actor,5)||(FIELD(uint8_t,actor,DRAWN)&1)||!combat_active(actor)||
       !field_sprint_held()||!ls_gait_input(actor)||!sample_field_track||
       !ls_dash_level(FIELD(float,actor,0x1084))||
       !row||!bound||bound!=field_slope_track_table(field_actor_bank(actor),field_gait.alias)||
       !FIELD(Word,bound,0xc)||
       FIELD(uint8_t,row,0)!=3||FIELD(uint8_t,row,1)!=4||
       FIELD(Word,row,8)!=sizeof(struct FieldRootKey)*(FIELD_SLOPE_ROOT_CYCLE+1)||
       !FIELD(Word,row,0xc)||(FIELD(Word,actor,0x4bc)&0x202d)||
       !(frame>=0.f&&frame<=FIELD_SLOPE_ROOT_CYCLE)||
       field_slope.actor!=actor||field_slope.bank!=field_actor_bank(actor)){
        p->frame=0.f;
        return false;
    }
    struct FieldTrackValue next=field_sample_track(row,frame);
    uint16_t turn=p->origin-FIELD(uint16_t,actor,HEADING);
    float sn=hopper_sine(turn),cs=hopper_sine(turn+16384u);
    /* Approximate the graph's 10-frame incoming blend in entry space. */
    float x=p->dx*p->weight;
    float z=p->dz*p->weight+(1.f-p->weight)*FIELD(float,actor,0x1c)*1.25f*
            field_slope_root[FIELD_SLOPE_ROOT_DASH][FIELD_SLOPE_ROOT_CYCLE][2]/FIELD_SLOPE_ROOT_CYCLE;
    FIELD(float,actor,FIELD_PREVIOUS_ROOT)=next.axes[0]-(x*cs+z*sn);
    FIELD(float,actor,FIELD_PREVIOUS_ROOT+8)=next.axes[2]-ls_dash_forward(p,z*cs-x*sn);
    return true;
}
