/* Only the Rise LS private 16/251 and 16/253 clips need a ground
 * event. GU already calls 2A645C on the first tick of 1/6, 1/13,
 * 1/14 and the emergency dive. Never pay those from a motion hook. */
extern void ml_ls_native_cleanse(u32 actor,unsigned step);

static struct { unsigned pending,generation; void *swap; } ls_escape_gate;

static void ls_escape_reset(void)
{
    ls_escape_gate.pending=0;
    ls_escape_gate.swap=0;
}

static unsigned ls_escape_bound(void *a)
{
    const u32 actor=(u32)(uptr)a;
    return world_bound && actor==world_bound_actor && world.actor==actor &&
        world.epoch==byte(a,AREA) && bind_actor==a && u16(a,STATE)==16 &&
        world_bound_action==w_action(world.move) && u16(a,ACTION)==world_bound_action &&
        u16(a,MOTION)==0x500+world.slot && (int16_t)u16(a,HP)>0 &&
        !byte(a,0x2505) && !(word(a,AIR)&0x400);
}

/* 2961..2964 are grounded Rolls under 16/253. GU polls +5b0
 * through 2F5F68(a,1) every wet tick. Let 2A49C0 expire 28ec, 29c4
 * and 29cc independently, including when the evade starts on land.
 * This predicate is deliberately independent of the timed F0 debit. */
static unsigned ls_wet_roll(void *a,unsigned query)
{
    return query==1 && a && a==ls_escape_gate.swap &&
        ls_escape_gate.generation==bind_generation &&
        world.move==W_SCROLL_SWAP && w_swap_is_evade(world.source) &&
        world.slot==w_clip(world.source)->slot && ls_escape_bound(a) &&
        !(byte(a,0x274a)&0x20) && (word(a,0x1068)&0x800006u) &&
        world_scroll_quest_actor()==a && local_guild(a);
}

static void ls_escape_enter(void *a)
{
    /* Called once on a successful private bind, including repeated steps
     * with the same motion ID. Aiki also enters 2963, with no stamina cost. */
    ls_escape_reset();
    if(world.move==W_SCROLL_SWAP && w_swap_is_evade(world.source)){
        if(!ls_escape_bound(a))return;
        ls_escape_gate.swap=a;
        ls_escape_gate.generation=bind_generation;
        ml_ls_native_cleanse((u32)(uptr)a,0);
    }else if(world.move==W_SACRED && w_sacred_is_step(world.source) && ls_escape_bound(a)){
        ls_escape_gate.generation=bind_generation;
        ls_escape_gate.pending=1;
    }
}

static void ls_escape_tick(void *a)
{
    if(!ls_escape_gate.pending)return;
    if(world.move!=W_SACRED || !w_sacred_is_step(world.source) ||
       ls_escape_gate.generation!=bind_generation || !ls_escape_bound(a)){
        ls_escape_gate.pending=0;
        return;
    }
    /* LongSword 4313..4316 use EscapeType.Step, ReduceFrame=6.
     * Compare the actual pose before transitions. Never add a delta here. */
    if(real(a,FRAME)>=6.f){
        ls_escape_gate.pending=0;
        ml_ls_native_cleanse((u32)(uptr)a,1);
    }
}
