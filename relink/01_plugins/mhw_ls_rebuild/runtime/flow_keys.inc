/* One observation per pad sample. Capture the lever with the command, including
 * short taps released before the simultaneous-button discriminator closes. */
static void flow_forget(WState *s,const MLObservation *b)
{
    s->keys=(WKeys){.actor=b->actor,.epoch=b->epoch,.sample=b->sample_sequence,.held=b->held};
    s->sample=b->sample_sequence;s->previous_held=s->consumed=b->held;
    s->rise_pending=s->rise_chord_first=s->rise_chord_sample=0;
    s->rise_chord_time=0;s->flow_state=0;s->swap_follow=0;
    s->sacred_follow_keys=s->queued_mask=s->queued=s->sacred_step_queued=0;
}

static unsigned flow_pair(unsigned keys)
{
    return keys==(ML_X|ML_A)||keys==(ML_R|ML_X)||keys==(ML_R|ML_A);
}

void w_keys_tick(WKeys *k,const MLObservation *b)
{
    if(k->actor!=b->actor||k->epoch!=b->epoch){
        *k=(WKeys){.actor=b->actor,.epoch=b->epoch,.held=b->held,.sample=b->sample_sequence};
        return;
    }
    if(k->sample==b->sample_sequence)return;
    k->sample=b->sample_sequence;
    const unsigned face=ML_X|ML_A|ML_R;
    k->recovery_spent&=b->held;
    unsigned current=b->held&~k->recovery_spent;
    unsigned edge=current&~k->held&face;
    k->held=current;
    k->ready=0;
    if(k->held&(ML_Y|ML_ZR)){k->waiting=0;return;}
    if(k->opening&&(k->waiting&ML_R)&&b->eligible&&b->native_action==16&&
       b->animation_frame<18&&k->gauge==b->gauge+15)k->debit=15;
    if(k->waiting&&b->simulation_delta>0&&b->simulation_delta<30)
        k->elapsed+=b->simulation_delta;
    /* A deferred Cmd5 is already complete. A new edge starts a new
     * request, never a third button added to the previous chord. */
    if(k->waiting==(ML_R|ML_A)&&(edge||k->elapsed>5.0001f))k->waiting=0;
    if(edge){
        /* At 60 Hz the fifth pad edge can be sampled just past 5.0
         * simulation frames (live23). Count that edge before committing
         * the solo R only on the four Cmd51 -> Cmd5 routes. Require both
         * the fifth input update and a clock nearest to tick five. No
         * sixth edge, dropped frame, changed bind or new motion qualifies. */
        unsigned last=k->spirit_pair&&k->waiting==ML_R&&edge==ML_A&&
            b->sample_sequence-k->press_sample==5&&k->elapsed<5.5f;
        if((k->waiting|edge)==(ML_R|ML_A)&&
           ((k->elapsed>5.0001f&&!last)||k->bind!=b->bind_generation||k->motion!=b->motion))
            k->waiting=0;
        if(!k->waiting||k->waiting==edge){
            k->waiting=0;
            k->press_sample=b->sample_sequence;k->spirit_pair=0;
            k->elapsed=0;k->opening=!b->eligible&&b->native_action<=5;
            k->gauge=b->gauge;k->debit=0;
            k->origin=b->animation_frame;k->bind=b->bind_generation;k->motion=b->motion;
        }
        if(!k->waiting||b->magnitude>=50){
            k->heading=b->input_heading;k->magnitude=b->magnitude;
        }
        k->waiting|=edge;
        if((edge&(ML_A|ML_X))&&(k->held&ML_R))k->waiting|=ML_R;
        if((edge&ML_R)&&flow_pair(k->held))k->waiting|=k->held;
        if(k->waiting==(ML_R|ML_A)){
            k->elapsed=0;k->origin=b->animation_frame;
            k->bind=b->bind_generation;k->motion=b->motion;
        }
    }
    /* A complete chord has no further ambiguity. A solitary edge may
     * acquire a partner through the fifth tick, even after button-up. */
    if(k->waiting&&(flow_pair(k->waiting)||k->elapsed>=4.9999f)){
        k->ready=k->waiting;k->waiting=0;
    }
}
static unsigned mix_rx(const WKeys *k,unsigned fresh)
{
    unsigned pair=ML_R|ML_X;
    return (fresh&pair)&&!(k->held&~pair)&&
        (k->held==pair||(k->waiting|k->ready)==pair);
}
