/* A released first button still participates in a chord during the
 * discriminator. Validate the whole chord against the current recovery.
 * An illegal chord must not fall back to the old solo attack. */
static unsigned flow_partner(WState *s,const MLObservation *b,unsigned accepted)
{
    unsigned keys=b->held;
    unsigned together=keys|s->rise_chord_first;
    s->rise_chord_first=0;
    if(together!=keys&&(flow_pair(together)||together==(ML_R|ML_B)))keys=together;
    if(keys&&(keys&(keys-1))==0&&(keys&accepted)){
        s->rise_chord_first=keys;
        s->rise_chord_time=WORLD_CHORD_GRACE;
    }
    return keys;
}
static int flow_follow_waiting(const WState *s,unsigned keys)
{
    return keys&&s->rise_chord_first==keys&&s->rise_chord_time>.0001f;
}
static WDecision flow_end_to_gait(WState *s,const WObservation *o)
{
    const MLObservation *b=&o->base;
    if(o->drawn&&o->grounded&&o->drawn_walk_ready&&!o->flow_blocked&&b->magnitude>=50){
        WDecision d=w_leave(s);
        d.kind=W_NATIVE;d.native_state=2;d.native_action=0;d.heading=b->heading;
        return d;
    }
    WDecision d=w_leave(s);d.kind=W_IDLE;return d;
}
