/* Drawn run, its starts and both evade bridges use AngleSpeed 1 in
 * the Long Sword graph. The side starts also have quarter-turn root tracks.
 * Never apply both that track and a native movement turn to the same step. */
static void ls_stride_update(Word actor,enum DrawnGait gait,uint16_t old,
                            uint16_t aim,float frame,bool steer)
{
    bool side=gait==DRAWN_STEP_LEFT||gait==DRAWN_STEP_RIGHT;
    bool root=side||gait==DRAWN_EVADE_BACK;
    if(root&&drawn_walk.turn&&!drawn_walk.redirected){
        int change=(int16_t)(aim-drawn_walk.intent);
        if(steer&&(change>3500||change< -3500))drawn_walk.redirected=true;
        else if((side&&frame<=drawn_walk.entry_frame+14.f)||(!side&&frame<drawn_walk.turn->last)){
            ls_apply_drawn_turn(actor,frame);
            return;
        }
    }
    if(!steer)return;
    float dt=FIELD(float,actor,0x1c);
    /* A changed lever leaves a side start's root curve for the rest of this bind.
       Continue from the pose actually reached rather than the old target. */
    int step=ls_flow_turn(old,aim,dt,.12f);
    face_heading(actor,old+step);
}
static int ls_turn_step(Word actor,uint16_t heading)
{
    return ls_flow_turn(heading,input_heading(actor),FIELD(float,actor,0x1c),.20f);
}
