/* GU main+0x41558: at 144 live effect controllers, priorities 2/3 may
 * evict a lower class. Deadeye and Silverwind still use that controller
 * on area changes. Never request eviction for a local visual. Leave
 * headroom for native hits and other actors in the same update. */
static int std_fx_allowed(unsigned private_uid)
{
    enum { GU_FX_LIMIT = 144, GU_FX_RESERVE = 32, RIM_SLOTS = 12 };
    const volatile u32 *live = (const volatile u32 *)(main_base + 0x1850a50);
    unsigned limit = GU_FX_LIMIT - GU_FX_RESERVE;
    if (private_uid && world_harvest.frames > 0) {
        /* std_rim_emit draws up to 12 one-frame strips after the body
         * layers. Keep the contour continuous, shed moving glints first.
         * The normal and warning colours have separate ranges. */
        if (private_uid < 0x5980 || private_uid >= 0x5980 + 2 * RIM_SLOTS)
            limit -= RIM_SLOTS;
        /* Body light and wrist trails run before the three detached
         * Iai layers. Two casts may overlap during a counter chain. */
        if ((private_uid >= 0x6200 && private_uid < 0x6600) ||
            (private_uid >= 0x4700 && private_uid < 0x4740))
            limit -= 2 * 3;
        if ((private_uid >= 0x5928 && private_uid < 0x592c) ||
            (private_uid >= 0x597b && private_uid < 0x597f))
            limit -= 12;
    }
    return *live < limit;
}

static int std_fx_begin(void *request, unsigned private_uid)
{
    /* Geometry preflight cannot reserve a slot. Recheck at construction. */
    if (!std_fx_allowed(private_uid)) return 0;
    /* The native constructor initializes priority (+8) to zero. */
    ((void (*)(void *))(main_base + 0x40b10))(request);
    return 1;
}
