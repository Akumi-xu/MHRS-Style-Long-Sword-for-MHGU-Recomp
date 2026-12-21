/* Compile as a host test. Captured handlers are from the Windows 0.23.4 mix. */
#include <assert.h>
#include "../rise-v1/plugin/c/world_damage_compat.h"

static void check(uint32_t offset, uint32_t third, uint32_t fourth, uint32_t *handler)
{
    uint32_t p[] = {0xe51ff004, 0x03db8440, third, fourth};
    assert(world_shared_handler(offset, p, handler));
    p[1] = 0xf0244838;
    assert(world_shared_handler(offset, p, handler));
    assert(!world_shared_handler(offset+4, p, handler));
    assert(!world_shared_handler(offset, p, 0));
    for(unsigned i=0; i<4; ++i) {
        p[i] ^= 1;
        assert(!world_shared_handler(offset, p, handler));
        p[i] ^= 1;
    }
    for(unsigned i=0; i<12; ++i) {
        handler[i] ^= 1;
        assert(!world_shared_handler(offset, p, handler));
        handler[i] ^= 1;
    }
    p[1] = 0;
    assert(!world_shared_handler(offset, p, handler));
}

int main(void)
{
    uint32_t floor[] = {0xe92d4ff0,0xe28db01c,0xe24ddf83,0xe7c3d01f,0xe1a04000,0xebffff00,
        0xe1a05000,0xe3500000,0x15950010,0x13500000,0x0a000065,0xe3a06000};
    uint32_t event[] = {0xe92d4ff0,0xe28db01c,0xe24dd004,0xe59fa078,0xe1a08003,0xe1a05002,
        0xe1a09001,0xe1a07000,0xe79fa00a,0xeb02a8b1,0xe59b600c,0xe245000b};
    uint32_t sp[] = {0xe92d4ff0,0xe28db01c,0xe24dd004,0xe59f61b0,0xe1a04001,0xe1a05000,
        0xe79f6006,0xeb004e39,0xe1a00005,0xe1a01004,0xe12fff36,0xe3550000};
    check(0x2e846c,0xe24dd040,0xe7c3d01f,floor);
    check(0x9d8b4,0xed2d8b02,0xe1a04001,event);
    check(0xe7a6c,0xe3510002,0x812fff1e,sp);
    return 0;
}
